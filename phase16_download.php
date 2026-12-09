<?php
declare(strict_types=1); require_once __DIR__.'/app/bootstrap.php'; require_login();
$uid=(int)current_user()['id']; $job=(string)($_SESSION['phase16_job']??'');
if((int)($_SESSION['phase16_uid']??0)!==$uid||!preg_match('/^[a-f0-9]{32}$/',$job)){http_response_code(404);exit('Report not found.');}
$format=(string)($_GET['format']??''); $allowed=['pdf'=>['executive_report.pdf','application/pdf'],'docx'=>['executive_report.docx','application/vnd.openxmlformats-officedocument.wordprocessingml.document'],'xlsx'=>['executive_report.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']];
if(!isset($allowed[$format])){http_response_code(400);exit('Unsupported format.');}
$root=realpath(__DIR__.'/storage/phase16/'.$uid.'/'.$job); $file=$root?realpath($root.'/'.$allowed[$format][0]):false;
if(!$root||!$file||!str_starts_with($file,$root.DIRECTORY_SEPARATOR)||!is_file($file)){http_response_code(404);exit('Report file not found.');}
header('Content-Type: '.$allowed[$format][1]);header('Content-Disposition: attachment; filename="DESHCS-Phase16-Report.'.$format.'"');header('Content-Length: '.filesize($file));readfile($file);exit;
