<?php
declare(strict_types=1);
require_once __DIR__.'/../app/bootstrap.php'; require_login();
header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: no-store, private');
$uid=(int)current_user()['id']; $id=(string)($_GET['id']??'');
function p59_reply(int $s,array $d):never{http_response_code($s);echo json_encode($d,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE);exit;}
if(!preg_match('/^[a-f0-9]{24}$/',$id))p59_reply(400,['ok'=>false,'error'=>'Invalid workspace identifier.']);
$root=dirname(__DIR__); if(!is_file($root.'/storage/phase43/'.$uid.'/'.$id.'/source.csv'))p59_reply(404,['ok'=>false,'error'=>'Workspace not found or inaccessible.']);
$base=$root.'/storage/phase56/'.$uid.'/'.$id; if(!is_dir($base)&&!mkdir($base,0750,true)&&!is_dir($base))p59_reply(500,['ok'=>false,'error'=>'Unable to initialize workspace storage.']);
$read=static function(string $f):array{$o=[];if(!is_file($f))return $o;foreach(file($f,FILE_IGNORE_NEW_LINES|FILE_SKIP_EMPTY_LINES)?:[] as $l){$x=json_decode($l,true);if(is_array($x))$o[]=$x;}return $o;};
if($_SERVER['REQUEST_METHOD']==='GET'){
 $policy=json_decode((string)@file_get_contents($base.'/phase59-policy.json'),true);if(!is_array($policy))$policy=['enabled'=>true,'retention_count'=>10,'include_broker_profiles'=>true,'require_hmac'=>false];
 $dir=$root.'/storage/phase59/'.$uid.'/'.$id.'/backups';$backups=[];if(is_dir($dir))foreach(glob($dir.'/backup-*.zip')?:[] as $f)$backups[]=['name'=>basename($f),'backup_id'=>substr(basename($f),7,-4),'size_bytes'=>filesize($f),'modified_at'=>filemtime($f)];usort($backups,fn($a,$b)=>$b['modified_at']<=>$a['modified_at']);
 p59_reply(200,['ok'=>true,'policy'=>$policy,'backups'=>array_slice($backups,0,100),'security_audit'=>$read($base.'/phase59-security-audit.jsonl'),'backup_audit'=>$read($base.'/phase59-backup-audit.jsonl'),'request_pending'=>is_file($base.'/phase59-backup-request.json')]);
}
if($_SERVER['REQUEST_METHOD']!=='POST')p59_reply(405,['ok'=>false,'error'=>'Method not allowed.']);
if(!hash_equals(csrf_token(),(string)($_SERVER['HTTP_X_CSRF_TOKEN']??'')))p59_reply(403,['ok'=>false,'error'=>'CSRF validation failed.']);
$b=json_decode((string)file_get_contents('php://input'),true);if(!is_array($b))p59_reply(400,['ok'=>false,'error'=>'Invalid JSON.']);
if(($b['action']??'')==='save_policy'){
 $p=$b['policy']??[];if(!is_array($p))p59_reply(422,['ok'=>false,'error'=>'Policy settings required.']);
 $clean=['enabled'=>(bool)($p['enabled']??true),'retention_count'=>max(1,min(100,(int)($p['retention_count']??10))),'include_broker_profiles'=>(bool)($p['include_broker_profiles']??true),'require_hmac'=>(bool)($p['require_hmac']??false)];
 if($clean['require_hmac']&&strlen((string)getenv('DESHCS_BACKUP_SIGNING_KEY'))<32)p59_reply(422,['ok'=>false,'error'=>'Configure DESHCS_BACKUP_SIGNING_KEY with at least 32 characters before requiring signed backups.']);
 $tmp=$base.'/phase59-policy.json.tmp';file_put_contents($tmp,json_encode($clean,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR),LOCK_EX);chmod($tmp,0600);rename($tmp,$base.'/phase59-policy.json');p59_reply(200,['ok'=>true,'policy'=>$clean]);
}
if(($b['action']??'')==='request_backup'){
 $request=['requested_at'=>time(),'requested_by'=>$uid,'status'=>'requested'];$dir=$root.'/storage/phase59/'.$uid.'/'.$id;if(!is_dir($dir)&&!mkdir($dir,0750,true)&&!is_dir($dir))p59_reply(500,['ok'=>false,'error'=>'Unable to create backup request directory.']);$tmp=$dir.'/phase59-backup-request.json.tmp';file_put_contents($tmp,json_encode($request),LOCK_EX);chmod($tmp,0600);rename($tmp,$dir.'/phase59-backup-request.json');p59_reply(202,['ok'=>true,'message'=>'Backup request queued. Run the Phase 59 worker to process it.']);
}
p59_reply(422,['ok'=>false,'error'=>'Unknown action.']);
