<?php
declare(strict_types=1);
require_once __DIR__.'/../app/bootstrap.php'; require_login();
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: no-store, private');
$uid=(int)current_user()['id']; $id=(string)($_GET['id']??'');
function p56_reply(int $s,array $d):never{http_response_code($s);echo json_encode($d,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE);exit;}
if(!preg_match('/^[a-f0-9]{24}$/',$id))p56_reply(400,['ok'=>false,'error'=>'Invalid workspace identifier.']);
$root=dirname(__DIR__); if(!is_file($root.'/storage/phase43/'.$uid.'/'.$id.'/source.csv'))p56_reply(404,['ok'=>false,'error'=>'Workspace not found or inaccessible.']);
$base=$root.'/storage/phase56/'.$uid.'/'.$id; if(!is_dir($base)&&!mkdir($base,0750,true)&&!is_dir($base))p56_reply(500,['ok'=>false,'error'=>'Unable to initialize Phase 56 storage.']);
$routesFile=$base.'/routes.json'; $routes=json_decode((string)@file_get_contents($routesFile),true); if(!is_array($routes))$routes=['routes'=>[]];
if($_SERVER['REQUEST_METHOD']==='GET'){
 $stats=['pending'=>0,'delivered'=>0,'dead'=>0,'total'=>0];$out=$base.'/outbox.jsonl';if(is_file($out)){foreach(file($out,FILE_IGNORE_NEW_LINES|FILE_SKIP_EMPTY_LINES)?:[] as $line){$x=json_decode($line,true);if(!is_array($x))continue;$stats['total']++;$k=($x['status']??'pending')==='dead'?'dead':(($x['status']??'pending')==='delivered'?'delivered':'pending');$stats[$k]++;}}
 $brokers=json_decode((string)@file_get_contents($root.'/storage/phase55/'.$uid.'/'.$id.'/brokers.json'),true);$safe=[];foreach(($brokers['brokers']??[]) as $b)$safe[]=['id'=>$b['id'],'name'=>$b['name'],'type'=>$b['type'],'enabled'=>(bool)($b['enabled']??true)];
 p56_reply(200,['ok'=>true,'routes'=>$routes['routes']??[],'brokers'=>$safe,'stats'=>$stats]);
}
if($_SERVER['REQUEST_METHOD']!=='POST')p56_reply(405,['ok'=>false,'error'=>'Method not allowed.']);
if(!hash_equals(csrf_token(),(string)($_SERVER['HTTP_X_CSRF_TOKEN']??'')))p56_reply(403,['ok'=>false,'error'=>'CSRF validation failed.']);
$raw=(string)file_get_contents('php://input');if(strlen($raw)>100000)p56_reply(413,['ok'=>false,'error'=>'Request exceeds 100 KB.']);$body=json_decode($raw,true);if(!is_array($body))p56_reply(400,['ok'=>false,'error'=>'Invalid JSON.']);
$action=(string)($body['action']??'');
if($action==='save_routes'){
 $items=$body['routes']??null;if(!is_array($items)||count($items)>50)p56_reply(422,['ok'=>false,'error'=>'Provide at most 50 routes.']);$brokerData=json_decode((string)@file_get_contents($root.'/storage/phase55/'.$uid.'/'.$id.'/brokers.json'),true);$available=[];foreach(($brokerData['brokers']??[]) as $b)if(!empty($b['enabled']))$available[$b['id']]=true;
 $clean=[];$seen=[];foreach($items as $r){if(!is_array($r))p56_reply(422,['ok'=>false,'error'=>'Invalid route.']);$rid=(string)($r['id']??'');$name=trim((string)($r['name']??''));$topic=trim((string)($r['topic']??'events'));$eventType=trim((string)($r['event_type']??'*'));$list=$r['brokers']??[];if(!preg_match('/^[a-f0-9]{16}$/',$rid)||isset($seen[$rid])||$name===''||strlen($name)>80||$topic===''||strlen($topic)>180||strlen($eventType)>100||!is_array($list)||count($list)<1||count($list)>8)p56_reply(422,['ok'=>false,'error'=>'Check route ID, name, topic, event type and broker selection.']);$seen[$rid]=true;$uniq=[];foreach($list as $bid){if(!is_string($bid)||!isset($available[$bid]))p56_reply(422,['ok'=>false,'error'=>'Routes may only reference enabled broker profiles in this workspace.']);$uniq[$bid]=true;}$clean[]=['id'=>$rid,'name'=>$name,'topic'=>$topic,'event_type'=>$eventType?:'*','brokers'=>array_keys($uniq),'enabled'=>(bool)($r['enabled']??true),'max_attempts'=>max(1,min(12,(int)($r['max_attempts']??5))),'base_delay'=>max(1,min(3600,(int)($r['base_delay']??5)))];}
 $tmp=$routesFile.'.tmp';file_put_contents($tmp,json_encode(['routes'=>$clean],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR),LOCK_EX);chmod($tmp,0600);rename($tmp,$routesFile);p56_reply(200,['ok'=>true,'message'=>'Delivery routes saved.']);
}
if($action==='enqueue'){
 $rid=(string)($body['route_id']??'');$event=$body['event']??null;if(!is_array($event)||strlen(json_encode($event,JSON_INVALID_UTF8_SUBSTITUTE)?:'')>65536)p56_reply(422,['ok'=>false,'error'=>'Event must be a JSON object no larger than 64 KB.']);$route=null;foreach(($routes['routes']??[]) as $r)if(($r['id']??'')===$rid&&!empty($r['enabled']))$route=$r;if(!$route)p56_reply(422,['ok'=>false,'error'=>'Enabled delivery route not found.']);
 $eventType=(string)($event['event_type']??'*');if(($route['event_type']??'*')!=='*'&&$route['event_type']!==$eventType)p56_reply(422,['ok'=>false,'error'=>'Event type does not match this route.']);$did=bin2hex(random_bytes(16));$row=['delivery_id'=>$did,'workspace_id'=>$id,'route_id'=>$rid,'event'=>$event,'created_at'=>time(),'attempts'=>0,'next_attempt_at'=>0,'status'=>'pending'];$lock=fopen($base.'/worker.lock','c+b');if(!$lock||!flock($lock,LOCK_EX)){if($lock)fclose($lock);p56_reply(500,['ok'=>false,'error'=>'Unable to lock delivery outbox.']);}$f=$base.'/outbox.jsonl';$h=fopen($f,'ab');if(!$h){flock($lock,LOCK_UN);fclose($lock);p56_reply(500,['ok'=>false,'error'=>'Unable to write delivery outbox.']);}fwrite($h,json_encode($row,JSON_INVALID_UTF8_SUBSTITUTE|JSON_THROW_ON_ERROR)."\n");fflush($h);if(function_exists('fsync'))fsync($h);fclose($h);flock($lock,LOCK_UN);fclose($lock);chmod($f,0600);p56_reply(200,['ok'=>true,'delivery_id'=>$did,'message'=>'Event accepted into the reliable delivery outbox.']);
}
p56_reply(422,['ok'=>false,'error'=>'Unknown action.']);
