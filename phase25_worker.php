<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'){http_response_code(404);exit("Not found\n");}
require_once __DIR__.'/app/bootstrap.php';require_once __DIR__.'/app/phase25_automation.php';
$db=db();$q=$db->query("SELECT id,user_id FROM phase25_jobs WHERE is_active=1 AND (next_run_at IS NULL OR next_run_at<=NOW()) ORDER BY next_run_at,id LIMIT 20");$jobs=$q->fetch_all(MYSQLI_ASSOC);$ok=0;$failed=0;foreach($jobs as $j){try{$r=p25_run_job($db,(int)$j['id'],(int)$j['user_id']);$ok++;fwrite(STDOUT,'Job '.$j['id'].': success, '.$r['rows_written']." written\n");}catch(Throwable $e){$failed++;fwrite(STDERR,'Job '.$j['id'].': '.$e->getMessage()."\n");}}fwrite(STDOUT,'Completed. Success='.$ok.' Failed='.$failed.PHP_EOL);exit($failed?1:0);
