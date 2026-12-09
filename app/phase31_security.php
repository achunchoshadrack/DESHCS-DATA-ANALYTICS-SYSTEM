<?php
declare(strict_types=1);
require_once __DIR__.'/phase30_security.php';

function p31_secret_key(): string {
    $raw=(string)(getenv('DESHCS_SECURITY_KEY')?:'');
    if($raw===''){$localKey=__DIR__.'/../config/security.local.php';if(is_file($localKey)){$local=require $localKey;if(is_array($local))$raw=(string)($local['security_key']??'');}}
    if(strlen($raw)<32) throw new RuntimeException('Set DESHCS_SECURITY_KEY to a random secret of at least 32 characters before enabling Phase 31 security features.');
    return hash('sha256',$raw,true);
}
function p31_fingerprint(string $email,string $ip): string { return hash_hmac('sha256',strtolower(trim($email)).'|'.$ip,p31_secret_key()); }
function p31_login_state(mysqli $db,string $fingerprint): array {
    $s=$db->prepare('SELECT failed_count,lock_until FROM phase31_login_throttle WHERE fingerprint=?');$s->bind_param('s',$fingerprint);$s->execute();$r=$s->get_result()->fetch_assoc();
    if(!$r)return ['locked'=>false,'remaining'=>5];
    if($r['lock_until'] && strtotime((string)$r['lock_until'])>time())return ['locked'=>true,'until'=>$r['lock_until'],'remaining'=>0];
    return ['locked'=>false,'remaining'=>max(0,5-(int)$r['failed_count'])];
}
function p31_login_failure(mysqli $db,string $fingerprint): void {
    $s=$db->prepare("INSERT INTO phase31_login_throttle(fingerprint,failed_count,window_started_at,last_attempt_at) VALUES(?,1,NOW(),NOW()) ON DUPLICATE KEY UPDATE failed_count=IF(window_started_at<NOW()-INTERVAL 15 MINUTE,1,failed_count+1),window_started_at=IF(window_started_at<NOW()-INTERVAL 15 MINUTE,NOW(),window_started_at),last_attempt_at=NOW(),lock_until=IF(failed_count>=5,NOW()+INTERVAL 15 MINUTE,NULL)");$s->bind_param('s',$fingerprint);$s->execute();
}
function p31_login_success(mysqli $db,string $fingerprint): void {$s=$db->prepare('DELETE FROM phase31_login_throttle WHERE fingerprint=?');$s->bind_param('s',$fingerprint);$s->execute();}
function p31_encrypt_secret(string $secret): string {$iv=random_bytes(12);$tag='';$cipher=openssl_encrypt($secret,'aes-256-gcm',p31_secret_key(),OPENSSL_RAW_DATA,$iv,$tag);if($cipher===false)throw new RuntimeException('Could not protect the MFA secret.');return base64_encode($iv.$tag.$cipher);}
function p31_decrypt_secret(string $stored): string {$raw=base64_decode($stored,true);if($raw===false||strlen($raw)<29)throw new RuntimeException('Stored MFA secret is invalid.');$plain=openssl_decrypt(substr($raw,28),'aes-256-gcm',p31_secret_key(),OPENSSL_RAW_DATA,substr($raw,0,12),substr($raw,12,16));if($plain===false)throw new RuntimeException('Could not decrypt MFA secret. Check DESHCS_SECURITY_KEY.');return $plain;}
function p31_base32_encode(string $data): string {$alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';$bits='';foreach(str_split($data) as $c)$bits.=str_pad(decbin(ord($c)),8,'0',STR_PAD_LEFT);$out='';foreach(str_split($bits,5) as $chunk){if(strlen($chunk)<5)$chunk=str_pad($chunk,5,'0');$out.=$alphabet[bindec($chunk)];}return $out;}
function p31_base32_decode(string $s): string {$alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';$s=strtoupper(preg_replace('/[^A-Z2-7]/','',$s)??'');$bits='';foreach(str_split($s) as $c){$p=strpos($alphabet,$c);if($p===false)throw new RuntimeException('Invalid authenticator secret.');$bits.=str_pad(decbin($p),5,'0',STR_PAD_LEFT);} $out='';foreach(str_split($bits,8) as $b)if(strlen($b)===8)$out.=chr(bindec($b));return $out;}
function p31_totp(string $secret,int $timeSlice): string {$key=p31_base32_decode($secret);$counter=pack('N2',0,$timeSlice);$hash=hash_hmac('sha1',$counter,$key,true);$offset=ord($hash[19])&15;$value=((ord($hash[$offset])&127)<<24)|((ord($hash[$offset+1])&255)<<16)|((ord($hash[$offset+2])&255)<<8)|(ord($hash[$offset+3])&255);return str_pad((string)($value%1000000),6,'0',STR_PAD_LEFT);}
function p31_verify_totp(string $secret,string $code,?int $now=null): bool {$code=preg_replace('/\D/','',$code)??'';if(strlen($code)!==6)return false;$slice=(int)floor(($now??time())/30);for($i=-1;$i<=1;$i++)if(hash_equals(p31_totp($secret,$slice+$i),$code))return true;return false;}
function p31_mfa_record(mysqli $db,int $uid): ?array {$s=$db->prepare('SELECT encrypted_secret,enabled_at FROM phase31_mfa WHERE user_id=?');$s->bind_param('i',$uid);$s->execute();$r=$s->get_result()->fetch_assoc();return $r?:null;}
function p31_audit(mysqli $db,?int $uid,string $event,string $details=''): void {p30_event($db,$uid,$event,'info','security',null,$details);}
