<?php
declare(strict_types=1);
$root=dirname(__DIR__,2);
$source=file_get_contents($root.'/app/phase35_security.php');
$checks=[
 'login success detector'=>str_contains($source,'function p35_observe_login_success'),
 'failed login detector'=>str_contains($source,'function p35_observe_login_failure'),
 'session IP detector'=>str_contains($source,'function p35_observe_session_ip'),
 'incident workflow'=>str_contains($source,'function p35_incident_update'),
 'risk scoring'=>str_contains($source,'$score+=35')&&str_contains($source,'$score+=25'),
 '15-minute failure window'=>str_contains($source,'INTERVAL 15 MINUTE'),
 '24-hour incident grouping'=>str_contains($source,'INTERVAL 24 HOUR'),
 'incident migration'=>is_file($root.'/database/migrations/phase35.sql'),
 'monitoring dashboard'=>is_file($root.'/phase35.php'),
];
$failed=0;foreach($checks as $name=>$ok){echo ($ok?'PASS':'FAIL').' '.$name.PHP_EOL;if(!$ok)$failed++;}exit($failed?1:0);
