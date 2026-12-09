<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
require_once dirname(__DIR__).'/app/bootstrap.php';require_once dirname(__DIR__).'/app/phase42_scheduler.php';
$db=db();$dispatched=p42_dispatch_due_schedules($db,100);$recovered=p42_recover_stale_jobs($db,900,250);
echo 'Schedules dispatched: '.$dispatched.PHP_EOL.'Stale jobs recovered: '.$recovered.PHP_EOL;
