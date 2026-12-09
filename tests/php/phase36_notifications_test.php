<?php
declare(strict_types=1);
require_once __DIR__.'/../../app/phase36_notifications.php';
$checks=[
 'valid critical severity'=>p36_severity('critical')==='critical',
 'unknown severity downgraded'=>p36_severity('fatal')==='info',
 'warning severity retained'=>p36_severity('warning')==='warning',
 'relative route accepted'=>p36_safe_action_url('phase35.php')==='phase35.php',
 'query route accepted'=>p36_safe_action_url('phase35.php?tab=open')==='phase35.php?tab=open',
 'external URL rejected'=>p36_safe_action_url('https://evil.example')===null,
 'protocol-relative URL rejected'=>p36_safe_action_url('//evil.example')===null,
 'parent traversal rejected'=>p36_safe_action_url('../phase35.php')===null,
 'javascript URL rejected'=>p36_safe_action_url('javascript:alert(1)')===null,
 'empty action omitted'=>p36_safe_action_url('')===null,
];$failed=0;foreach($checks as $name=>$ok){echo ($ok?'PASS':'FAIL').' '.$name.PHP_EOL;if(!$ok)$failed++;}exit($failed?1:0);
