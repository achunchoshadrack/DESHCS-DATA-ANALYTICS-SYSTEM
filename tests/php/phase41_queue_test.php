<?php
declare(strict_types=1);
require_once __DIR__.'/../../app/phase41_queue.php';
$tests=[
 'priority lower bound'=>p41_normalize_priority(0)===1,
 'priority upper bound'=>p41_normalize_priority(99)===9,
 'priority preserved'=>p41_normalize_priority(4)===4,
 'retry first delay'=>p41_retry_delay(1)===30,
 'retry exponential delay'=>p41_retry_delay(3)===120,
 'retry delay capped'=>p41_retry_delay(20)===3600,
];$failed=0;foreach($tests as $name=>$ok){echo ($ok?'PASS':'FAIL')." $name\n";if(!$ok)$failed++;}exit($failed?1:0);
