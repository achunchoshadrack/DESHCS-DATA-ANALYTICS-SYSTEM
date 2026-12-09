<?php
declare(strict_types=1);
require_once __DIR__.'/../app/bootstrap.php';
require_login();
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: no-store, private');
$uid=(int)current_user()['id'];
function p50out(int $status,array $data): void { http_response_code($status); echo json_encode($data,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE); exit; }
$id=(string)($_GET['id']??$_POST['id']??'');
if(!preg_match('/^[a-f0-9]{24}$/',$id)) p50out(400,['ok'=>false,'error'=>'Invalid workspace identifier.']);
$workspace=dirname(__DIR__).'/storage/phase43/'.$uid.'/'.$id;
if(!is_file($workspace.'/source.csv')) p50out(404,['ok'=>false,'error'=>'Dataset workspace not found or not accessible.']);
$base=dirname(__DIR__).'/storage/phase50/'.$uid.'/'.$id; if(!is_dir($base)&&!mkdir($base,0750,true)&&!is_dir($base))p50out(500,['ok'=>false,'error'=>'Unable to create rule storage.']);
$rulesFile=$base.'/rules.json'; $data=json_decode((string)@file_get_contents($rulesFile),true); if(!is_array($data))$data=['rules'=>[]];
function p50_tail(string $path,int $limit=50): array { if(!is_file($path))return []; $fh=fopen($path,'rb');if(!$fh)return []; $size=filesize($path);$start=max(0,$size-131072);if($start>0)fseek($fh,$start);$chunk=stream_get_contents($fh);fclose($fh);$lines=explode("\n",(string)$chunk);if($start>0)array_shift($lines);$out=[];foreach(array_slice($lines,-$limit) as $line){$v=json_decode($line,true);if(is_array($v))$out[]=$v;}return $out; }
if($_SERVER['REQUEST_METHOD']==='GET'){
 $alerts=p50_tail($base.'/alerts.jsonl',50);
 p50out(200,['ok'=>true,'rules'=>$data['rules']??[],'alerts'=>array_reverse($alerts),'processor_state'=>is_file($base.'/state.json')?json_decode((string)file_get_contents($base.'/state.json'),true):['processed'=>0,'failed'=>0]]);
}
if($_SERVER['REQUEST_METHOD']!=='POST')p50out(405,['ok'=>false,'error'=>'Method not allowed.']);
$token=(string)($_SERVER['HTTP_X_CSRF_TOKEN']??''); if(!hash_equals(csrf_token(),$token))p50out(403,['ok'=>false,'error'=>'CSRF validation failed.']);
$raw=file_get_contents('php://input');if(strlen((string)$raw)>16384)p50out(413,['ok'=>false,'error'=>'Request exceeds 16 KB.']);$body=json_decode((string)$raw,true); if(!is_array($body))p50out(400,['ok'=>false,'error'=>'Invalid JSON request.']);
$action=(string)($body['action']??''); $rules=$data['rules']??[]; if(!is_array($rules))$rules=[];
if($action==='save'){
 $name=trim((string)($body['name']??''));$metric=trim((string)($body['metric']??''));$eventType=trim((string)($body['event_type']??'*'));$operator=(string)($body['operator']??'gt');$threshold=$body['threshold']??null;$cooldown=(int)($body['cooldown_seconds']??300);$severity=(string)($body['severity']??'warning');
 if($name===''||strlen($name)>320||!preg_match('/^[a-zA-Z][a-zA-Z0-9_]{0,39}$/',$metric)||!in_array($operator,['gt','gte','lt','lte','eq'],true)||!is_numeric($threshold)||!is_finite((float)$threshold)||!in_array($severity,['info','warning','critical'],true)||($eventType!=='*'&&!preg_match('/^[a-zA-Z][a-zA-Z0-9_.-]{0,39}$/',$eventType)))p50out(422,['ok'=>false,'error'=>'Check the rule name, metric, event type, operator, threshold and severity.']);
 if(count($rules)>=50)p50out(422,['ok'=>false,'error'=>'A workspace can have at most 50 rules.']);
 $rules[]=['id'=>bin2hex(random_bytes(8)),'name'=>$name,'metric'=>$metric,'event_type'=>$eventType,'operator'=>$operator,'threshold'=>(float)$threshold,'cooldown_seconds'=>max(0,min(86400,$cooldown)),'severity'=>$severity,'enabled'=>true,'created_at'=>date(DATE_ATOM)];
}elseif($action==='toggle'||$action==='delete'){
 $rid=(string)($body['rule_id']??'');$found=false;foreach($rules as $i=>$rule){if(($rule['id']??'')===$rid){$found=true;if($action==='delete')array_splice($rules,$i,1);else $rules[$i]['enabled']=!empty($body['enabled']);break;}}if(!$found)p50out(404,['ok'=>false,'error'=>'Rule not found.']);
}else p50out(422,['ok'=>false,'error'=>'Unsupported action.']);
$tmp=$rulesFile.'.'.bin2hex(random_bytes(8)).'.tmp';$json=json_encode(['rules'=>array_values($rules)],JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE);if($json===false||file_put_contents($tmp,$json,LOCK_EX)===false||!rename($tmp,$rulesFile)){@unlink($tmp);p50out(500,['ok'=>false,'error'=>'Unable to save rules.']);}
p50out(200,['ok'=>true,'rules'=>array_values($rules)]);
