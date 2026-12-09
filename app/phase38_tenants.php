<?php
declare(strict_types=1);
function p38_membership(mysqli $db,int $org,int $uid): ?array {
 $q=$db->prepare("SELECT m.*,o.name organization_name,o.status organization_status FROM phase38_memberships m JOIN phase37_organizations o ON o.id=m.organization_id WHERE m.organization_id=? AND m.user_id=? AND m.status='active' AND o.status='active' LIMIT 1");
 $q->bind_param('ii',$org,$uid);$q->execute();$r=$q->get_result()->fetch_assoc();return $r?:null;
}
function p38_is_manager(array $m): bool { return in_array($m['member_role']??'', ['owner','org_admin'],true); }
function p38_require_member(mysqli $db,int $org,int $uid,string $minimum='member'): array {
 $m=p38_membership($db,$org,$uid);if(!$m){http_response_code(403);exit('Organization membership required.');}
 $rank=['viewer'=>1,'member'=>2,'analyst'=>2,'org_admin'=>3,'owner'=>4];if(!isset($rank[$minimum])||($rank[$m['member_role']]??0)<$rank[$minimum]){http_response_code(403);exit('Insufficient organization permissions.');}return $m;
}
function p38_usage(mysqli $db,int $org): array {
 $q=$db->prepare("SELECT COUNT(*) users FROM phase38_memberships WHERE organization_id=? AND status='active'");$q->bind_param('i',$org);$q->execute();$users=(int)$q->get_result()->fetch_assoc()['users'];
 $q=$db->prepare('SELECT COUNT(*) datasets,COALESCE(SUM(d.file_size),0) bytes FROM phase38_dataset_tenants t JOIN datasets d ON d.id=t.dataset_id WHERE t.organization_id=?');$q->bind_param('i',$org);$q->execute();$d=$q->get_result()->fetch_assoc();return ['users'=>$users,'datasets'=>(int)$d['datasets'],'bytes'=>(int)$d['bytes']];
}
function p38_can_use_dataset(mysqli $db,int $dataset,int $uid,string $minimum='viewer'): bool {
 $q=$db->prepare('SELECT t.organization_id FROM phase38_dataset_tenants t WHERE t.dataset_id=?');$q->bind_param('i',$dataset);$q->execute();$r=$q->get_result()->fetch_assoc();if(!$r)return false;
 $m=p38_membership($db,(int)$r['organization_id'],$uid);if(!$m)return false;
 $rank=['viewer'=>1,'member'=>2,'analyst'=>2,'org_admin'=>3,'owner'=>4];if(!isset($rank[$minimum]))return false;return ($rank[$m['member_role']]??0)>=$rank[$minimum];
}
function p38_audit(mysqli $db,int $org,?int $actor,string $event,string $details=''): void {
 $q=$db->prepare('INSERT INTO phase38_audit(organization_id,actor_id,event_type,details) VALUES(?,?,?,?)');$q->bind_param('iiss',$org,$actor,$event,$details);$q->execute();
}
function p38_invite_existing_user(mysqli $db,int $org,int $actor,string $email,string $role,?int $department): void {
 if(!in_array($role,['org_admin','analyst','member','viewer'],true))throw new RuntimeException('Invalid organization role.');
 $q=$db->prepare("SELECT id FROM users WHERE email=? AND status='active'");$q->bind_param('s',$email);$q->execute();$u=$q->get_result()->fetch_assoc();if(!$u)throw new RuntimeException('An active existing account with this email was not found.');$uid=(int)$u['id'];
 $q=$db->prepare('SELECT max_users FROM phase38_plans WHERE organization_id=? AND status IN (\'trial\',\'active\') AND (ends_at IS NULL OR ends_at>=NOW())');$q->bind_param('i',$org);$q->execute();$plan=$q->get_result()->fetch_assoc();if(!$plan)throw new RuntimeException('Organization plan is not active.');$usage=p38_usage($db,$org);$q=$db->prepare("SELECT id,member_role FROM phase38_memberships WHERE organization_id=? AND user_id=?");$q->bind_param('ii',$org,$uid);$q->execute();$existing=$q->get_result()->fetch_assoc();if($existing&&$existing['member_role']==='owner')throw new RuntimeException('The organization owner cannot be changed through member management.');if(!$existing&&$usage['users']>=(int)$plan['max_users'])throw new RuntimeException('Organization user limit reached.');
 if($department!==null){$q=$db->prepare('SELECT id FROM phase37_departments WHERE id=? AND organization_id=?');$q->bind_param('ii',$department,$org);$q->execute();if(!$q->get_result()->fetch_assoc())throw new RuntimeException('Department does not belong to this organization.');}
 $q=$db->prepare("INSERT INTO phase38_memberships(organization_id,user_id,department_id,member_role,status,invited_by) VALUES(?,?,?,?, 'active',?) ON DUPLICATE KEY UPDATE department_id=VALUES(department_id),member_role=VALUES(member_role),status='active',invited_by=VALUES(invited_by)");$q->bind_param('iiisi',$org,$uid,$department,$role,$actor);$q->execute();p38_audit($db,$org,$actor,'member_added',$email.' as '.$role);
}
