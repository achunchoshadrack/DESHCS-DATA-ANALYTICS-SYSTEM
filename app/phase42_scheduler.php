<?php
declare(strict_types=1);
require_once __DIR__.'/phase41_queue.php';

function p42_create_schedule(mysqli $db,int $uid,string $type,int $sourceJobId,int $intervalSeconds,int $priority=5,int $maxAttempts=3): int {
 if(!in_array($type,['warehouse_automation','etl_transfer'],true)) throw new InvalidArgumentException('Unsupported scheduled job type.');
 if($sourceJobId<1 || $intervalSeconds<60 || $intervalSeconds>31536000) throw new InvalidArgumentException('Schedule interval must be between 60 seconds and one year.');
 $map=$type==='warehouse_automation'?['phase25_jobs','object_id','warehouse_object']:['phase22_jobs','pipeline_id','etl_pipeline'];
 [$table,$column,$resourceType]=$map;
 $activeClause=$type==='warehouse_automation'?' AND is_active=1':" AND status IN ('queued','failed','success')";$q=$db->prepare("SELECT id,$column AS resource_id FROM $table WHERE id=? AND user_id=?$activeClause");$q->bind_param('ii',$sourceJobId,$uid);$q->execute();$src=$q->get_result()->fetch_assoc();
 if(!$src) throw new RuntimeException('Source job not found or not owned by this account.');
 p40_assert_resource($db,$resourceType,(int)$src['resource_id'],$uid,'run');
 $tenant=p40_resource_tenant($db,$resourceType,(int)$src['resource_id']);$org=$tenant?(int)$tenant['organization_id']:null;
 $q=$db->prepare('INSERT INTO phase42_schedules(organization_id,user_id,job_type,source_job_id,interval_seconds,priority,max_attempts,next_run_at) VALUES(?,?,?,?,?,?,?,DATE_ADD(NOW(),INTERVAL ? SECOND))');
 $priority=p41_normalize_priority($priority);$maxAttempts=max(1,min(10,$maxAttempts));
 $q->bind_param('iisiiiii',$org,$uid,$type,$sourceJobId,$intervalSeconds,$priority,$maxAttempts,$intervalSeconds);$q->execute();return (int)$db->insert_id;
}
function p42_dispatch_due_schedules(mysqli $db,int $limit=25): int {
 $limit=max(1,min(100,$limit));$db->begin_transaction();
 try{
  $rows=$db->query("SELECT * FROM phase42_schedules WHERE enabled=1 AND next_run_at<=NOW() ORDER BY next_run_at,id LIMIT $limit FOR UPDATE")->fetch_all(MYSQLI_ASSOC);$count=0;
  foreach($rows as $s){
   $type=(string)$s['job_type'];$sourceId=(int)$s['source_job_id'];$uid=(int)$s['user_id'];
   $path=$type==='etl_transfer'?'$.legacy_job_id':'$.automation_job_id';$ref=(string)$sourceId;
   $active=$db->prepare("SELECT id FROM phase41_queue WHERE user_id=? AND job_type=? AND status IN ('queued','running','retry_wait') AND JSON_UNQUOTE(JSON_EXTRACT(payload_json,?))=? LIMIT 1");$active->bind_param('isss',$uid,$type,$path,$ref);$active->execute();
   if($active->get_result()->fetch_assoc()){$q=$db->prepare('UPDATE phase42_schedules SET next_run_at=DATE_ADD(NOW(),INTERVAL ? SECOND) WHERE id=?');$q->bind_param('ii',$s['interval_seconds'],$s['id']);$q->execute();continue;}
   $oldStatus=null;
   try{
    if($type==='etl_transfer'){$q=$db->prepare('SELECT status FROM phase22_jobs WHERE id=? AND user_id=?');$q->bind_param('ii',$sourceId,$uid);$q->execute();$old=$q->get_result()->fetch_assoc();if(!$old)throw new RuntimeException('Scheduled ETL transfer no longer exists.');$oldStatus=(string)$old['status'];if($oldStatus==='success'){$q=$db->prepare("UPDATE phase22_jobs SET status='queued',rows_read=0,rows_written=0,started_at=NULL,finished_at=NULL,error_text=NULL WHERE id=? AND user_id=? AND status='success'");$q->bind_param('ii',$sourceId,$uid);$q->execute();}elseif(!in_array($oldStatus,['queued','failed'],true))throw new RuntimeException('Scheduled ETL transfer is not runnable.');}
    p41_enqueue($db,$uid,$type,$sourceId,[],(int)$s['priority'],(int)$s['max_attempts']);
    $q=$db->prepare('UPDATE phase42_schedules SET last_enqueued_at=NOW(),next_run_at=DATE_ADD(NOW(),INTERVAL ? SECOND) WHERE id=?');$q->bind_param('ii',$s['interval_seconds'],$s['id']);$q->execute();$count++;
   }catch(Throwable $e){if($oldStatus==='success'){$q=$db->prepare("UPDATE phase22_jobs SET status='success' WHERE id=? AND user_id=? AND status='queued'");$q->bind_param('ii',$sourceId,$uid);$q->execute();}$q=$db->prepare('UPDATE phase42_schedules SET enabled=0 WHERE id=?');$q->bind_param('i',$s['id']);$q->execute();}
  }
  $db->commit();return $count;
 }catch(Throwable $e){$db->rollback();throw $e;}
}
function p42_recover_stale_jobs(mysqli $db,int $leaseSeconds=900,int $limit=100): int {
 $leaseSeconds=max(60,min(86400,$leaseSeconds));$limit=max(1,min(500,$limit));$db->begin_transaction();
 try{
  $rows=$db->query("SELECT id,attempts,max_attempts FROM phase41_queue WHERE status='running' AND COALESCE(heartbeat_at,locked_at)<DATE_SUB(NOW(),INTERVAL $leaseSeconds SECOND) ORDER BY locked_at LIMIT $limit FOR UPDATE")->fetch_all(MYSQLI_ASSOC);$n=0;
  foreach($rows as $r){$status=(int)$r['attempts']<(int)$r['max_attempts']?'retry_wait':'failed';$delay=p41_retry_delay((int)$r['attempts']);$id=(int)$r['id'];
   $q=$db->prepare("UPDATE phase41_queue SET status=?,error_text='Worker lease expired; job recovered by scheduler.',available_at=DATE_ADD(NOW(),INTERVAL ? SECOND),finished_at=IF(?='failed',NOW(),NULL),locked_at=NULL,locked_by=NULL,heartbeat_at=NULL,recovered_count=recovered_count+1 WHERE id=? AND status='running'");$q->bind_param('sisi',$status,$delay,$status,$id);$q->execute();$n+=$q->affected_rows;
  }
  $db->commit();return $n;
 }catch(Throwable $e){$db->rollback();throw $e;}
}
function p42_set_org_limit(mysqli $db,int $org,int $concurrency,int $depth): void {
 if($org<1||$concurrency<1||$concurrency>32||$depth<1||$depth>10000)throw new InvalidArgumentException('Invalid organization queue limits.');
 $q=$db->prepare('INSERT INTO phase42_org_limits(organization_id,max_concurrent_jobs,max_queue_depth) VALUES(?,?,?) ON DUPLICATE KEY UPDATE max_concurrent_jobs=VALUES(max_concurrent_jobs),max_queue_depth=VALUES(max_queue_depth)');$q->bind_param('iii',$org,$concurrency,$depth);$q->execute();
}
