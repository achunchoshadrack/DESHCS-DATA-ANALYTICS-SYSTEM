<?php
declare(strict_types=1);
require_once __DIR__.'/../app/bootstrap.php';
require_login();
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store, private');
$uid=(int)current_user()['id'];
function p49_reply(int $status,array $data): void { http_response_code($status); echo json_encode($data,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE); exit; }
function p49_workspace(string $id,int $uid): string {
    if(!preg_match('/^[a-f0-9]{24}$/',$id)) p49_reply(400,['ok'=>false,'error'=>'Invalid workspace identifier.']);
    $dir=dirname(__DIR__).'/storage/phase43/'.$uid.'/'.$id;
    if(!is_file($dir.'/source.csv')) p49_reply(404,['ok'=>false,'error'=>'Dataset workspace not found or not accessible.']);
    return $dir;
}
$id=(string)($_GET['id']??$_POST['id']??''); $dir=p49_workspace($id,$uid); $eventsFile=dirname(__DIR__).'/storage/phase49/'.$uid.'/'.$id.'/events.jsonl';
if($_SERVER['REQUEST_METHOD']==='GET') {
    $since=max(0.0,(float)($_GET['since']??0)); $summary=['total_events'=>0,'latest_timestamp'=>null,'types'=>[],'metrics'=>[],'recent'=>[]];
    if(is_file($eventsFile)) {
        $fh=fopen($eventsFile,'rb'); if($fh){ if(flock($fh,LOCK_SH)){ while(($line=fgets($fh))!==false){$ev=json_decode($line,true);if(!is_array($ev))continue;$summary['total_events']++;$summary['latest_timestamp']=$ev['timestamp']??$summary['latest_timestamp'];$epoch=(float)($ev['epoch']??0);if($epoch>$since)$summary['recent'][]=$ev;$type=(string)($ev['event_type']??'event');$summary['types'][$type]=($summary['types'][$type]??0)+1;foreach(($ev['metrics']??[]) as $k=>$v){if(is_numeric($v)&&is_finite((float)$v)){$summary['metrics'][$k]??=['count'=>0,'sum'=>0.0,'min'=>null,'max'=>null];$m=&$summary['metrics'][$k];$n=(float)$v;$newSum=$m['sum']+$n;if(is_finite($newSum)){$m['count']++;$m['sum']=$newSum;$m['min']=$m['min']===null?$n:min($m['min'],$n);$m['max']=$m['max']===null?$n:max($m['max'],$n);}unset($m);}} } flock($fh,LOCK_UN);} fclose($fh); }
    }
    foreach($summary['metrics'] as &$m){$m['average']=$m['count']?round($m['sum']/$m['count'],4):0;} unset($m); $summary['recent']=array_slice($summary['recent'],-50);
    p49_reply(200,['ok'=>true,'summary'=>$summary,'server_time'=>date(DATE_ATOM)]);
}
if($_SERVER['REQUEST_METHOD']!=='POST') p49_reply(405,['ok'=>false,'error'=>'Method not allowed.']);
$token=(string)($_SERVER['HTTP_X_CSRF_TOKEN']??$_POST['_csrf']??''); if(!hash_equals(csrf_token(),$token)) p49_reply(403,['ok'=>false,'error'=>'CSRF validation failed.']);
$raw=file_get_contents('php://input'); if(strlen((string)$raw)>32768) p49_reply(413,['ok'=>false,'error'=>'Request exceeds 32 KB.']);
$payload=json_decode((string)$raw,true); if(!is_array($payload)) $payload=$_POST;
$batch=$payload['events']??[$payload]; if(!is_array($batch)||count($batch)<1||count($batch)>50) p49_reply(422,['ok'=>false,'error'=>'Submit between 1 and 50 events.']);
$normalized=[];
foreach($batch as $item){ if(!is_array($item)) p49_reply(422,['ok'=>false,'error'=>'Each event must be an object.']); $type=trim((string)($item['event_type']??'custom')); if(!preg_match('/^[a-zA-Z][a-zA-Z0-9_.-]{0,39}$/',$type)) p49_reply(422,['ok'=>false,'error'=>'Invalid event type.']); $metrics=$item['metrics']??[]; if(!is_array($metrics)||count($metrics)>20) p49_reply(422,['ok'=>false,'error'=>'Metrics must contain at most 20 numeric fields.']); $clean=[]; foreach($metrics as $key=>$value){$key=(string)$key;if(!preg_match('/^[a-zA-Z][a-zA-Z0-9_]{0,39}$/',$key)||!is_numeric($value)||!is_finite((float)$value)) p49_reply(422,['ok'=>false,'error'=>'Metric names must be valid and values finite numbers.']);$clean[$key]=(float)$value;} $normalized[]=['event_id'=>bin2hex(random_bytes(8)),'event_type'=>$type,'timestamp'=>(new DateTimeImmutable('now'))->format('Y-m-d\TH:i:s.uP'),'epoch'=>microtime(true),'metrics'=>$clean,'dimensions'=>array_slice(is_array($item['dimensions']??null)?$item['dimensions']:[],0,10)]; }
$storage=dirname($eventsFile); if(!is_dir($storage)&&!mkdir($storage,0750,true)&&!is_dir($storage)) p49_reply(500,['ok'=>false,'error'=>'Unable to create stream storage.']);
$fh=fopen($eventsFile,'ab'); if(!$fh) p49_reply(500,['ok'=>false,'error'=>'Unable to open event stream.']); if(!flock($fh,LOCK_EX)){fclose($fh);p49_reply(500,['ok'=>false,'error'=>'Unable to lock event stream.']);}
$written=0; foreach($normalized as $ev){$line=json_encode($ev,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE);if($line!==false&&fwrite($fh,$line."\n")!==false)$written++;} fflush($fh); flock($fh,LOCK_UN); fclose($fh);
p49_reply(201,['ok'=>true,'accepted'=>$written,'events'=>$normalized]);
