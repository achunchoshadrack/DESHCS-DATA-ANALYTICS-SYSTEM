<?php
declare(strict_types=1);
require_once __DIR__.'/../../app/phase40_tenant_jobs.php';
$cases=[['viewer',1],['member',2],['analyst',3],['org_admin',4],['owner',5],['unknown',0]];
foreach($cases as [$role,$expected]){if(p40_role_rank($role)!==$expected){fwrite(STDERR,"FAIL role {$role}\n");exit(1);}}
if(p40_role_rank('analyst')<3||p40_role_rank('member')>=3||p40_role_rank('org_admin')<4){fwrite(STDERR,"FAIL capability thresholds\n");exit(1);}
echo "Phase 40 policy tests passed: 7 assertions.\n";
