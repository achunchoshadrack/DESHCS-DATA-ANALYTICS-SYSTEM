<?php
declare(strict_types=1);
require_once __DIR__.'/phase31_security.php';
function p34_session_hash(?string $id=null): string { return hash('sha256',$id??session_id()); }
function p34_register_session(mysqli $db,int $uid): void {
 $hash=p34_session_hash();$ua=substr((string)($_SERVER['HTTP_USER_AGENT']??'Unknown browser'),0,255);$ip=substr((string)($_SERVER['REMOTE_ADDR']??''),0,45);$label=substr(preg_replace('/\s+/',' ',$ua)??'Unknown device',0,120);
 $s=$db->prepare("INSERT INTO phase34_sessions(user_id,session_hash,device_label,ip_address,user_agent,last_seen_at,created_at) VALUES(?,?,?,?,?,NOW(),NOW()) ON DUPLICATE KEY UPDATE device_label=VALUES(device_label),ip_address=VALUES(ip_address),user_agent=VALUES(user_agent),last_seen_at=NOW(),revoked_at=NULL");$s->bind_param('issss',$uid,$hash,$label,$ip,$ua);$s->execute();
}
function p34_touch_session(mysqli $db,int $uid): void {
 $hash=p34_session_hash();$s=$db->prepare('SELECT revoked_at,ip_address FROM phase34_sessions WHERE user_id=? AND session_hash=?');$s->bind_param('is',$uid,$hash);$s->execute();$r=$s->get_result()->fetch_assoc();
 if(!$r){p34_register_session($db,$uid);return;} if($r['revoked_at']!==null){$_SESSION=[];session_destroy();http_response_code(401);exit('This session has been revoked. Please sign in again.');}
 $newIp=substr((string)($_SERVER['REMOTE_ADDR']??''),0,45);$oldIp=(string)($r['ip_address']??'');if($oldIp!==$newIp){require_once __DIR__.'/phase35_security.php';p35_observe_session_ip($db,$uid,$oldIp,$newIp);}$s=$db->prepare('UPDATE phase34_sessions SET last_seen_at=NOW(),ip_address=? WHERE user_id=? AND session_hash=?');$s->bind_param('sis',$newIp,$uid,$hash);$s->execute();
}
function p34_generate_recovery_codes(mysqli $db,int $uid,int $count=10): array {
 $count=max(5,min(20,$count));$codes=[];$db->begin_transaction();try{$s=$db->prepare('DELETE FROM phase34_recovery_codes WHERE user_id=?');$s->bind_param('i',$uid);$s->execute();$ins=$db->prepare('INSERT INTO phase34_recovery_codes(user_id,code_hash) VALUES(?,?)');for($i=0;$i<$count;$i++){$code=strtoupper(bin2hex(random_bytes(5)));$hash=password_hash($code,PASSWORD_DEFAULT);$ins->bind_param('is',$uid,$hash);$ins->execute();$codes[]=$code;}$db->commit();p31_audit($db,$uid,'mfa_recovery_codes_regenerated','A new set of one-time recovery codes was generated.');return $codes;}catch(Throwable $e){$db->rollback();throw $e;}
}
function p34_consume_recovery_code(mysqli $db,int $uid,string $code): bool {
 $code=strtoupper(preg_replace('/[^A-Z0-9]/','',$code)??'');if(strlen($code)!==10)return false;$s=$db->prepare('SELECT id,code_hash FROM phase34_recovery_codes WHERE user_id=? AND used_at IS NULL ORDER BY id');$s->bind_param('i',$uid);$s->execute();$rows=$s->get_result()->fetch_all(MYSQLI_ASSOC);foreach($rows as $row){if(password_verify($code,$row['code_hash'])){$u=$db->prepare('UPDATE phase34_recovery_codes SET used_at=NOW() WHERE id=? AND used_at IS NULL');$id=(int)$row['id'];$u->bind_param('i',$id);$u->execute();if($u->affected_rows===1){p31_audit($db,$uid,'mfa_recovery_code_used','A one-time MFA recovery code was consumed.');return true;}}}return false;
}
function p34_remaining_recovery_codes(mysqli $db,int $uid): int {$s=$db->prepare('SELECT COUNT(*) n FROM phase34_recovery_codes WHERE user_id=? AND used_at IS NULL');$s->bind_param('i',$uid);$s->execute();return (int)($s->get_result()->fetch_assoc()['n']??0);}
