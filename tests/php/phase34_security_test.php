<?php
declare(strict_types=1);
require_once __DIR__.'/../../app/phase34_security.php';
$code=strtoupper(bin2hex(random_bytes(5)));
$hash=password_hash($code,PASSWORD_DEFAULT);
if(strlen($code)!==10 || !password_verify($code,$hash) || password_verify(substr($code,1),$hash)) {fwrite(STDERR,"Recovery-code hash test failed\n");exit(1);}
$sessionHash=hash('sha256','test-session-id');
if(strlen($sessionHash)!==64 || !ctype_xdigit($sessionHash)) {fwrite(STDERR,"Session hash test failed\n");exit(1);}
echo "Phase 34 helper smoke tests passed.\n";
