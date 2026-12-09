<?php
declare(strict_types=1);
require_once __DIR__.'/../app/bootstrap.php'; require_login();
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: no-store, private');
$uid=(int)current_user()['id']; $id=(string)($_GET['id']??'');
function p58_reply(int $status,array $data):never{http_response_code($status);echo json_encode($data,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE);exit;}
if(!preg_match('/^[a-f0-9]{24}$/',$id))p58_reply(400,['ok'=>false,'error'=>'Invalid workspace identifier.']);
$root=dirname(__DIR__); if(!is_file($root.'/storage/phase43/'.$uid.'/'.$id.'/source.csv'))p58_reply(404,['ok'=>false,'error'=>'Workspace not found or inaccessible.']);
$base=$root.'/storage/phase56/'.$uid.'/'.$id; if(!is_dir($base)&&!mkdir($base,0750,true)&&!is_dir($base))p58_reply(500,['ok'=>false,'error'=>'Unable to initialize incident storage.']);
$read=static function(string $file):array{$out=[];if(!is_file($file))return $out;foreach(file($file,FILE_IGNORE_NEW_LINES|FILE_SKIP_EMPTY_LINES)?:[] as $line){$x=json_decode($line,true);if(is_array($x))$out[]=$x;}return $out;};
if($_SERVER['REQUEST_METHOD']==='GET'){
 $events=$read($base.'/phase58-incidents.jsonl');$latest=[];foreach($events as $x){$iid=(string)($x['incident_id']??'');if($iid!=='')$latest[$iid]=$x;}
 $policy=json_decode((string)@file_get_contents($base.'/phase58-policy.json'),true);if(!is_array($policy))$policy=['enabled'=>true,'incident_cooldown_seconds'=>300,'request_worker_restart_on_stale'=>true,'request_queue_recovery_on_critical'=>true,'queue_recovery_threshold'=>500,'max_open_incidents'=>100];
 p58_reply(200,['ok'=>true,'incidents'=>array_values($latest),'policy'=>$policy,'requests'=>$read($base.'/recovery-requests/requests.jsonl'),'history'=>$read($base.'/phase58-history.jsonl')]);
}
if($_SERVER['REQUEST_METHOD']!=='POST')p58_reply(405,['ok'=>false,'error'=>'Method not allowed.']);
if(!hash_equals(csrf_token(),(string)($_SERVER['HTTP_X_CSRF_TOKEN']??'')))p58_reply(403,['ok'=>false,'error'=>'CSRF validation failed.']);
$body=json_decode((string)file_get_contents('php://input'),true);if(!is_array($body))p58_reply(400,['ok'=>false,'error'=>'Invalid JSON.']);
if(($body['action']??'')==='acknowledge'){
 $iid=(string)($body['incident_id']??'');if(!preg_match('/^[a-f0-9]{32}$/',$iid))p58_reply(422,['ok'=>false,'error'=>'Invalid incident ID.']);
 $events=$read($base.'/phase58-incidents.jsonl');$latest=[];foreach($events as $x){$k=(string)($x['incident_id']??'');if($k!=='')$latest[$k]=$x;}
 if(!isset($latest[$iid])||$latest[$iid]['status']!=='open')p58_reply(409,['ok'=>false,'error'=>'Incident is not open.']);
 $x=$latest[$iid];$x['status']='acknowledged';$x['acknowledged_at']=time();$x['acknowledged_by']=(string)($uid);$x['event']='acknowledged';$f=fopen($base.'/phase58-incidents.jsonl','ab');if(!$f)p58_reply(500,['ok'=>false,'error'=>'Unable to record acknowledgement.']);flock($f,LOCK_EX);fwrite($f,json_encode($x,JSON_UNESCAPED_UNICODE)."\n");fflush($f);flock($f,LOCK_UN);fclose($f);p58_reply(200,['ok'=>true,'message'=>'Incident acknowledged.']);
}
if(($body['action']??'')==='save_policy'){
 $p=$body['policy']??null;if(!is_array($p))p58_reply(422,['ok'=>false,'error'=>'Policy settings required.']);
 $clean=['enabled'=>(bool)($p['enabled']??true),'incident_cooldown_seconds'=>max(30,min(86400,(int)($p['incident_cooldown_seconds']??300))),'request_worker_restart_on_stale'=>(bool)($p['request_worker_restart_on_stale']??true),'request_queue_recovery_on_critical'=>(bool)($p['request_queue_recovery_on_critical']??true),'queue_recovery_threshold'=>max(1,min(1000000,(int)($p['queue_recovery_threshold']??500))),'max_open_incidents'=>max(1,min(500,(int)($p['max_open_incidents']??100)))];
 $tmp=$base.'/phase58-policy.json.tmp';file_put_contents($tmp,json_encode($clean,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR),LOCK_EX);chmod($tmp,0600);rename($tmp,$base.'/phase58-policy.json');p58_reply(200,['ok'=>true,'policy'=>$clean,'message'=>'Self-healing policy saved.']);
}
p58_reply(422,['ok'=>false,'error'=>'Unknown action.']);
