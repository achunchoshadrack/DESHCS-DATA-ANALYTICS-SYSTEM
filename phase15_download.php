<?php
declare(strict_types=1);
require_once __DIR__.'/app/bootstrap.php'; require_login();
$path=(string)($_SESSION['phase15_cleaned']??''); $uid=(int)current_user()['id'];
$root=realpath(__DIR__.'/storage/phase15/'.$uid); $resolved=$path!==''?realpath($path):false;
if ((int)($_SESSION['phase15_uid']??0)!==$uid || !$root || !$resolved || !str_starts_with($resolved,$root.DIRECTORY_SEPARATOR) || !is_file($resolved)) { http_response_code(404); exit('Cleaned dataset not found. Run the pipeline again.'); }
header('Content-Type: text/csv; charset=utf-8'); header('Content-Disposition: attachment; filename="deshcs_phase15_cleaned.csv"'); header('X-Content-Type-Options: nosniff'); readfile($resolved); @unlink($resolved); unset($_SESSION['phase15_cleaned'],$_SESSION['phase15_uid']); exit;
