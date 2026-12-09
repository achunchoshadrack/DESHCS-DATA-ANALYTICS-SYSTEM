<?php
declare(strict_types=1);
require_once __DIR__.'/app/bootstrap.php';
require_login();
$u=current_user(); $db=db(); $notice=null;
$modelId=(int)($_GET['model_id']??$_POST['model_id']??0);
$q=$db->prepare("SELECT id,dataset_id,model_name,algorithm,artifact_path,status FROM machine_learning_models WHERE id=? AND user_id=? AND status='ready' AND artifact_path IS NOT NULL LIMIT 1");
$q->bind_param('ii',$modelId,$u['id']); $q->execute(); $model=$q->get_result()->fetch_assoc();
if(!$model){http_response_code(404);$notice='The selected model was not found or is not available to your account.';}elseif(!empty($model['dataset_id'])&&!p39_dataset_allowed($db,(int)$model['dataset_id'],(int)$u['id'],'predict')){http_response_code(403);$notice='Your organization or dataset no longer authorizes prediction with this model.';$model=null;}
if($_SERVER['REQUEST_METHOD']==='POST' && $model){
    verify_csrf();
    if(empty($_FILES['prediction_file']) || $_FILES['prediction_file']['error']!==UPLOAD_ERR_OK){
        $notice='Choose a valid prediction file.';
    } else {
        $f=$_FILES['prediction_file']; $ext=strtolower(pathinfo($f['name'],PATHINFO_EXTENSION));
        if(!in_array($ext,['csv','tsv','xlsx','xls','json','jsonl','ndjson'],true)) $notice='Supported files: CSV, TSV, Excel and JSON.';
        elseif($f['size']>20*1024*1024) $notice='Maximum prediction file size is 20 MB.';
        else {
            $artifact=realpath(__DIR__.'/'.$model['artifact_path']); $root=realpath(__DIR__.'/storage/models');
            if(!$artifact || !$root || !is_file($artifact) || !str_starts_with($artifact,$root.DIRECTORY_SEPARATOR)) $notice='Saved model artifact is unavailable.';
            else {
                $dir=__DIR__.'/storage/prediction_uploads'; if(!is_dir($dir)) mkdir($dir,0770,true);
                $input=$dir.'/input_'.bin2hex(random_bytes(12)).'.'.$ext; $output=$dir.'/output_'.bin2hex(random_bytes(12)).'.csv';
                if(!move_uploaded_file($f['tmp_name'],$input)) $notice='Could not store uploaded prediction file.';
                else {
                    $py=require __DIR__.'/config/python.php';
                    $args=[(string)$py['executable'],__DIR__.'/python_engine/phase11_automl.py','predict','--file',$input,'--artifact',$artifact,'--output',$output];
                    $pipes=[]; $proc=proc_open($args,[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes,__DIR__);
                    if(is_resource($proc)){
                        fclose($pipes[0]); $stdout=stream_get_contents($pipes[1]); $stderr=stream_get_contents($pipes[2]); fclose($pipes[1]); fclose($pipes[2]);
                        $code=proc_close($proc); $payload=json_decode($stdout,true);
                        if($code===0 && is_array($payload) && !empty($payload['success']) && is_file($output)){
                            $downloadName='DESHCS_predictions_model_'.$modelId.'.csv';
                            header('Content-Type: text/csv; charset=utf-8'); header('Content-Disposition: attachment; filename="'.$downloadName.'"'); header('Content-Length: '.filesize($output));
                            readfile($output); @unlink($input); @unlink($output); exit;
                        }
                        $notice=(string)($payload['error']??(trim($stderr)?:'Prediction failed. Check that the file contains every model feature.'));
                    } else $notice='Could not start Python prediction engine.';
                    @unlink($input); @unlink($output);
                }
            }
        }
    }
}
?><!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Batch Prediction · DESHCS</title><link rel="stylesheet" href="assets/css/app.css"><style>.field{display:grid;gap:8px;margin:16px 0}.field label{color:#a8b5c8}.field input{padding:12px;background:#101a2a;color:#fff;border:1px solid #34445a;border-radius:9px}.notice{padding:12px;border-radius:9px;background:#48232b;color:#ffd3d8;margin:14px 0}.muted{color:#9aa9bd}</style></head><body><div class="app-shell"><aside class="sidebar"><a class="brand" href="dashboard.php"><span class="brand-mark">D</span><span>DESHCS<span class="brand-sub">DATA ANALYTICS</span></span></a><nav><a class="nav-item" href="dashboard.php">▦ Overview</a><a class="nav-item" href="auto_ml.php">✧ AutoML Studio</a><a class="nav-item active" href="model_predict.php">⇧ Batch prediction</a><a class="nav-item" href="ml_studio.php">✦ Machine learning</a><a class="nav-item" href="logout.php">↪ Sign out</a></nav></aside><main class="main-content"><header class="topbar"><div><span class="eyebrow">PHASE 11 · MODEL DEPLOYMENT</span><h2>Batch prediction</h2></div><a class="btn secondary" href="auto_ml.php">AutoML Studio</a></header><section class="panel" style="max-width:760px"><p class="eyebrow">APPLY A SAVED MODEL</p><h1><?=e((string)($model['model_name']??'Model unavailable'))?></h1><?php if($notice):?><div class="notice"><?=e($notice)?></div><?php endif;?><?php if($model):?><p class="muted">Upload a new dataset containing all predictor columns used during training. The system will return a CSV containing predictions and, when supported, confidence scores.</p><form method="post" enctype="multipart/form-data"><input type="hidden" name="_csrf" value="<?=e(csrf_token())?>"><input type="hidden" name="model_id" value="<?=$modelId?>"><div class="field"><label>Prediction dataset</label><input type="file" name="prediction_file" accept=".csv,.tsv,.xlsx,.xls,.json,.jsonl,.ndjson" required></div><button class="btn primary" type="submit">Generate and download predictions →</button></form><p class="muted" style="font-size:12px">Maximum upload: 20 MB. Input file is processed locally and temporary copies are deleted after processing. Do not upload sensitive data unless you are authorized to process it.</p><?php endif;?></section></main></div></body></html>
