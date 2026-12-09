<?php
declare(strict_types=1);
require_once __DIR__.'/phase38_tenants.php';
require_once __DIR__.'/phase32_enforcement.php';

/** Resolve the tenant boundary for a dataset. Null means legacy personal/shared dataset. */
function p39_dataset_tenant(mysqli $db, int $datasetId): ?array {
    $q=$db->prepare('SELECT t.organization_id,o.name organization_name,o.status organization_status,p.status plan_status,p.starts_at,p.ends_at FROM phase38_dataset_tenants t JOIN phase37_organizations o ON o.id=t.organization_id LEFT JOIN phase38_plans p ON p.organization_id=t.organization_id WHERE t.dataset_id=? LIMIT 1');
    $q->bind_param('i',$datasetId);$q->execute();$r=$q->get_result()->fetch_assoc();return $r?:null;
}
function p39_role_rank(string $role): int { return ['viewer'=>1,'member'=>2,'analyst'=>3,'org_admin'=>4,'owner'=>5][$role]??0; }
function p39_dataset_allowed(mysqli $db,int $datasetId,int $uid,string $capability='read'): bool {
    $capabilities=['read'=>1,'analyze'=>2,'export'=>2,'predict'=>2,'manage'=>4];if(!isset($capabilities[$capability]))return false;$required=$capabilities[$capability];
    $tenant=p39_dataset_tenant($db,$datasetId);
    if($tenant){
        if($tenant['organization_status']!=='active'||!in_array($tenant['plan_status'],['trial','active'],true))return false;
        if(!empty($tenant['starts_at'])&&strtotime((string)$tenant['starts_at'])>time())return false;
        if(!empty($tenant['ends_at'])&&strtotime((string)$tenant['ends_at'])<time())return false;
        $membership=p38_membership($db,(int)$tenant['organization_id'],$uid);
        return $membership!==null&&p39_role_rank((string)$membership['member_role']) >= $required;
    }
    // Personal/shared datasets continue to use Phase 32 permissions.
    return p32_dataset_permission($db,$datasetId,$uid,match($capability){'read'=>'read','analyze','export','predict'=>'export','manage'=>'administer'});
}
function p39_require_dataset(mysqli $db,int $datasetId,int $uid,string $capability='read'): void {
    $allowed=p39_dataset_allowed($db,$datasetId,$uid,$capability);
    $tenant=p39_dataset_tenant($db,$datasetId);
    if($tenant){$log=$db->prepare('INSERT INTO phase39_tenant_access_events(organization_id,user_id,dataset_id,capability,decision,reason) VALUES(?,?,?,?,?,?)');$org=(int)$tenant['organization_id'];$decision=$allowed?'allowed':'denied';$reason=$allowed?'Policy check passed':'Membership, plan, role or dataset permission check failed';$log->bind_param('iiisss',$org,$uid,$datasetId,$capability,$decision,$reason);$log->execute();}
    if(!$allowed){
        http_response_code(403);exit('Access denied by dataset or organization security policy.');
    }
}
function p39_filter_datasets(mysqli $db,array $datasets,int $uid,string $capability='read'): array {
    return array_values(array_filter($datasets,static fn($d)=>p39_dataset_allowed($db,(int)$d['id'],$uid,$capability)));
}
function p39_check_org_storage(mysqli $db,int $orgId,int $incomingBytes=0): void {
    if($incomingBytes<0)throw new RuntimeException('Invalid upload size.');
    $q=$db->prepare("SELECT max_storage_bytes,max_datasets FROM phase38_plans WHERE organization_id=? AND status IN ('trial','active') AND (starts_at IS NULL OR starts_at<=NOW()) AND (ends_at IS NULL OR ends_at>=NOW()) LIMIT 1 FOR UPDATE");
    $q->bind_param('i',$orgId);$q->execute();$plan=$q->get_result()->fetch_assoc();if(!$plan)throw new RuntimeException('Organization plan is inactive, not yet started or expired.');
    $q=$db->prepare("SELECT COUNT(*) dataset_count,COALESCE(SUM(d.file_size),0) used_bytes FROM phase38_dataset_tenants t JOIN datasets d ON d.id=t.dataset_id WHERE t.organization_id=? AND d.status NOT IN ('failed','archived')");$q->bind_param('i',$orgId);$q->execute();$usage=$q->get_result()->fetch_assoc();
    if((int)$usage['dataset_count'] >= (int)$plan['max_datasets'])throw new RuntimeException('Organization dataset quota has been reached.');
    if((int)$usage['used_bytes']+$incomingBytes>(int)$plan['max_storage_bytes'])throw new RuntimeException('Organization storage quota would be exceeded.');
}

/** Validate an organization selection for an upload; return null for a personal upload. */
function p39_upload_organization(mysqli $db,int $orgId,int $uid,int $incomingBytes): ?int {
    if($orgId<=0)return null;
    $membership=p38_membership($db,$orgId,$uid);
    if(!$membership||!in_array($membership['member_role'],['owner','org_admin','analyst','member'],true))throw new RuntimeException('You do not have upload access in this organization.');
    p39_check_org_storage($db,$orgId,$incomingBytes);
    return $orgId;
}

function p39_filter_datasets_for_analysis(mysqli $db,array $rows,int $uid): array {
    return array_values(array_filter($rows,static function($r)use($db,$uid){
        if(empty($r['dataset_id']))return (int)($r['user_id']??$uid)===$uid;
        return p39_dataset_allowed($db,(int)$r['dataset_id'],$uid,'analyze');
    }));
}
