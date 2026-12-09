<?php
declare(strict_types=1);
require_once __DIR__.'/app/bootstrap.php';
require_once __DIR__.'/app/phase32_enforcement.php';
require_once __DIR__.'/app/phase39_tenant_security.php';
require_login();
$db=db();$uid=(int)current_user()['id'];$id=(int)($_GET['id']??0);
$q=$db->prepare("SELECT id,user_id,original_filename,storage_path,file_extension,status FROM datasets WHERE id=? AND status='ready' LIMIT 1");
$q->bind_param('i',$id);$q->execute();$dataset=$q->get_result()->fetch_assoc();
if(!$dataset){http_response_code(404);exit('Dataset not found.');}
p39_require_dataset($db,$id,$uid,'export');
$ext=strtolower((string)$dataset['file_extension']);
if(!in_array($ext,['csv','tsv','txt'],true)){http_response_code(415);exit('Secure direct export currently supports CSV, TSV and TXT datasets. Convert other formats to CSV first.');}
$base=realpath(__DIR__.'/uploads/datasets/'.(int)$dataset['user_id']);
$path=realpath(__DIR__.'/'.(string)$dataset['storage_path']);
if(!$base||!$path||!is_file($path)||!str_starts_with($path,$base.DIRECTORY_SEPARATOR)){p30_event($db,$uid,'dataset_export_path_rejected','critical','dataset',$id,'Dataset path failed storage containment validation.');http_response_code(404);exit('Dataset file unavailable.');}
$modes=p32_dataset_mask_modes($db,$id,(int)$dataset['user_id']);
$delimiter=$ext==='tsv'?"\t":',';$in=fopen($path,'rb');if(!$in){http_response_code(500);exit('Could not open dataset.');}
$first=fgetcsv($in,0,$delimiter);if($first===false){fclose($in);http_response_code(422);exit('Dataset is empty or unreadable.');}
$headers=array_map(static fn($v)=>(string)$v,$first);if(isset($headers[0]))$headers[0]=preg_replace('/^\xEF\xBB\xBF/','',$headers[0]);$safeCell=static function($value): string {$value=(string)$value;if(!is_numeric($value)&&preg_match('/^[\s\x00-\x1F]*[=+@-]/u',$value))return '\''.$value;return $value;};$safeHeaders=array_map($safeCell,$headers);$bom="\xEF\xBB\xBF";
$filename='DESHCS_dataset_'.$id.'_'.date('Ymd_His').'.csv';
header('Content-Type: text/csv; charset=utf-8');header('Content-Disposition: attachment; filename="'.$filename.'"');header('X-Content-Type-Options: nosniff');header('Cache-Control: no-store');
$out=fopen('php://output','wb');fwrite($out,$bom);fputcsv($out,$safeHeaders);
while(($values=fgetcsv($in,0,$delimiter))!==false){$row=[];foreach($headers as $i=>$name)$row[$name]=$values[$i]??'';$row=p30_mask_csv_row($row,$modes);fputcsv($out,array_map($safeCell,array_values($row)));}
fclose($in);fclose($out);p30_event($db,$uid,'dataset_export_completed','info','dataset',$id,'CSV export generated with sensitivity masking where metadata labels exist.');exit;
