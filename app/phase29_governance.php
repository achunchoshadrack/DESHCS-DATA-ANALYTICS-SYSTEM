<?php
declare(strict_types=1);
require_once __DIR__.'/phase27_governance.php';

function p29_suggest_sensitivity(string $column): ?array {
    $n=strtolower($column);
    $rules=[
      'credential'=>['password','passwd','secret','api_key','access_token','refresh_token','private_key'],
      'financial'=>['bank','account_number','card_number','credit_card','iban','swift','salary','payroll','tax_id','amount_due'],
      'health'=>['diagnosis','patient','medical','prescription','blood_type','health_record'],
      'personal'=>['email','phone','mobile','first_name','last_name','full_name','address','date_of_birth','birth_date','national_id','passport'],
    ];
    foreach($rules as $type=>$tokens){foreach($tokens as $token){if(preg_match('/(^|_)'.preg_quote($token,'/').'($|_)/',$n)||str_contains($n,$token))return ['type'=>$type,'reason'=>'Column name matches a common '.$type.' data identifier.'];}}
    return null;
}
function p29_scan_columns(mysqli $db,int $uid):int {
    $q=$db->prepare('SELECT id,column_name FROM phase27_columns WHERE user_id=?');$q->bind_param('i',$uid);$q->execute();$rows=$q->get_result()->fetch_all(MYSQLI_ASSOC);$count=0;
    foreach($rows as $r){$suggest=p29_suggest_sensitivity((string)$r['column_name']);if(!$suggest)continue;$type=$suggest['type'];$reason=$suggest['reason'];$ins=$db->prepare("INSERT IGNORE INTO phase29_findings(user_id,column_id,suggested_sensitivity,reason) VALUES(?,?,?,?)");$id=(int)$r['id'];$ins->bind_param('iiss',$uid,$id,$type,$reason);$ins->execute();$count+=$ins->affected_rows;}
    p27_audit($db,$uid,'sensitive_metadata_scan','catalogue',null,'Created '.$count.' new classification suggestions.');return $count;
}
function p29_review_finding(mysqli $db,int $uid,int $findingId,string $decision):void {
    if(!in_array($decision,['confirm','dismiss'],true))throw new RuntimeException('Invalid finding decision.');
    $q=$db->prepare('SELECT f.id,f.column_id,f.suggested_sensitivity,c.asset_id FROM phase29_findings f JOIN phase27_columns c ON c.id=f.column_id WHERE f.id=? AND f.user_id=? AND f.status="pending"');$q->bind_param('ii',$findingId,$uid);$q->execute();$f=$q->get_result()->fetch_assoc();if(!$f)throw new RuntimeException('Pending finding not found.');
    if($decision==='confirm'){$q=$db->prepare('UPDATE phase27_columns SET sensitivity=? WHERE id=? AND user_id=?');$q->bind_param('sii',$f['suggested_sensitivity'],$f['column_id'],$uid);$q->execute();$status='confirmed';}else{$status='dismissed';}
    $q=$db->prepare('UPDATE phase29_findings SET status=?,reviewed_at=NOW() WHERE id=? AND user_id=?');$q->bind_param('sii',$status,$findingId,$uid);$q->execute();p27_audit($db,$uid,'classification_'.$status,'column',(int)$f['column_id'],'Sensitive data suggestion '.$status.'.');
}
function p29_create_policy(mysqli $db,int $uid,array $v):void {
    $name=trim((string)($v['policy_name']??''));$type=(string)($v['policy_type']??'');$desc=trim((string)($v['description']??''));$rule=trim((string)($v['policy_rule']??''));
    if($name===''||strlen($name)>160||$desc===''||!in_array($type,['classification','masking','retention','access','sharing'],true))throw new RuntimeException('Enter a policy name, valid type and description.');
    $q=$db->prepare('INSERT INTO phase29_policies(user_id,policy_name,policy_type,description,policy_rule) VALUES(?,?,?,?,?)');$q->bind_param('issss',$uid,$name,$type,$desc,$rule);$q->execute();p27_audit($db,$uid,'governance_policy_created','policy',(int)$db->insert_id,$name);
}
function p29_request_access(mysqli $db,int $requester,int $assetId,array $v):void {
    $purpose=trim((string)($v['purpose']??''));$level=(string)($v['requested_access']??'read');if($purpose===''||strlen($purpose)>500||!in_array($level,['read','export','edit','administer'],true))throw new RuntimeException('Provide a purpose and valid access level.');
    $q=$db->prepare('SELECT user_id FROM phase27_assets WHERE id=?');$q->bind_param('i',$assetId);$q->execute();$a=$q->get_result()->fetch_assoc();if(!$a)throw new RuntimeException('Asset not found.');$owner=(int)$a['user_id'];if($owner===$requester)throw new RuntimeException('You already own this asset.');
    $q=$db->prepare("INSERT INTO phase29_access_requests(asset_id,asset_owner_id,requester_id,purpose,requested_access) VALUES(?,?,?,?,?)");$q->bind_param('iiiss',$assetId,$owner,$requester,$purpose,$level);$q->execute();p27_audit($db,$requester,'asset_access_requested','asset',$assetId,'Requested '.$level.' access.');
}
function p29_review_access(mysqli $db,int $reviewer,int $requestId,string $decision,string $note=''):void {
    if(!in_array($decision,['approved','denied','revoked'],true))throw new RuntimeException('Invalid access decision.');
    $q=$db->prepare('SELECT id,asset_owner_id,requester_id,status FROM phase29_access_requests WHERE id=?');$q->bind_param('i',$requestId);$q->execute();$r=$q->get_result()->fetch_assoc();if(!$r)throw new RuntimeException('Access request not found.');
    $role=(string)(current_user()['role']??'');if((int)$r['asset_owner_id']!==$reviewer&&$role!=='admin'&&$role!=='super_admin')throw new RuntimeException('Only the asset owner or an administrator can review this request.');
    if($decision==='revoked'&&$r['status']!=='approved')throw new RuntimeException('Only approved requests can be revoked.');if($decision!=='revoked'&&$r['status']!=='pending')throw new RuntimeException('This request has already been reviewed.');
    $note=substr(trim($note),0,500);$q=$db->prepare('UPDATE phase29_access_requests SET status=?,reviewer_id=?,review_note=?,reviewed_at=NOW() WHERE id=?');$q->bind_param('sisi',$decision,$reviewer,$note,$requestId);$q->execute();p27_audit($db,$reviewer,'access_request_'.$decision,'access_request',$requestId,$note);
}
function p29_mask_value(string $value,string $mode='partial'):string {
    if($value==='')return '';
    if($mode==='redact')return '[REDACTED]';
    if($mode==='email'&&filter_var($value,FILTER_VALIDATE_EMAIL)){$parts=explode('@',$value,2);return substr($parts[0],0,1).str_repeat('*',max(2,strlen($parts[0])-1)).'@'.$parts[1];}
    $len=function_exists('mb_strlen')?mb_strlen($value):strlen($value);if($len<=2)return str_repeat('*',$len);$keep=max(1,(int)floor($len*0.2));$prefix=function_exists('mb_substr')?mb_substr($value,0,$keep):substr($value,0,$keep);return $prefix.str_repeat('*',$len-$keep);
}
