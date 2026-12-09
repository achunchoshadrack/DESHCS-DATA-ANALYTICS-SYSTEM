<?php
declare(strict_types=1);
require_once __DIR__.'/phase30_security.php';
require_once __DIR__.'/phase36_notifications.php';

function p35_incident(mysqli $db, ?int $uid, string $kind, string $severity, int $score, string $title, string $detail, ?string $ip=null): void {
    $kind=substr($kind,0,60); $title=substr($title,0,180); $detail=substr($detail,0,1000);
    $ip=$ip??substr((string)($_SERVER['REMOTE_ADDR']??''),0,45);
    $q=$db->prepare("SELECT id FROM phase35_incidents WHERE incident_type=? AND COALESCE(user_id,0)=COALESCE(?,0) AND status IN ('open','investigating') AND created_at>=NOW()-INTERVAL 24 HOUR ORDER BY id DESC LIMIT 1");
    $q->bind_param('si',$kind,$uid); $q->execute(); $old=$q->get_result()->fetch_assoc();
    if($old){$id=(int)$old['id'];$u=$db->prepare('UPDATE phase35_incidents SET risk_score=GREATEST(risk_score,?),severity=IF(severity=\'critical\',severity,?),occurrences=occurrences+1,last_seen_at=NOW(),details=? WHERE id=?');$u->bind_param('issi',$score,$severity,$detail,$id);$u->execute();}
    else{$i=$db->prepare("INSERT INTO phase35_incidents(user_id,incident_type,severity,risk_score,title,details,ip_address,occurrences,created_at,last_seen_at) VALUES(?,?,?,?,?,?,?,1,NOW(),NOW())");$i->bind_param('ississs',$uid,$kind,$severity,$score,$title,$detail,$ip);$i->execute();$id=(int)$db->insert_id;}
    p36_dispatch_incident($db,$uid,$kind,$severity,$score,$title,$detail,$id);
}
function p35_observe_login_success(mysqli $db,int $uid): int {
    $ip=substr((string)($_SERVER['REMOTE_ADDR']??''),0,45);$ua=substr((string)($_SERVER['HTTP_USER_AGENT']??''),0,255);$score=0;$reasons=[];
    $q=$db->prepare('SELECT id,ip_address,user_agent FROM phase34_sessions WHERE user_id=? ORDER BY last_seen_at DESC LIMIT 30');$q->bind_param('i',$uid);$q->execute();$rows=$q->get_result()->fetch_all(MYSQLI_ASSOC);
    if($rows){$knownIp=false;$knownUa=false;foreach($rows as $r){if((string)$r['ip_address']===$ip)$knownIp=true;if((string)$r['user_agent']===$ua)$knownUa=true;}if(!$knownIp){$score+=35;$reasons[]='New IP address';}if(!$knownUa){$score+=25;$reasons[]='New browser or device signature';}}
    else{$reasons[]='First recorded device';}
    if($score>=35){$severity=$score>=60?'critical':'warning';$detail=implode('; ',$reasons).'. Risk score '.$score.'/100.';p30_event($db,$uid,'unfamiliar_login_detected',$severity,'authentication',null,$detail);p35_incident($db,$uid,'unfamiliar_login',$severity,$score,'Unfamiliar sign-in detected',$detail,$ip);}
    return $score;
}
function p35_observe_login_failure(mysqli $db,?int $uid=null): int {
    $ip=substr((string)($_SERVER['REMOTE_ADDR']??''),0,45);$q=$db->prepare("SELECT COUNT(*) n FROM phase30_security_events WHERE event_type='password_login_failed' AND ip_address=? AND created_at>=NOW()-INTERVAL 15 MINUTE");$q->bind_param('s',$ip);$q->execute();$n=(int)($q->get_result()->fetch_assoc()['n']??0);$score=min(100,$n*12);
    if($n>=5){$severity=$n>=10?'critical':'warning';$detail=$n.' failed password sign-in attempts from this IP within 15 minutes.';p35_incident($db,$uid,'password_failure_burst',$severity,$score,'Repeated failed sign-ins',$detail,$ip);p30_event($db,$uid,'password_failure_burst',$severity,'authentication',null,$detail);}
    return $score;
}
function p35_observe_session_ip(mysqli $db,int $uid,string $oldIp,string $newIp): void {
    if($oldIp!==''&&$newIp!==''&&$oldIp!==$newIp){$detail='An active session changed IP address. Previous: '.$oldIp.'; current: '.$newIp.'.';p30_event($db,$uid,'session_ip_changed','warning','session',null,$detail);p35_incident($db,$uid,'session_ip_change','warning',45,'Session IP address changed',$detail,$newIp);}
}
function p35_incident_update(mysqli $db,int $id,int $actor,string $status,string $note=''): void {
    if(!in_array($status,['investigating','resolved','dismissed'],true))throw new RuntimeException('Invalid incident status.');
    $note=substr(trim($note),0,1000);$q=$db->prepare('UPDATE phase35_incidents SET status=?,reviewed_by=?,review_note=?,reviewed_at=NOW() WHERE id=?');$q->bind_param('sisi',$status,$actor,$note,$id);$q->execute();p30_event($db,$actor,'security_incident_'.$status,'info','security_incident',$id,$note);
}
