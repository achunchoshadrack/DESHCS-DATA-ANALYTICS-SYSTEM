<?php
declare(strict_types=1);
require_once __DIR__.'/../../app/phase21_database.php';
putenv('DESHCS_DB_VAULT_KEY='.bin2hex(random_bytes(32)));
$secret='Phase21-test-secret';$packed=p21_encrypt($secret);
if(p21_decrypt($packed)!==$secret)throw new RuntimeException('Credential vault round-trip failed.');
foreach(['SELECT 1','WITH cte AS (SELECT 1 AS n) SELECT n FROM cte'] as $sql)p21_safe_select($sql);
foreach(['DELETE FROM customers','SELECT 1; DROP TABLE users','SELECT * FROM t -- comment','UPDATE t SET a=1','DROP TABLE t'] as $sql){$blocked=false;try{p21_safe_select($sql);}catch(RuntimeException){$blocked=true;}if(!$blocked)throw new RuntimeException('Unsafe SQL was not blocked: '.$sql);}
echo "Phase 21 guard tests passed.\n";
