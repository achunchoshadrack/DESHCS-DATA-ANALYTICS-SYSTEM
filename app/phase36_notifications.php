<?php
declare(strict_types=1);
require_once __DIR__.'/phase30_security.php';

function p36_severity(string $severity): string { return in_array($severity,['info','warning','critical'],true)?$severity:'info'; }
function p36_safe_action_url(?string $url): ?string { if($url===null||$url===''||str_starts_with($url,'/')||str_contains($url,'..'))return null;return preg_match('/^[A-Za-z0-9_.\/-]+(?:\?[A-Za-z0-9_=&%-]*)?$/',$url)?substr($url,0,255):null; }
function p36_preferences(mysqli $db,int $uid): array {
 $s=$db->prepare('SELECT in_app_enabled,email_enabled,security_alerts,admin_alerts,auto_protect FROM phase36_preferences WHERE user_id=?');$s->bind_param('i',$uid);$s->execute();$r=$s->get_result()->fetch_assoc();
 return $r?:['in_app_enabled'=>1,'email_enabled'=>0,'security_alerts'=>1,'admin_alerts'=>1,'auto_protect'=>1];
}
function p36_notify_user(mysqli $db,int $uid,string $type,string $severity,string $title,string $body,?string $link=null): void {
 $p=p36_preferences($db,$uid);if(empty($p['security_alerts']))return;
 $type=substr($type,0,60);$severity=p36_severity($severity);$title=substr($title,0,180);$body=substr($body,0,2000);$link=p36_safe_action_url($link);
 if(!empty($p['in_app_enabled'])){$s=$db->prepare('INSERT INTO phase36_notifications(user_id,notification_type,severity,title,body,action_url,created_at) VALUES(?,?,?,?,?,?,NOW())');$s->bind_param('isssss',$uid,$type,$severity,$title,$body,$link);$s->execute();}
 if(!empty($p['email_enabled']))p36_queue_email($db,$uid,$title,$body);
}
function p36_queue_email(mysqli $db,int $uid,string $subject,string $body): void {
 $s=$db->prepare('SELECT email FROM users WHERE id=? AND status="active"');$s->bind_param('i',$uid);$s->execute();$email=(string)($s->get_result()->fetch_assoc()['email']??'');if(!filter_var($email,FILTER_VALIDATE_EMAIL))return;
 $subject=substr($subject,0,180);$body=substr($body,0,4000);$q=$db->prepare("INSERT INTO phase36_email_queue(user_id,recipient_email,subject,body,status,created_at) VALUES(?,?,?,?,'pending',NOW())");$q->bind_param('isss',$uid,$email,$subject,$body);$q->execute();
}
function p36_dispatch_incident(mysqli $db,?int $uid,string $type,string $severity,int $score,string $title,string $detail,int $incidentId): void {
 if($uid!==null){$p=p36_preferences($db,$uid);p36_notify_user($db,$uid,'security_'.$type,$severity,$title,$detail,'phase35.php');if(!empty($p['auto_protect'])&&$severity==='critical')p36_apply_protection($db,$uid,'Critical security incident: '.$title,15);}
 if($uid===null||$severity==='critical'){$res=$db->query("SELECT id FROM users WHERE status='active' AND role IN ('admin','super_admin')");while($a=$res->fetch_assoc()){$aid=(int)$a['id'];$p=p36_preferences($db,$aid);if(!empty($p['admin_alerts']))p36_notify_user($db,$aid,'security_admin_incident',$severity,'Security incident requires attention',$title.': '.$detail,'phase35.php');}}
}
function p36_apply_protection(mysqli $db,int $uid,string $reason,int $minutes=15): void {
 if(p36_protection_status($db,$uid)!==null)return;
 $minutes=max(5,min(60,$minutes));$reason=substr($reason,0,500);$q=$db->prepare("INSERT INTO phase36_account_protections(user_id,reason,expires_at,created_at) VALUES(?,?,DATE_ADD(NOW(),INTERVAL ? MINUTE),NOW()) ON DUPLICATE KEY UPDATE reason=VALUES(reason),expires_at=GREATEST(expires_at,VALUES(expires_at)),created_at=NOW(),released_at=NULL");$q->bind_param('isi',$uid,$reason,$minutes);$q->execute();p30_event($db,$uid,'temporary_account_protection_applied','critical','account',$uid,$reason.' Temporary protection: '.$minutes.' minutes.');
 p36_notify_user($db,$uid,'temporary_protection','critical','Temporary account protection applied',$reason.' Sign-in is temporarily paused. If this was not you, contact an administrator.','phase36.php');
}
function p36_protection_status(mysqli $db,int $uid): ?array {$q=$db->prepare('SELECT reason,expires_at FROM phase36_account_protections WHERE user_id=? AND released_at IS NULL AND expires_at>NOW() LIMIT 1');$q->bind_param('i',$uid);$q->execute();return $q->get_result()->fetch_assoc()?:null;}
function p36_mark_read(mysqli $db,int $uid,int $id): void {$q=$db->prepare('UPDATE phase36_notifications SET read_at=NOW() WHERE id=? AND user_id=? AND read_at IS NULL');$q->bind_param('ii',$id,$uid);$q->execute();}
function p36_unread_count(mysqli $db,int $uid): int {$q=$db->prepare('SELECT COUNT(*) n FROM phase36_notifications WHERE user_id=? AND read_at IS NULL');$q->bind_param('i',$uid);$q->execute();return (int)($q->get_result()->fetch_assoc()['n']??0);}
function p36_update_preferences(mysqli $db,int $uid,array $v): void {$a=isset($v['in_app_enabled'])?1:0;$b=isset($v['email_enabled'])?1:0;$c=isset($v['security_alerts'])?1:0;$d=isset($v['admin_alerts'])?1:0;$e=isset($v['auto_protect'])?1:0;$q=$db->prepare('INSERT INTO phase36_preferences(user_id,in_app_enabled,email_enabled,security_alerts,admin_alerts,auto_protect) VALUES(?,?,?,?,?,?) ON DUPLICATE KEY UPDATE in_app_enabled=VALUES(in_app_enabled),email_enabled=VALUES(email_enabled),security_alerts=VALUES(security_alerts),admin_alerts=VALUES(admin_alerts),auto_protect=VALUES(auto_protect)');$q->bind_param('iiiiii',$uid,$a,$b,$c,$d,$e);$q->execute();}
