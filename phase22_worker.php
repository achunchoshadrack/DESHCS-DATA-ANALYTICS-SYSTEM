<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'){http_response_code(404);exit("Not found\n");}
require_once __DIR__.'/app/bootstrap.php';require_once __DIR__.'/app/phase22_etl.php';
$db=db();$limit=1;foreach($argv as $arg)if(str_starts_with($arg,'--limit='))$limit=max(1,min(20,(int)substr($arg,8)));
for($i=0;$i<$limit;$i++){
 $db->begin_transaction();$res=$db->query("SELECT id FROM phase22_jobs WHERE status='queued' ORDER BY created_at,id LIMIT 1 FOR UPDATE");$job=$res->fetch_assoc();
 if(!$job){$db->commit();if($i===0)echo "No queued ETL jobs.\n";break;}
 $id=(int)$job['id'];$u=$db->prepare("UPDATE phase22_jobs SET status='running',started_at=NOW(),error_text=NULL WHERE id=?");$u->bind_param('i',$id);$u->execute();$db->commit();
 try{$counts=p22_run_pipeline($db,$id);$u=$db->prepare("UPDATE phase22_jobs SET status='success',rows_read=?,rows_written=?,finished_at=NOW() WHERE id=?");$u->bind_param('iii',$counts['read'],$counts['written'],$id);$u->execute();$q=$db->prepare('UPDATE phase22_pipelines p JOIN phase22_jobs j ON j.pipeline_id=p.id SET p.last_run_at=NOW() WHERE j.id=?');$q->bind_param('i',$id);$q->execute();echo "Job {$id}: success; {$counts['written']} rows written.\n";}
 catch(Throwable $e){$msg=substr($e->getMessage(),0,1000);$u=$db->prepare("UPDATE phase22_jobs SET status='failed',error_text=?,finished_at=NOW() WHERE id=?");$u->bind_param('si',$msg,$id);$u->execute();echo "Job {$id}: failed: {$msg}\n";}
}
