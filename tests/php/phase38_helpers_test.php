<?php
declare(strict_types=1);
require_once __DIR__.'/../../app/phase38_tenants.php';
$checks=0;
function check(bool $ok,string $label):void{global $checks;$checks++;if(!$ok)throw new RuntimeException('FAIL: '.$label);echo "PASS: {$label}\n";}
check(p38_is_manager(['member_role'=>'owner']),'owner is manager');
check(p38_is_manager(['member_role'=>'org_admin']),'organization admin is manager');
check(!p38_is_manager(['member_role'=>'analyst']),'analyst is not manager');
check(!p38_is_manager(['member_role'=>'viewer']),'viewer is not manager');
check(function_exists('p38_membership'),'membership helper exists');
check(function_exists('p38_can_use_dataset'),'tenant dataset guard exists');
echo "{$checks} checks passed.\n";
