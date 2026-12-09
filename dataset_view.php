<?php
declare(strict_types=1);
require_once __DIR__.'/app/bootstrap.php';require_once __DIR__.'/app/phase32_enforcement.php';require_once __DIR__.'/app/phase39_tenant_security.php';require_login();
$user=current_user();$uid=(int)$user['id'];$id=filter_input(INPUT_GET,'id',FILTER_VALIDATE_INT);
if(!$id){http_response_code(404);exit('Dataset not found.');}
$stmt=db()->prepare('SELECT * FROM datasets WHERE id=? LIMIT 1');$stmt->bind_param('i',$id);$stmt->execute();$dataset=$stmt->get_result()->fetch_assoc();
if(!$dataset){http_response_code(404);exit('Dataset not found.');}
$isOwner=(int)$dataset['user_id']===$uid;
p39_require_dataset(db(),(int)$id,$uid,'read');
$canExport=p39_dataset_allowed(db(),(int)$id,$uid,'export');
$columnsStmt=db()->prepare('SELECT * FROM dataset_columns WHERE dataset_id=? ORDER BY id');$columnsStmt->bind_param('i',$id);$columnsStmt->execute();$columns=$columnsStmt->get_result()->fetch_all(MYSQLI_ASSOC);
$meta=json_decode((string)$dataset['metadata_json'],true)?:[];$preview=$meta['preview']??[];$sharedSensitiveColumns=[];
if(!$isOwner){$modes=p32_dataset_mask_modes(db(),(int)$id,(int)$dataset['user_id']);$sharedSensitiveColumns=array_fill_keys(array_keys($modes),true);if(is_array($preview)){foreach($preview as &$record)if(is_array($record))$record=p30_mask_csv_row($record,$modes);unset($record);}}
$pageTitle='Dataset profile';require __DIR__.'/app/views/dataset_view.php';
