<?php
declare(strict_types=1);
require_once __DIR__.'/../app/bootstrap.php';
require_login();
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store, private');
$uid=(int)current_user()['id'];
function p51_reply(int $status,array $data): void { http_response_code($status); echo json_encode($data,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE); exit; }
$id=(string)($_GET['id']??$_POST['id']??'');
if(!preg_match('/^[a-f0-9]{24}$/',$id)) p51_reply(400,['ok'=>false,'error'=>'Invalid workspace identifier.']);
$project=dirname(__DIR__);$workspace=$project.'/storage/phase43/'.$uid.'/'.$id;
if(!is_file($workspace.'/source.csv')) p51_reply(404,['ok'=>false,'error'=>'Dataset workspace not found or not accessible.']);
$base=$project.'/storage/phase51/'.$uid.'/'.$id;
if(!is_dir($base)&&!mkdir($base,0750,true)&&!is_dir($base))p51_reply(500,['ok'=>false,'error'=>'Unable to create monitoring storage.']);
$configFile=$base.'/config.json';$config=json_decode((string)@file_get_contents($configFile),true);
$defaults=['enabled'=>true,'window_size'=>50,'min_samples'=>8,'z_threshold'=>3.0,'correlation_window_seconds'=>300,'max_history_per_metric'=>500];
if(!is_array($config))$config=$defaults;else $config=array_merge($defaults,$config);
$state=json_decode((string)@file_get_contents($base.'/state.json'),true);if(!is_array($state))$state=['processed'=>0,'failed'=>0];
$snapshot=json_decode((string)@file_get_contents($base.'/snapshot.json'),true);if(!is_array($snapshot))$snapshot=['metrics'=>[],'open_anomalies'=>0];
$anomalies=json_decode((string)@file_get_contents($base.'/anomalies.json'),true);if(!is_array($anomalies))$anomalies=[];
if($_SERVER['REQUEST_METHOD']==='GET'){
 $records=array_values(array_filter($anomalies,fn($x)=>is_array($x)&&in_array($x['record_type']??'', ['anomaly','correlation','processing_error'],true)));
 p51_reply(200,['ok'=>true,'config'=>$config,'state'=>['processed'=>(int)($state['processed']??0),'failed'=>(int)($state['failed']??0),'last_processed_at'=>$state['last_processed_at']??null], 'snapshot'=>$snapshot,'records'=>array_reverse(array_slice($records,-100))]);
}
if($_SERVER['REQUEST_METHOD']!=='POST')p51_reply(405,['ok'=>false,'error'=>'Method not allowed.']);
$token=(string)($_SERVER['HTTP_X_CSRF_TOKEN']??'');if(!hash_equals(csrf_token(),$token))p51_reply(403,['ok'=>false,'error'=>'CSRF validation failed.']);
$input=fopen('php://input','rb');$rawBody=$input?stream_get_contents($input,16385):false;if(is_resource($input))fclose($input);
if($rawBody===false)p51_reply(400,['ok'=>false,'error'=>'Unable to read request body.']);
if(strlen($rawBody)>16384)p51_reply(413,['ok'=>false,'error'=>'Request body is too large.']);
$body=json_decode($rawBody,true);if(!is_array($body))p51_reply(400,['ok'=>false,'error'=>'Invalid JSON request.']);
$action=(string)($body['action']??'');
if($action==='config'){
 $window=(int)($body['window_size']??50);$minimum=(int)($body['min_samples']??8);$z=(float)($body['z_threshold']??3);$correlation=(int)($body['correlation_window_seconds']??300);$enabled=filter_var($body['enabled']??true,FILTER_VALIDATE_BOOLEAN);
 if($window<5||$window>500||$minimum<3||$minimum>$window||!is_finite($z)||$z<1.5||$z>10||$correlation<30||$correlation>3600)p51_reply(422,['ok'=>false,'error'=>'Window, sample count, anomaly sensitivity or correlation period is outside allowed limits.']);
 $config=array_merge($config,['enabled'=>$enabled,'window_size'=>$window,'min_samples'=>$minimum,'z_threshold'=>$z,'correlation_window_seconds'=>$correlation]);
 $tmp=$configFile.'.tmp';if(file_put_contents($tmp,json_encode($config,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE),LOCK_EX)===false||!rename($tmp,$configFile))p51_reply(500,['ok'=>false,'error'=>'Unable to save monitoring configuration.']);
 p51_reply(200,['ok'=>true,'config'=>$config]);
}
if($action==='status'){
 $anomalyId=(string)($body['anomaly_id']??'');$status=(string)($body['status']??'');if(!preg_match('/^[a-f0-9]{32}$/',$anomalyId)||!in_array($status,['acknowledged','resolved'],true))p51_reply(422,['ok'=>false,'error'=>'Invalid anomaly identifier or status.']);
 $found=false;foreach($anomalies as &$record){if(($record['record_type']??'')==='anomaly'&&($record['anomaly_id']??'')===$anomalyId){$record['status']=$status;$record['updated_at']=date(DATE_ATOM);$found=true;break;}}unset($record);if(!$found)p51_reply(404,['ok'=>false,'error'=>'Anomaly record not found.']);
 $tmp=$base.'/anomalies.json.tmp';if(file_put_contents($tmp,json_encode($anomalies,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE),LOCK_EX)===false||!rename($tmp,$base.'/anomalies.json'))p51_reply(500,['ok'=>false,'error'=>'Unable to update anomaly status.']);
 p51_reply(200,['ok'=>true,'status'=>$status]);
}
p51_reply(422,['ok'=>false,'error'=>'Unsupported action.']);
