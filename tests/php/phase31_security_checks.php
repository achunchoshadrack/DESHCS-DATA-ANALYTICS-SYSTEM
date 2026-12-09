<?php
declare(strict_types=1);
require_once __DIR__.'/app/phase31_security.php';
$checks=[];
$secret=p31_base32_encode('12345678901234567890');
$checks['RFC 6238 TOTP known vector']=p31_totp($secret,1)==='287082';
$checks['TOTP verifier accepts current vector']=p31_verify_totp($secret,'287082',59);
$checks['TOTP verifier rejects invalid code']=!p31_verify_totp($secret,'000000',59);
putenv('DESHCS_SECURITY_KEY=phase31-test-key-'.str_repeat('x',40));
$plain='JBSWY3DPEHPK3PXP';$cipher=p31_encrypt_secret($plain);
$checks['AES-256-GCM encryption round trip']=p31_decrypt_secret($cipher)===$plain;
$checks['Ciphertext does not expose plaintext']=!str_contains($cipher,$plain);
$checks['Partial masking']=p30_mask_cell('Achuncho','partial')!=='Achuncho';
foreach($checks as $name=>$ok)echo ($ok?'PASS':'FAIL').' '.$name.PHP_EOL;
if(in_array(false,$checks,true))exit(1);
