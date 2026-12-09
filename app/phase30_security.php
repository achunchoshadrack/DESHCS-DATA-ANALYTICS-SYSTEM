<?php
declare(strict_types=1);
require_once __DIR__.'/phase27_governance.php';

function p30_event(mysqli $db, ?int $uid, string $type, string $severity='info', ?string $entityType=null, ?int $entityId=null, string $details=''): void {
    $severity=in_array($severity,['info','warning','critical'],true)?$severity:'info';
    $ip=substr((string)($_SERVER['REMOTE_ADDR']??''),0,45);$ua=substr((string)($_SERVER['HTTP_USER_AGENT']??''),0,255);$details=substr($details,0,500);
    $s=$db->prepare('INSERT INTO phase30_security_events(user_id,event_type,severity,entity_type,entity_id,ip_address,user_agent,details) VALUES(?,?,?,?,?,?,?,?)');
    $s->bind_param('isssisss',$uid,$type,$severity,$entityType,$entityId,$ip,$ua,$details);$s->execute();
}
function p30_grant_permission(mysqli $db,int $assetId,int $owner,int $grantee,string $permission,int $grantedBy,?int $requestId=null,?string $expiresAt=null): void {
    if(!in_array($permission,['read','export','edit','administer'],true))throw new RuntimeException('Invalid permission level.');
    if($owner===$grantee)throw new RuntimeException('The owner already has full access.');
    if($expiresAt!==null){$expiry=strtotime($expiresAt);if($expiry===false||$expiry<=time())throw new RuntimeException('Permission expiry must be a valid future date.');}
    $q=$db->prepare('SELECT user_id FROM phase27_assets WHERE id=?');$q->bind_param('i',$assetId);$q->execute();$a=$q->get_result()->fetch_assoc();if(!$a||(int)$a['user_id']!==$owner)throw new RuntimeException('Asset ownership could not be verified.');
    $q=$db->prepare('SELECT id FROM users WHERE id=?');$q->bind_param('i',$grantee);$q->execute();if(!$q->get_result()->fetch_assoc())throw new RuntimeException('Grantee account was not found.');
    $q=$db->prepare("INSERT INTO phase30_asset_permissions(asset_id,owner_user_id,grantee_user_id,permission,source_request_id,granted_by,expires_at,status) VALUES(?,?,?,?,?,?,?,'active') ON DUPLICATE KEY UPDATE owner_user_id=VALUES(owner_user_id),source_request_id=VALUES(source_request_id),granted_by=VALUES(granted_by),expires_at=VALUES(expires_at),status='active'");
    $q->bind_param('iiisiis',$assetId,$owner,$grantee,$permission,$requestId,$grantedBy,$expiresAt);$q->execute();p30_event($db,$grantedBy,'asset_permission_granted','info','asset',$assetId,'Granted '.$permission.' access to user '.$grantee.'.');
}
function p30_sync_access_request(mysqli $db,int $requestId,int $reviewer): void {
    $q=$db->prepare('SELECT id,asset_id,asset_owner_id,requester_id,requested_access,status FROM phase29_access_requests WHERE id=?');$q->bind_param('i',$requestId);$q->execute();$r=$q->get_result()->fetch_assoc();if(!$r)return;
    if($r['status']==='approved')p30_grant_permission($db,(int)$r['asset_id'],(int)$r['asset_owner_id'],(int)$r['requester_id'],(string)$r['requested_access'],$reviewer,$requestId);
    elseif($r['status']==='revoked'){$q=$db->prepare("UPDATE phase30_asset_permissions SET status='revoked' WHERE source_request_id=?");$q->bind_param('i',$requestId);$q->execute();p30_event($db,$reviewer,'asset_permission_revoked','warning','asset',(int)$r['asset_id'],'Access request '.$requestId.' was revoked.');}
}
function p30_has_permission(mysqli $db,int $assetId,int $uid,string $required='read'): bool {
    $rank=['read'=>1,'export'=>2,'edit'=>3,'administer'=>4];if(!isset($rank[$required]))return false;
    $q=$db->prepare('SELECT user_id FROM phase27_assets WHERE id=?');$q->bind_param('i',$assetId);$q->execute();$a=$q->get_result()->fetch_assoc();if(!$a)return false;if((int)$a['user_id']===$uid)return true;
    $q=$db->prepare("SELECT permission FROM phase30_asset_permissions WHERE asset_id=? AND grantee_user_id=? AND status='active' AND (expires_at IS NULL OR expires_at>NOW())");$q->bind_param('ii',$assetId,$uid);$q->execute();$rows=$q->get_result()->fetch_all(MYSQLI_ASSOC);
    foreach($rows as $row)if(($rank[$row['permission']]??0)>=$rank[$required])return true;return false;
}
function p30_require_asset_permission(mysqli $db,int $assetId,int $uid,string $required='read'): void {
    if(!p30_has_permission($db,$assetId,$uid,$required)){p30_event($db,$uid,'asset_permission_denied','warning','asset',$assetId,'Required permission: '.$required.'.');http_response_code(403);exit('You do not have permission to access this asset.');}
}
function p30_mask_cell(string $value,string $mode='partial'): string {
    if($value==='')return '';if($mode==='redact')return '[REDACTED]';
    if($mode==='email'&&filter_var($value,FILTER_VALIDATE_EMAIL)){$p=explode('@',$value,2);return substr($p[0],0,1).str_repeat('*',max(2,strlen($p[0])-1)).'@'.$p[1];}
    if($mode==='phone'){$digits=preg_replace('/\D+/','',$value)??'';return $digits===''?'***':str_repeat('*',max(0,strlen($digits)-3)).substr($digits,-3);}
    $len=function_exists('mb_strlen')?mb_strlen($value):strlen($value);if($len<3)return str_repeat('*',$len);$keep=max(1,(int)floor($len*.2));$prefix=function_exists('mb_substr')?mb_substr($value,0,$keep):substr($value,0,$keep);return $prefix.str_repeat('*',$len-$keep);
}
function p30_create_retention_rule(mysqli $db,int $uid,array $v): int {
    $name=trim((string)($v['rule_name']??''));$target=(string)($v['target_type']??'');$days=(int)($v['retention_days']??0);$action=(string)($v['action']??'review');
    if($name===''||strlen($name)>160||!in_array($target,['dataset','report','audit_log','temporary_file'],true)||$days<1||$days>36500||!in_array($action,['review','archive','delete'],true))throw new RuntimeException('Enter a valid retention rule.');
    $enabled=isset($v['enabled'])?1:0;$s=$db->prepare('INSERT INTO phase30_retention_rules(user_id,rule_name,target_type,retention_days,action,enabled) VALUES(?,?,?,?,?,?)');$s->bind_param('issisi',$uid,$name,$target,$days,$action,$enabled);$s->execute();p30_event($db,$uid,'retention_rule_created','info','retention_rule',(int)$db->insert_id,$name.($enabled?' (enabled for evaluation)':' (disabled)'));return (int)$db->insert_id;
}
function p30_mask_csv_row(array $row,array $columnModes): array {foreach($columnModes as $column=>$mode)if(array_key_exists($column,$row))$row[$column]=p30_mask_cell((string)$row[$column],(string)$mode);return $row;}
