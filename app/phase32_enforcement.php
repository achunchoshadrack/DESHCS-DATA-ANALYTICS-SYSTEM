<?php
declare(strict_types=1);
require_once __DIR__.'/phase31_security.php';

/** Resolve/create the Phase 27 governance asset representing a dataset. */
function p32_dataset_asset(mysqli $db, int $datasetId, int $ownerId, string $name=''): int {
    $q=$db->prepare("SELECT id FROM phase27_assets WHERE source_entity_type='dataset' AND source_entity_id=? LIMIT 1");
    $q->bind_param('i',$datasetId);$q->execute();$row=$q->get_result()->fetch_assoc();
    if($row)return (int)$row['id'];
    $name=trim($name)!==''?$name:'Dataset '.$datasetId;
    $type='dataset';$system='DESHCS Data Workspace';$desc='Application dataset access-control asset';$classification='internal';
    $s=$db->prepare("INSERT INTO phase27_assets(user_id,asset_name,asset_type,system_name,description,classification,source_entity_type,source_entity_id) VALUES(?,?,?,?,?,?, 'dataset',?) ON DUPLICATE KEY UPDATE id=LAST_INSERT_ID(id)");
    $s->bind_param('isssssi',$ownerId,$name,$type,$system,$desc,$classification,$datasetId);$s->execute();
    return (int)$db->insert_id;
}
function p32_dataset_permission(mysqli $db,int $datasetId,int $uid,string $required='read'): bool {
    $s=$db->prepare('SELECT id,user_id FROM datasets WHERE id=? LIMIT 1');$s->bind_param('i',$datasetId);$s->execute();$d=$s->get_result()->fetch_assoc();if(!$d)return false;
    if((int)$d['user_id']===$uid)return true;
    $q=$db->prepare("SELECT id FROM phase27_assets WHERE source_entity_type='dataset' AND source_entity_id=? LIMIT 1");$q->bind_param('i',$datasetId);$q->execute();$a=$q->get_result()->fetch_assoc();if(!$a)return false;
    return p30_has_permission($db,(int)$a['id'],$uid,$required);
}
function p32_require_dataset(mysqli $db,int $datasetId,int $uid,string $required='read'): void {
    if(!p32_dataset_permission($db,$datasetId,$uid,$required)){
        p30_event($db,$uid,'dataset_access_denied','warning','dataset',$datasetId,'Required permission: '.$required.'.');
        http_response_code(403);exit('You do not have permission to access this dataset.');
    }
}
function p32_grant_dataset(mysqli $db,int $datasetId,int $ownerId,string $email,string $permission,?string $expiresAt,int $grantedBy): void {
    $s=$db->prepare('SELECT id,user_id,original_filename FROM datasets WHERE id=? AND user_id=?');$s->bind_param('ii',$datasetId,$ownerId);$s->execute();$d=$s->get_result()->fetch_assoc();if(!$d)throw new RuntimeException('Dataset not found or not owned by your account.');
    $email=trim(strtolower($email));if(!filter_var($email,FILTER_VALIDATE_EMAIL))throw new RuntimeException('Enter a valid recipient email address.');
    $u=$db->prepare('SELECT id FROM users WHERE email=? AND status="active" LIMIT 1');$u->bind_param('s',$email);$u->execute();$recipient=$u->get_result()->fetch_assoc();if(!$recipient)throw new RuntimeException('No active DESHCS account was found for that email.');
    $asset=p32_dataset_asset($db,$datasetId,$ownerId,(string)$d['original_filename']);
    p30_grant_permission($db,$asset,$ownerId,(int)$recipient['id'],$permission,$grantedBy,null,$expiresAt);
    p30_event($db,$grantedBy,'dataset_access_granted','info','dataset',$datasetId,'Granted '.$permission.' access to '.$email.'.');
}
function p32_revoke_dataset(mysqli $db,int $datasetId,int $ownerId,int $granteeId,int $actor): void {
    $s=$db->prepare('SELECT id,original_filename FROM datasets WHERE id=? AND user_id=?');$s->bind_param('ii',$datasetId,$ownerId);$s->execute();$d=$s->get_result()->fetch_assoc();if(!$d)throw new RuntimeException('Dataset not found or not owned by your account.');
    $asset=p32_dataset_asset($db,$datasetId,$ownerId,(string)$d['original_filename']);
    $q=$db->prepare("UPDATE phase30_asset_permissions SET status='revoked' WHERE asset_id=? AND owner_user_id=? AND grantee_user_id=?");$q->bind_param('iii',$asset,$ownerId,$granteeId);$q->execute();
    p30_event($db,$actor,'dataset_access_revoked','warning','dataset',$datasetId,'Revoked dataset access for user '.$granteeId.'.');
}
function p32_dataset_mask_modes(mysqli $db,int $datasetId,int $ownerId): array {
    $asset=p32_dataset_asset($db,$datasetId,$ownerId);
    $q=$db->prepare('SELECT column_name,sensitivity FROM phase27_columns WHERE asset_id=? AND sensitivity<>"none"');$q->bind_param('i',$asset);$q->execute();$rows=$q->get_result()->fetch_all(MYSQLI_ASSOC);$m=[];
    foreach($rows as $r){$mode=match($r['sensitivity']){'credential'=>'redact','financial'=>'partial','health'=>'redact','personal'=>'partial','other_sensitive'=>'partial',default=>'partial'};$m[$r['column_name']]=$mode;}return $m;
}
function p32_security_summary(mysqli $db,int $uid): array {
    $s=$db->prepare("SELECT COUNT(*) total,SUM(severity='warning') warnings,SUM(severity='critical') critical FROM phase30_security_events WHERE user_id=? AND created_at>=NOW()-INTERVAL 30 DAY");$s->bind_param('i',$uid);$s->execute();return $s->get_result()->fetch_assoc()?:['total'=>0,'warnings'=>0,'critical'=>0];
}
