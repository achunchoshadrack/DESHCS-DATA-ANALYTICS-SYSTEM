<?php
declare(strict_types=1);
require_once dirname(__DIR__,2).'/app/phase41_queue.php';
require_once dirname(__DIR__,2).'/app/phase42_scheduler.php';
$checks=0;function check42(bool $ok,string $name):void{global $checks;if(!$ok)throw new RuntimeException('FAIL '.$name);$checks++;echo "PASS $name\n";}
check42(p41_normalize_priority(-1)===1,'priority lower bound');
check42(p41_normalize_priority(20)===9,'priority upper bound');
check42(p41_retry_delay(1)===30,'first retry delay');
check42(p41_retry_delay(4)===240,'exponential retry delay');
check42(p41_retry_delay(20)===3600,'retry delay cap');
foreach([0,59,31536001] as $bad){$thrown=false;try{p42_create_schedule(new mysqli(),1,'warehouse_automation',1,$bad);}catch(Throwable $e){$thrown=true;}check42($thrown,'reject invalid interval '.$bad);}
$thrown=false;try{p42_create_schedule(new mysqli(),1,'invalid',1,3600);}catch(Throwable $e){$thrown=true;}check42($thrown,'reject unsupported schedule type');
echo "Total: $checks checks passed\n";
