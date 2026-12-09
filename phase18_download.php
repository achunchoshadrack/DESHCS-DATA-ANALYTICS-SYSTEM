<?php
declare(strict_types=1); require_once __DIR__.'/app/bootstrap.php'; require_login();
$uid=(int)current_user()['id'];$id=(string)($_GET['id']??'');$format=(string)($_GET['format']??'');
if(!preg_match('/^[a-f0-9]{24}$/',$id)||!in_array($format,['xlsx','pdf','csv'],true)){http_response_code(400);exit('Invalid download request.');}
$dir=__DIR__.'/storage/phase18/'.$uid.'/'.$id;$source=$dir.'/source.csv';$cfg=$dir.'/config.json';$analysis=$dir.'/analysis.json';
if(!is_file($source)||!is_file($cfg)||!is_file($analysis)){http_response_code(404);exit('Report not found.');}
try {
 $pc=require __DIR__.'/config/python.php';$py=(string)($pc['executable']??'python');$script=__DIR__.'/python_engine/phase18_bi.py';$file=$dir.'/export_'.bin2hex(random_bytes(12)).'.'.$format;
 $cmd=[$py,$script,'--input',$source,'--config',$cfg,'--output',$file,'--export',$format];$pipes=[];$proc=proc_open($cmd,[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes,__DIR__);
 if(!is_resource($proc))throw new RuntimeException('Could not start Python export process.');
 fclose($pipes[0]);$stdout=stream_get_contents($pipes[1]);$stderr=stream_get_contents($pipes[2]);fclose($pipes[1]);fclose($pipes[2]);$code=proc_close($proc);$payload=json_decode($stdout,true);
 if($code!==0||!is_array($payload)||empty($payload['ok'])||!is_file($file))throw new RuntimeException((string)($payload['error']??trim($stderr)?:'Report export failed.'));
 $real=realpath($file);$base=realpath($dir);if(!$real||!$base||!str_starts_with($real,$base.DIRECTORY_SEPARATOR))throw new RuntimeException('Invalid report path.');
 $mime=['xlsx'=>'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','pdf'=>'application/pdf','csv'=>'text/csv'][$format];header('Content-Type: '.$mime);header('Content-Disposition: attachment; filename="DESHCS-Phase18-'.$id.'.'.$format.'"');header('Content-Length: '.filesize($real));readfile($real);@unlink($real);exit;
} catch(Throwable $e){if(isset($file)&&is_file($file))@unlink($file);http_response_code(500);exit('Unable to generate report: '.htmlspecialchars($e->getMessage(),ENT_QUOTES,'UTF-8'));}
