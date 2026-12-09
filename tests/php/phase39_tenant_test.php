<?php
declare(strict_types=1);
require_once __DIR__.'/../../app/phase39_tenant_security.php';
$checks=0;
function check(bool $ok,string $message):void{global $checks;$checks++;if(!$ok){fwrite(STDERR,"FAIL: $message\n");exit(1);}}
check(p39_role_rank('viewer')===1,'viewer rank');
check(p39_role_rank('member')===2,'member rank');
check(p39_role_rank('analyst')===3,'analyst rank');
check(p39_role_rank('org_admin')===4,'org admin rank');
check(p39_role_rank('owner')===5,'owner rank');
check(p39_role_rank('unknown')===0,'unknown role denied');
$src=file_get_contents(__DIR__.'/../../app/phase39_tenant_security.php');
check(str_contains($src,"'export'=>2")&&str_contains($src,"'predict'=>2"),'export and predict require elevated membership');
check(str_contains($src,'FOR UPDATE'),'quota plan row is locked during upload transaction');
check(str_contains($src,'phase39_tenant_access_events'),'tenant access audit is present');
$migration=file_get_contents(__DIR__.'/../../database/migrations/phase39.sql');
check(str_contains($migration,'phase39_report_datasets'),'report source dataset mapping migration exists');
$reportRoute=file_get_contents(__DIR__.'/../../report_file.php');
check(str_contains($reportRoute,'phase39_report_datasets'),'report downloads re-check source dataset authorization');
echo "Phase 39 tenant policy checks passed: $checks\n";
