<?php
declare(strict_types=1);
// CLI worker: php scripts/phase41_worker.php [--once] [--sleep=3] [--worker=name]
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
require_once dirname(__DIR__).'/app/bootstrap.php';require_once dirname(__DIR__).'/app/phase41_queue.php';require_once dirname(__DIR__).'/app/phase42_scheduler.php';
$db=db();$once=in_array('--once',$argv,true);$sleep=3;$worker=gethostname().'-'.getmypid();foreach($argv as $arg){if(substr($arg,0,8)==='--sleep=')$sleep=max(1,min(30,(int)substr($arg,8)));if(substr($arg,0,9)==='--worker=')$worker=preg_replace('/[^A-Za-z0-9_.-]/','_',substr($arg,9))?:$worker;}
$done=0;$failed=0;$lastMaintenance=0;
do{
 if(time()-$lastMaintenance>=30){try{p42_dispatch_due_schedules($db,25);p42_recover_stale_jobs($db,900,50);}catch(Throwable $maintenanceError){fwrite(STDERR,'Scheduler maintenance: '.$maintenanceError->getMessage().PHP_EOL);}$lastMaintenance=time();}
 $hb=$db->prepare('INSERT INTO phase41_worker_heartbeats(worker_id,hostname,last_seen_at) VALUES(?,?,NOW()) ON DUPLICATE KEY UPDATE hostname=VALUES(hostname),last_seen_at=NOW()');$host=gethostname()?:'unknown';$hb->bind_param('ss',$worker,$host);$hb->execute();
 $job=p41_claim($db,$worker);
 if(!$job){if($once)break;sleep($sleep);continue;}
 try{$hbJob=$db->prepare('UPDATE phase41_queue SET heartbeat_at=NOW() WHERE id=? AND locked_by=?');$hbJob->bind_param('is',$job['id'],$worker);$hbJob->execute();$jobStarted=microtime(true);$result=p41_execute($db,$job);p41_finish($db,(int)$job['id'],$worker,$result);$done++;$counter=$db->prepare('UPDATE phase41_worker_heartbeats SET jobs_completed=jobs_completed+1,last_seen_at=NOW() WHERE worker_id=?');$counter->bind_param('s',$worker);$counter->execute();$jobMs=(int)((microtime(true)-$jobStarted)*1000);$metric=$db->prepare('UPDATE phase41_worker_heartbeats SET memory_peak_bytes=?,last_job_duration_ms=? WHERE worker_id=?');$mem=memory_get_peak_usage(true);$metric->bind_param('iis',$mem,$jobMs,$worker);$metric->execute();echo 'SUCCESS job #'.$job['id'].' ('.$jobMs.' ms)'.PHP_EOL;}
 catch(Throwable $e){$jobMs=isset($jobStarted)?(int)((microtime(true)-$jobStarted)*1000):0;p41_fail($db,$job,$worker,$e);$failed++;$counter=$db->prepare('UPDATE phase41_worker_heartbeats SET jobs_failed=jobs_failed+1,memory_peak_bytes=?,last_job_duration_ms=?,last_seen_at=NOW() WHERE worker_id=?');$mem=memory_get_peak_usage(true);$counter->bind_param('iis',$mem,$jobMs,$worker);$counter->execute();fwrite(STDERR,'FAILED job #'.$job['id'].': '.$e->getMessage().PHP_EOL);}
 if($once)break;
}while(true);
$u=$db->prepare('UPDATE phase41_worker_heartbeats SET last_seen_at=NOW() WHERE worker_id=?');$u->bind_param('s',$worker);$u->execute();echo "Worker $worker stopped; succeeded=$done failed=$failed".PHP_EOL;
