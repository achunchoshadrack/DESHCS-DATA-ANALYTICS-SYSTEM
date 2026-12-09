<?php
declare(strict_types=1);
require_once __DIR__.'/../app/bootstrap.php';
require_login();
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store, private');
$uid=(int)current_user()['id'];
function p52_reply(int $status,array $data): never { http_response_code($status); echo json_encode($data,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE); exit; }
$id=(string)($_GET['id']??$_POST['id']??'');
if(!preg_match('/^[a-f0-9]{24}$/',$id)) p52_reply(400,['ok'=>false,'error'=>'Invalid workspace identifier.']);
$root=dirname(__DIR__);$workspace=$root.'/storage/phase43/'.$uid.'/'.$id;
if(!is_file($workspace.'/source.csv')) p52_reply(404,['ok'=>false,'error'=>'Dataset workspace not found or not accessible.']);
$base=$root.'/storage/phase52/'.$uid.'/'.$id;$partitions=8;
if(!is_dir($base)&&!mkdir($base,0750,true)&&!is_dir($base))p52_reply(500,['ok'=>false,'error'=>'Unable to initialize broker storage.']);
function p52_partition(string $key,int $count):int{$hash=hash('sha256',$key);return (int)(hexdec(substr($hash,0,8))%$count);}
if($_SERVER['REQUEST_METHOD']==='GET'){
 $stats=['partitions'=>[],'queued'=>0,'processed'=>0,'failed'=>0,'dead_lettered'=>0];
 for($i=0;$i<$partitions;$i++){$p=$base.'/partition-'.str_pad((string)$i,2,'0',STR_PAD_LEFT).'.jsonl';$count=0;if(is_file($p)){$fh=fopen($p,'rb');if($fh){while(fgets($fh)!==false)$count++;fclose($fh);}}$state=json_decode((string)@file_get_contents($base.'/groups/analytics/partition-'.$i.'.json'),true)?:[];$done=(int)($state['processed']??0);$dead=(int)($state['dead_lettered']??0);$pending=max(0,$count-$done);$stats['partitions'][]=['id'=>$i,'events'=>$count,'processed'=>$done,'dead_lettered'=>$dead,'pending'=>$pending];$stats['queued']+=$pending;$stats['processed']+=$done;$stats['dead_lettered']+=$dead;}
 $deadFile=$base.'/dead-letter.jsonl';if(is_file($deadFile)){$stats['failed']=(int)count(file($deadFile,FILE_IGNORE_NEW_LINES|FILE_SKIP_EMPTY_LINES)?:[]);}
 p52_reply(200,['ok'=>true,'stats'=>$stats,'partition_count'=>$partitions,'transport'=>'file-backed partition broker']);
}
if($_SERVER['REQUEST_METHOD']!=='POST')p52_reply(405,['ok'=>false,'error'=>'Method not allowed.']);
$token=(string)($_SERVER['HTTP_X_CSRF_TOKEN']??'');if(!hash_equals(csrf_token(),$token))p52_reply(403,['ok'=>false,'error'=>'CSRF validation failed.']);
$raw=(string)file_get_contents('php://input');if(strlen($raw)>32768)p52_reply(413,['ok'=>false,'error'=>'Request exceeds 32 KB.']);
$body=json_decode($raw,true);if(!is_array($body))p52_reply(400,['ok'=>false,'error'=>'Invalid JSON request.']);
$batch=$body['events']??[$body];if(!is_array($batch)||count($batch)<1||count($batch)>50)p52_reply(422,['ok'=>false,'error'=>'Submit between 1 and 50 events.']);
$accepted=0;$routed=[];
foreach($batch as $item){
 if(!is_array($item))p52_reply(422,['ok'=>false,'error'=>'Each event must be an object.']);
 $type=trim((string)($item['event_type']??'custom'));if(!preg_match('/^[a-zA-Z][a-zA-Z0-9_.-]{0,39}$/',$type))p52_reply(422,['ok'=>false,'error'=>'Invalid event type.']);
 $metrics=$item['metrics']??[];if(!is_array($metrics)||count($metrics)>20)p52_reply(422,['ok'=>false,'error'=>'Metrics must contain at most 20 fields.']);$clean=[];
 foreach($metrics as $key=>$value){$key=(string)$key;if(!preg_match('/^[a-zA-Z][a-zA-Z0-9_]{0,39}$/',$key)||!is_numeric($value)||!is_finite((float)$value))p52_reply(422,['ok'=>false,'error'=>'Metric names and values must be valid finite numbers.']);$clean[$key]=(float)$value;}
 $event=['event_id'=>bin2hex(random_bytes(16)),'event_type'=>$type,'timestamp'=>date(DATE_ATOM),'epoch'=>time(),'metrics'=>$clean,'dimensions'=>array_slice(is_array($item['dimensions']??null)?$item['dimensions']:[],0,10)];
 $partition=p52_partition($type.'|'.($item['partition_key']??''),$partitions);$file=$base.'/partition-'.str_pad((string)$partition,2,'0',STR_PAD_LEFT).'.jsonl';$fh=fopen($file,'ab');if(!$fh)p52_reply(500,['ok'=>false,'error'=>'Unable to open broker partition.']);if(!flock($fh,LOCK_EX)){fclose($fh);p52_reply(500,['ok'=>false,'error'=>'Unable to lock broker partition.']);}$line=json_encode($event,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE);$ok=$line!==false&&fwrite($fh,$line."\n")!==false;fflush($fh);flock($fh,LOCK_UN);fclose($fh);if(!$ok)p52_reply(500,['ok'=>false,'error'=>'Unable to publish event.']);$accepted++;$routed[]=['event_id'=>$event['event_id'],'partition'=>$partition];
}
p52_reply(201,['ok'=>true,'accepted'=>$accepted,'routed'=>$routed,'partition_count'=>$partitions]);
