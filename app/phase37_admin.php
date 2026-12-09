<?php
declare(strict_types=1);
function p37_is_admin(array $user): bool { return in_array((string)($user['role']??''),['admin','super_admin'],true); }
function p37_require_admin(array $user): void { if(!p37_is_admin($user)){http_response_code(403);exit('Administrator access required.');} }
function p37_settings(mysqli $db): array { $r=$db->query('SELECT setting_key,setting_value FROM phase37_settings');$out=[];while($x=$r->fetch_assoc())$out[$x['setting_key']]=$x['setting_value'];return $out; }
function p37_save_settings(mysqli $db,int $uid,array $input): void {
 $allowed=['platform_name'=>['max'=>120],'maintenance_mode'=>['max'=>1],'default_timezone'=>['max'=>80],'support_email'=>['max'=>190]];
 foreach($allowed as $key=>$rule){$v=trim((string)($input[$key]??($key==='maintenance_mode'?'0':'')));if(strlen($v)>$rule['max'])throw new RuntimeException('Setting too long: '.$key);if($key==='maintenance_mode'&&!in_array($v,['0','1'],true))throw new RuntimeException('Invalid maintenance mode.');if($key==='support_email'&&$v!==''&&!filter_var($v,FILTER_VALIDATE_EMAIL))throw new RuntimeException('Enter a valid support email.');if($key==='default_timezone'&&!in_array($v,timezone_identifiers_list(),true))throw new RuntimeException('Select a valid timezone.');$q=$db->prepare('INSERT INTO phase37_settings(setting_key,setting_value,updated_by) VALUES(?,?,?) ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value),updated_by=VALUES(updated_by)');$q->bind_param('ssi',$key,$v,$uid);$q->execute();}
}
function p37_health(mysqli $db): array {
 $checks=[];$checks[]=['name'=>'Database connection','status'=>'ok','detail'=>'Connected to MySQL/MariaDB'];
 $checks[]=['name'=>'PHP runtime','status'=>version_compare(PHP_VERSION,'8.1.0','>=')?'ok':'warning','detail'=>'PHP '.PHP_VERSION.' (8.1+ recommended)'];
 $checks[]=['name'=>'MySQLi extension','status'=>extension_loaded('mysqli')?'ok':'critical','detail'=>extension_loaded('mysqli')?'Enabled':'Missing'];
 $checks[]=['name'=>'JSON extension','status'=>extension_loaded('json')?'ok':'critical','detail'=>extension_loaded('json')?'Enabled':'Missing'];
 $checks[]=['name'=>'Upload directory','status'=>is_dir(BASE_PATH.'/uploads/datasets')&&is_writable(BASE_PATH.'/uploads/datasets')?'ok':'warning','detail'=>'uploads/datasets should exist and be writable'];
 $checks[]=['name'=>'Backup directory','status'=>is_dir(BASE_PATH.'/storage/backups')&&is_writable(BASE_PATH.'/storage/backups')?'ok':'warning','detail'=>'storage/backups should be writable and web-inaccessible'];
 $tables=['phase36_email_queue'=>'Email queue','phase25_jobs'=>'ETL jobs','analysis_jobs'=>'Analysis jobs'];foreach($tables as $table=>$label){try{$n=(int)$db->query("SELECT COUNT(*) n FROM `$table`")->fetch_assoc()['n'];$checks[]=['name'=>$label,'status'=>'ok','detail'=>$n.' records'];}catch(Throwable $e){$checks[]=['name'=>$label,'status'=>'warning','detail'=>'Table unavailable; verify migrations'];}}
 return $checks;
}
function p37_job_counts(mysqli $db): array { $out=[];foreach(['analysis_jobs'=>'Analysis','phase25_jobs'=>'ETL automation','phase22_jobs'=>'ETL transfers','phase24_jobs'=>'Warehouse loads'] as $table=>$label){try{$r=$db->query("SELECT COUNT(*) total, SUM(status IN ('queued','running','pending')) active, SUM(status='failed') failed FROM `$table`")->fetch_assoc();$out[]=['name'=>$label,'total'=>(int)$r['total'],'active'=>(int)$r['active'],'failed'=>(int)$r['failed']];}catch(Throwable $e){$out[]=['name'=>$label,'total'=>0,'active'=>0,'failed'=>0,'available'=>false];}}return $out;}
