<?php
declare(strict_types=1);
require_once __DIR__.'/phase40_tenant_jobs.php';

function p41_normalize_priority(int $priority): int { return max(1,min(9,$priority)); }
function p41_retry_delay(int $attempt): int { return min(3600,30*(2 ** max(0,min(7,$attempt-1)))); }
function p41_enqueue(mysqli $db,int $uid,string $type,int $resourceId,array $payload=[],int $priority=5,int $maxAttempts=3): int {
 $map=['warehouse_automation'=>['warehouse_object','phase25_jobs'],'etl_transfer'=>['etl_pipeline','phase22_jobs']];
 if(!isset($map[$type])||$resourceId<1)throw new InvalidArgumentException('Unsupported job type or resource.');
 [$resourceType,$table]=$map[$type];
 if($type==='warehouse_automation'){$q=$db->prepare('SELECT id,user_id,object_id FROM phase25_jobs WHERE id=? AND user_id=? AND is_active=1');}else{$q=$db->prepare("SELECT id,user_id,pipeline_id FROM phase22_jobs WHERE id=? AND user_id=? AND status IN ('queued','failed')");}
 $q->bind_param('ii',$resourceId,$uid);$q->execute();$source=$q->get_result()->fetch_assoc();if(!$source)throw new RuntimeException('Job not found or not owned by this account.');
 $linkedId=$type==='warehouse_automation'?(int)$source['object_id']:(int)$source['pipeline_id'];p40_assert_resource($db,$resourceType,$linkedId,$uid,'run');
 $tenant=p40_resource_tenant($db,$resourceType,$linkedId);$org=$tenant?(int)$tenant['organization_id']:null;
 if($type==='etl_transfer')$payload=['legacy_job_id'=>$resourceId]+$payload;else $payload=['automation_job_id'=>$resourceId]+$payload;
 $check=$db->prepare("SELECT id FROM phase41_queue WHERE user_id=? AND job_type=? AND status IN ('queued','running','retry_wait') AND JSON_UNQUOTE(JSON_EXTRACT(payload_json,?))=? LIMIT 1");$path=$type==='etl_transfer'?'$.legacy_job_id':'$.automation_job_id';$ref=(string)$resourceId;$check->bind_param('isss',$uid,$type,$path,$ref);$check->execute();if($check->get_result()->fetch_assoc())throw new RuntimeException('This source job is already active in the centralized queue.');
 $json=json_encode($payload,JSON_THROW_ON_ERROR);$priority=p41_normalize_priority($priority);$maxAttempts=max(1,min(10,$maxAttempts));
 if($org){$lim=$db->prepare('SELECT max_queue_depth FROM phase42_org_limits WHERE organization_id=?');$lim->bind_param('i',$org);$lim->execute();$lr=$lim->get_result()->fetch_assoc();$depth=(int)($lr['max_queue_depth']??100);$cnt=$db->prepare("SELECT COUNT(*) n FROM phase41_queue WHERE organization_id=? AND status IN ('queued','retry_wait','running')");$cnt->bind_param('i',$org);$cnt->execute();if((int)$cnt->get_result()->fetch_assoc()['n'] >= $depth)throw new RuntimeException('Organization queue-depth limit reached.');}
 $q=$db->prepare('INSERT INTO phase41_queue(organization_id,user_id,job_type,resource_type,resource_id,payload_json,priority,max_attempts) VALUES(?,?,?,?,?,?,?,?)');$q->bind_param('iissisii',$org,$uid,$type,$resourceType,$linkedId,$json,$priority,$maxAttempts);$q->execute();return (int)$db->insert_id;
}
function p41_claim(mysqli $db,string $workerId): ?array {
 $db->begin_transaction();try{
  $r=$db->query("SELECT q.id FROM phase41_queue q LEFT JOIN phase42_org_limits l ON l.organization_id=q.organization_id WHERE q.status IN ('queued','retry_wait') AND q.available_at<=NOW() AND (q.organization_id IS NULL OR (SELECT COUNT(*) FROM phase41_queue active WHERE active.organization_id=q.organization_id AND active.status='running') < COALESCE(l.max_concurrent_jobs,2)) ORDER BY q.priority ASC,q.id ASC LIMIT 1 FOR UPDATE")->fetch_assoc();
  if(!$r){$db->commit();return null;}$id=(int)$r['id'];
  $q=$db->prepare("UPDATE phase41_queue SET status='running',attempts=attempts+1,locked_at=NOW(),heartbeat_at=NOW(),locked_by=?,started_at=COALESCE(started_at,NOW()),error_text=NULL WHERE id=? AND status IN ('queued','retry_wait')");$q->bind_param('si',$workerId,$id);$q->execute();if($q->affected_rows!==1){$db->rollback();return null;}
  $q=$db->prepare('SELECT * FROM phase41_queue WHERE id=?');$q->bind_param('i',$id);$q->execute();$job=$q->get_result()->fetch_assoc();$db->commit();return $job?:null;
 }catch(Throwable $e){$db->rollback();throw $e;}
}
function p41_execute(mysqli $db,array $job): array {
 $uid=(int)$job['user_id'];$payload=json_decode((string)$job['payload_json'],true,512,JSON_THROW_ON_ERROR);
 p40_assert_resource($db,(string)$job['resource_type'],(int)$job['resource_id'],$uid,'run');
 if($job['job_type']==='warehouse_automation'){
  require_once __DIR__.'/phase25_automation.php';return p25_run_job($db,(int)$payload['automation_job_id'],$uid,(int)($payload['limit']??10000));
 }
 if($job['job_type']==='etl_transfer'){
  require_once __DIR__.'/phase22_etl.php';$legacy=(int)$payload['legacy_job_id'];
  $q=$db->prepare("UPDATE phase22_jobs SET status='running' WHERE id=? AND user_id=? AND status IN ('queued','pending','failed')");$q->bind_param('ii',$legacy,$uid);$q->execute();if($q->affected_rows!==1)throw new RuntimeException('ETL transfer is not in a runnable state.');
  try{$result=p22_run_pipeline($db,$legacy);$q=$db->prepare("UPDATE phase22_jobs SET status='success',finished_at=NOW(),error_text=NULL WHERE id=? AND user_id=?");$q->bind_param('ii',$legacy,$uid);$q->execute();return $result;}
  catch(Throwable $e){$msg=substr($e->getMessage(),0,1000);$q=$db->prepare("UPDATE phase22_jobs SET status='failed',finished_at=NOW(),error_text=? WHERE id=? AND user_id=?");$q->bind_param('sii',$msg,$legacy,$uid);$q->execute();throw $e;}
 }
 throw new RuntimeException('No handler is registered for this job type.');
}
function p41_finish(mysqli $db,int $id,string $workerId,array $result): void {
 $json=json_encode($result,JSON_THROW_ON_ERROR);$q=$db->prepare("UPDATE phase41_queue SET status='succeeded',result_json=?,finished_at=NOW(),duration_ms=TIMESTAMPDIFF(MICROSECOND,started_at,NOW()) DIV 1000,locked_at=NULL,heartbeat_at=NULL,locked_by=NULL WHERE id=? AND status='running' AND locked_by=?");$q->bind_param('sis',$json,$id,$workerId);$q->execute();if($q->affected_rows!==1)throw new RuntimeException('Job lease was lost before completion could be recorded.');
}
function p41_fail(mysqli $db,array $job,string $workerId,Throwable $error): void {
 $id=(int)$job['id'];$attempt=(int)$job['attempts'];$max=(int)$job['max_attempts'];$retry=$attempt<$max;$delay=p41_retry_delay($attempt);$status=$retry?'retry_wait':'failed';$msg=substr($error->getMessage(),0,1000);
 $q=$db->prepare("UPDATE phase41_queue SET status=?,error_text=?,available_at=DATE_ADD(NOW(),INTERVAL ? SECOND),finished_at=IF(?='failed',NOW(),NULL),locked_at=NULL,heartbeat_at=NULL,locked_by=NULL WHERE id=? AND status='running' AND locked_by=?");$q->bind_param('ssisis',$status,$msg,$delay,$status,$id,$workerId);$q->execute();
}
