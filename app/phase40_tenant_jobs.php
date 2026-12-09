<?php
declare(strict_types=1);
require_once __DIR__.'/phase39_tenant_security.php';

function p40_role_rank(string $role): int { return ['viewer'=>1,'member'=>2,'analyst'=>3,'org_admin'=>4,'owner'=>5][$role]??0; }
function p40_resource_tenant(mysqli $db,string $type,int $id): ?array {
 if(!in_array($type,['etl_pipeline','warehouse_object'],true)||$id<1) throw new InvalidArgumentException('Invalid tenant resource reference.');
 $q=$db->prepare('SELECT organization_id FROM phase40_resource_tenants WHERE resource_type=? AND resource_id=? LIMIT 1');$q->bind_param('si',$type,$id);$q->execute();$r=$q->get_result()->fetch_assoc();return $r?:null;
}
function p40_assert_resource(mysqli $db,string $type,int $id,int $uid,string $capability='run'): void {
 if(!in_array($capability,['run','manage'],true))throw new InvalidArgumentException('Invalid tenant resource capability.');$tenant=p40_resource_tenant($db,$type,$id);if(!$tenant)return;
 $org=(int)$tenant['organization_id'];$m=p38_membership($db,$org,$uid);$allowed=$m!==null&&p40_role_rank((string)$m['member_role'])>=($capability==='manage'?4:3);
 $q=$db->prepare('SELECT o.status org_status,p.status plan_status,p.starts_at,p.ends_at FROM phase37_organizations o LEFT JOIN phase38_plans p ON p.organization_id=o.id WHERE o.id=?');$q->bind_param('i',$org);$q->execute();$state=$q->get_result()->fetch_assoc();$allowed=$allowed&&$state&&$state['org_status']==='active'&&in_array($state['plan_status'],['trial','active'],true)&&(!$state['starts_at']||strtotime((string)$state['starts_at'])<=time())&&(!$state['ends_at']||strtotime((string)$state['ends_at'])>=time());
 $decision=$allowed?'allowed':'denied';$event='resource_'.$type.'_'.$capability;$detail='Tenant-bound ETL/warehouse resource policy';$log=$db->prepare('INSERT INTO phase40_job_access_audit(organization_id,user_id,resource_type,resource_id,decision,details) VALUES(?,?,?,?,?,?)');$log->bind_param('iisiss',$org,$uid,$type,$id,$decision,$detail);$log->execute();
 if(!$allowed)throw new RuntimeException('Tenant policy denied this ETL or warehouse operation.');
}
function p40_bind_resource(mysqli $db,string $type,int $id,int $org,int $uid): void {
 if(!in_array($type,['etl_pipeline','warehouse_object'],true)||$id<1||$org<1)throw new InvalidArgumentException('Invalid resource assignment.');
 $m=p38_membership($db,$org,$uid);if(!$m||p40_role_rank((string)$m['member_role'])<4)throw new RuntimeException('Organization owner or administrator permission is required.');
 if($type==='etl_pipeline'){$q=$db->prepare('SELECT id FROM phase22_pipelines WHERE id=? AND user_id=?');}else{$q=$db->prepare('SELECT id FROM phase23_objects WHERE id=? AND user_id=?');}
 $q->bind_param('ii',$id,$uid);$q->execute();if(!$q->get_result()->fetch_row())throw new RuntimeException('You can only assign resources that you own.');
 $q=$db->prepare('SELECT status FROM phase37_organizations WHERE id=?');$q->bind_param('i',$org);$q->execute();$r=$q->get_result()->fetch_assoc();if(!$r||$r['status']!=='active')throw new RuntimeException('Organization is not active.');
 $q=$db->prepare('INSERT INTO phase40_resource_tenants(resource_type,resource_id,organization_id,linked_by) VALUES(?,?,?,?) ON DUPLICATE KEY UPDATE organization_id=VALUES(organization_id),linked_by=VALUES(linked_by),linked_at=NOW()');$q->bind_param('siii',$type,$id,$org,$uid);$q->execute();
}
