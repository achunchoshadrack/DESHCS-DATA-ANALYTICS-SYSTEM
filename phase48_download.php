<?php
declare(strict_types=1);
require_once __DIR__.'/app/bootstrap.php'; require_login();
$id=(string)($_GET['id']??''); $file=(string)($_GET['file']??'');
if(!preg_match('/^[a-f0-9]{24}$/',$id)||!preg_match('/^report_\d{8}_\d{6}_\d{6}\.(pdf|xlsx)$/',$file)) { http_response_code(400); exit('Invalid report reference.'); }
$uid=(int)current_user()['id']; $base=realpath(__DIR__.'/storage/phase48/'.$uid.'/'.$id); $path=$base?realpath($base.DIRECTORY_SEPARATOR.$file):false;
if(!$base||!$path||dirname($path)!==$base||!is_file($path)){http_response_code(404);exit('Report not found.');}
$mime=substr($file,-4)==='.pdf'?'application/pdf':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'; header('Cache-Control: private, no-store'); header('X-Content-Type-Options: nosniff'); header('Content-Type: '.$mime); header('Content-Length: '.filesize($path)); header('Content-Disposition: attachment; filename="'.$file.'"'); readfile($path);
