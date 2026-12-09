<?php
declare(strict_types=1);
require_once __DIR__.'/app/bootstrap.php';
require_login();
$uid=(int)current_user()['id'];
$root=__DIR__.'/storage/phase17/'.$uid;
if(!is_dir($root)) @mkdir($root,0750,true);
function p17_safe_id(string $id): string { return preg_match('/^[a-f0-9]{24}$/',$id)?$id:''; }
function p17_csv_headers(string $path): array {
    $fh=fopen($path,'rb'); if(!$fh) throw new RuntimeException('Could not open the stored CSV.');
    $headers=fgetcsv($fh); fclose($fh);
    if(!$headers||count($headers)>250) throw new RuntimeException('CSV must contain between 1 and 250 columns.');
    $clean=[]; foreach($headers as $i=>$value){$name=trim((string)$value);$clean[]=$name!==''?$name:'column_'.($i+1);}
    return $clean;
}
function p17_csv_sample(string $path,array $headers,int $limit=500): array {
    $fh=fopen($path,'rb'); if(!$fh) throw new RuntimeException('Could not open the stored CSV.');
    fgetcsv($fh); $rows=[];
    while(count($rows)<$limit&&($line=fgetcsv($fh))!==false){$row=[];foreach($headers as $i=>$h){$v=$line[$i]??null;$v=is_string($v)?trim($v):$v;$row[$h]=$v===''?null:$v;}$rows[]=$row;}
    fclose($fh); return $rows;
}
function p17_aggregate(string $path,string $group,string $metric,string $op,int $limit): array {
    $headers=p17_csv_headers($path);
    if(!in_array($group,$headers,true) && $group!=='__all__') throw new RuntimeException('Invalid grouping column.');
    if($metric!=='__rows__'&&!in_array($metric,$headers,true)) throw new RuntimeException('Invalid metric column.');
    if(!in_array($op,['count','sum','average'],true)) throw new RuntimeException('Invalid aggregation.');
    if($op!=='count'&&$metric==='__rows__') throw new RuntimeException('Choose a numeric metric for sum or average.');
    $fh=fopen($path,'rb'); if(!$fh) throw new RuntimeException('Could not open the stored CSV.'); fgetcsv($fh);
    $buckets=[]; $missing=0; $total=0.0; $metricCount=0; $rowCount=0;
    try { while(($line=fgetcsv($fh))!==false){ if($rowCount>=100000) throw new RuntimeException('Maximum 100,000 data rows per dashboard.'); $rowCount++; $r=[]; foreach($headers as $i=>$h){$v=$line[$i]??null;$v=is_string($v)?trim($v):$v;$r[$h]=$v===''?null:$v;} foreach($r as $v) if($v===null)$missing++;
        $key=$group==='__all__'?'All records':(string)($r[$group]??'(Missing)');
        if(!isset($buckets[$key]))$buckets[$key]=['n'=>0,'sum'=>0.0,'valid'=>0];
        $buckets[$key]['n']++;
        if($metric!=='__rows__' && isset($r[$metric]) && is_numeric($r[$metric])){$x=(float)$r[$metric];$buckets[$key]['sum']+=$x;$buckets[$key]['valid']++;$total+=$x;$metricCount++;}
    }} finally { fclose($fh); }
    $items=[]; foreach($buckets as $k=>$b){$val=match($op){'count'=>(float)$b['n'],'sum'=>$b['sum'],'average'=>$b['valid']?$b['sum']/$b['valid']:0.0};$items[]=['label'=>$k,'value'=>$val,'records'=>$b['n']];}
    usort($items,static fn($a,$b)=>$b['value']<=>$a['value']); $items=array_slice($items,0,max(1,min(30,$limit)));
    return ['headers'=>$headers,'rows'=>$rowCount,'columns'=>count($headers),'missing'=>$missing,'groups'=>count($buckets),'metric_sum'=>$total,'metric_average'=>$metricCount?$total/$metricCount:null,'metric_count'=>$metricCount,'chart'=>$items,'group'=>$group,'metric'=>$metric,'operation'=>$op,'limit'=>$limit,'created_at'=>date(DATE_ATOM)];
}
$error=null;$notice=null;$dash=null;$id='';$newDir=null;
try {
 if($_SERVER['REQUEST_METHOD']==='POST'){
  verify_csrf(); $action=(string)($_POST['action']??'upload');
  if($action==='upload'){
   if(!isset($_FILES['dataset'])||$_FILES['dataset']['error']!==UPLOAD_ERR_OK)throw new RuntimeException('Choose a CSV file to build a dashboard.');
   if($_FILES['dataset']['size']>20*1024*1024)throw new RuntimeException('Maximum upload size is 20 MB.');
   if(strtolower(pathinfo($_FILES['dataset']['name'],PATHINFO_EXTENSION))!=='csv')throw new RuntimeException('Only CSV files are supported.');
   $id=bin2hex(random_bytes(12));$dir=$root.'/'.$id;if(!mkdir($dir,0750,true))throw new RuntimeException('Could not create dashboard workspace.');$newDir=$dir;
   if(!move_uploaded_file($_FILES['dataset']['tmp_name'],$dir.'/source.csv'))throw new RuntimeException('Could not save uploaded CSV.');
   $headers=p17_csv_headers($dir.'/source.csv');$sample=p17_csv_sample($dir.'/source.csv',$headers);if(!$sample)throw new RuntimeException('CSV contains no data rows.');
   $cats=[];$nums=[];foreach($headers as $h){$seen=0;$numeric=0;foreach($sample as $r){if(isset($r[$h])){$seen++;if(is_numeric($r[$h]))$numeric++;}}if($seen&&$numeric/$seen>=0.8)$nums[]=$h;else $cats[]=$h;}
   $meta=['id'=>$id,'title'=>substr(trim((string)($_POST['title']??pathinfo($_FILES['dataset']['name'],PATHINFO_FILENAME))),0,100),'headers'=>$headers,'categories'=>$cats,'numerics'=>$nums,'created_at'=>date(DATE_ATOM)];
   if(file_put_contents($dir.'/meta.json',json_encode($meta,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE),LOCK_EX)===false)throw new RuntimeException('Could not save dashboard metadata.');
   $group=$cats[0]??'__all__';$metric=$nums[0]??'__rows__';$op=$nums?'sum':'count';
   $agg=p17_aggregate($dir.'/source.csv',$group,$metric,$op,12);$dash=$meta+$agg;if(file_put_contents($dir.'/dashboard.json',json_encode($dash,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE),LOCK_EX)===false)throw new RuntimeException('Could not save dashboard data.');$notice='Dashboard created. You can customize its grouping and KPI below.';$newDir=null;
  } elseif($action==='configure'){
   $id=p17_safe_id((string)($_POST['dashboard_id']??''));if(!$id)throw new RuntimeException('Invalid dashboard reference.');$dir=$root.'/'.$id;if(!is_dir($dir)||!is_file($dir.'/source.csv')||!is_file($dir.'/meta.json'))throw new RuntimeException('Dashboard not found.');
   $meta=json_decode((string)file_get_contents($dir.'/meta.json'),true);if(!is_array($meta))throw new RuntimeException('Dashboard metadata is damaged.');
   $agg=p17_aggregate($dir.'/source.csv',(string)($_POST['group']??'__all__'),(string)($_POST['metric']??'__rows__'),(string)($_POST['operation']??'count'),(int)($_POST['limit']??12));$dash=$meta+$agg;file_put_contents($dir.'/dashboard.json',json_encode($dash,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE),LOCK_EX);$notice='Dashboard updated.';
  }
 }
 if(!$dash){$id=p17_safe_id((string)($_GET['id']??$id));if($id&&is_file($root.'/'.$id.'/dashboard.json')){$dash=json_decode((string)file_get_contents($root.'/'.$id.'/dashboard.json'),true);if(!is_array($dash))$dash=null;}}
} catch(Throwable $e){$error=$e->getMessage();if($newDir&&is_dir($newDir)){foreach(['source.csv','meta.json','dashboard.json'] as $file)if(is_file($newDir.'/'.$file))@unlink($newDir.'/'.$file);@rmdir($newDir);}}
?><!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Phase 17 · Executive Dashboards</title><link rel="stylesheet" href="assets/css/app.css"><script src="https://cdn.jsdelivr.net/npm/chart.js"></script><style>
.p17-grid{display:grid;grid-template-columns:minmax(280px,350px) 1fr;gap:18px}.field{display:grid;gap:7px;margin:13px 0}.field input,.field select{width:100%;padding:11px;border-radius:8px;background:#101a2a;color:#fff;border:1px solid #34445a}.muted{color:#9aa9bd}.notice{padding:12px;border-radius:9px;margin:14px 0;background:#173c34}.error{background:#48232b}.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.kpi{padding:16px;background:#101a2a;border:1px solid #293b52;border-radius:10px}.kpi strong{display:block;font-size:25px;margin:8px 0}.chart-wrap{height:330px;position:relative}.chart-panel{margin-top:16px}.actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:15px}.actions a{color:#8ec5ff}.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse}td,th{padding:10px;border-bottom:1px solid #293b52;text-align:left}@media(max-width:950px){.p17-grid{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:480px){.kpis{grid-template-columns:1fr 1fr}.chart-wrap{height:260px}}
</style></head><body><div class="app-shell"><aside class="sidebar"><a class="brand" href="dashboard.php"><span class="brand-mark">D</span><span>DESHCS<span class="brand-sub">DATA ANALYTICS</span></span></a><nav><a class="nav-item" href="dashboard.php">▦ Overview</a><a class="nav-item" href="datasets.php">▤ Datasets</a><a class="nav-item" href="visualizations.php">◫ Visualizations</a><a class="nav-item" href="phase16.php">▧ Executive reports</a><a class="nav-item active" href="phase17.php">▥ Executive dashboards</a><a class="nav-item" href="phase18.php">Advanced BI workspace</a><a class="nav-item" href="logout.php">↪ Sign out</a></nav></aside><main class="main-content"><header class="topbar"><div><span class="eyebrow">PHASE 17 · BUSINESS INTELLIGENCE</span><h2>Executive dashboard studio</h2></div><a class="btn secondary" href="dashboard.php">Dashboard</a></header><section class="page-intro"><div><p class="eyebrow">MEASURE · COMPARE · DECIDE</p><h1>Build an interactive dashboard from your data.</h1><p>Upload a CSV, choose a grouping dimension and KPI, and generate an interactive chart with executive metrics.</p></div></section>
<?php if($error):?><div class="notice error"><?=e($error)?></div><?php endif;?><?php if($notice):?><div class="notice"><?=e($notice)?></div><?php endif;?>
<div class="p17-grid"><section class="panel"><h3>1. Create a dashboard</h3><form method="post" enctype="multipart/form-data"><input type="hidden" name="_csrf" value="<?=e(csrf_token())?>"><input type="hidden" name="action" value="upload"><div class="field"><label>Dashboard title</label><input name="title" maxlength="100" placeholder="e.g. Monthly sales performance"></div><div class="field"><label>Dataset CSV (max 20 MB)</label><input type="file" name="dataset" accept=".csv,text/csv" required></div><button class="btn primary" type="submit">Upload and build →</button></form><p class="muted">Your source file is stored in a private per-user folder. Maximum 100,000 rows and 250 columns.</p>
<?php if($dash):?><hr><h3>2. Customize dashboard</h3><form method="post"><input type="hidden" name="_csrf" value="<?=e(csrf_token())?>"><input type="hidden" name="action" value="configure"><input type="hidden" name="dashboard_id" value="<?=e((string)$dash['id'])?>"><div class="field"><label>Group / category</label><select name="group"><option value="__all__">All records (single KPI)</option><?php foreach($dash['headers'] as $h):?><option value="<?=e((string)$h)?>" <?=$dash['group']===$h?'selected':''?>><?=e((string)$h)?></option><?php endforeach;?></select></div><div class="field"><label>Measure</label><select name="metric"><option value="__rows__" <?=$dash['metric']==='__rows__'?'selected':''?>>Record count</option><?php foreach($dash['numerics'] as $h):?><option value="<?=e((string)$h)?>" <?=$dash['metric']===$h?'selected':''?>><?=e((string)$h)?></option><?php endforeach;?></select></div><div class="field"><label>Aggregation</label><select name="operation"><option value="count" <?=$dash['operation']==='count'?'selected':''?>>Count records</option><option value="sum" <?=$dash['operation']==='sum'?'selected':''?>>Sum numeric measure</option><option value="average" <?=$dash['operation']==='average'?'selected':''?>>Average numeric measure</option></select></div><div class="field"><label>Top categories (1–30)</label><input type="number" name="limit" min="1" max="30" value="<?=e((string)$dash['limit'])?>"></div><button class="btn primary" type="submit">Update dashboard</button></form><?php endif;?></section>
<section><article class="panel"><p class="eyebrow">EXECUTIVE VIEW</p><h3><?= $dash?e((string)$dash['title']):'Your dashboard will appear here' ?></h3><?php if($dash):?><div class="kpis"><div class="kpi"><small class="muted">Records</small><strong><?=number_format((int)$dash['rows'])?></strong></div><div class="kpi"><small class="muted">Variables</small><strong><?=number_format((int)$dash['columns'])?></strong></div><div class="kpi"><small class="muted">Missing cells</small><strong><?=number_format((int)$dash['missing'])?></strong></div><div class="kpi"><small class="muted">Distinct groups</small><strong><?=number_format((int)$dash['groups'])?></strong></div></div><div class="chart-panel"><div class="chart-wrap"><canvas id="p17Chart"></canvas></div></div><div class="table-wrap"><table><thead><tr><th>Category</th><th>Measure</th><th>Records</th></tr></thead><tbody><?php foreach($dash['chart'] as $item):?><tr><td><?=e((string)$item['label'])?></td><td><?=number_format((float)$item['value'],2)?></td><td><?=number_format((int)$item['records'])?></td></tr><?php endforeach;?></tbody></table></div><div class="actions"><a href="phase17.php?id=<?=e((string)$dash['id'])?>">Open this dashboard</a><a href="phase16.php">Generate a professional report →</a></div><p class="muted">Created <?=e((string)$dash['created_at'])?>. Charts show the top selected groups; KPI values summarize the uploaded dataset.</p><?php else:?><p class="muted">Upload a CSV dataset to see record counts, missing-value indicators, category breakdowns and an interactive visualization.</p><?php endif;?></article></section></div><footer class="footer">© <?=date('Y')?> DESH COMPUTER SOLUTION <span>DESHCS-DATA-ANALYTICS-SYSTEM · Phase 17</span></footer></main></div>
<?php if($dash):?><script>const p17Data=<?=json_encode($dash['chart'],JSON_HEX_TAG|JSON_HEX_APOS|JSON_HEX_AMP|JSON_HEX_QUOT)?>;const ctx=document.getElementById('p17Chart');new Chart(ctx,{type:'bar',data:{labels:p17Data.map(x=>x.label),datasets:[{label:<?=json_encode(ucfirst((string)$dash['operation']).' · '.(string)$dash['metric'],JSON_HEX_TAG|JSON_HEX_APOS|JSON_HEX_AMP|JSON_HEX_QUOT)?>,data:p17Data.map(x=>x.value),borderWidth:1,borderRadius:6}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{labels:{color:'#cbd5e1'}}},scales:{x:{ticks:{color:'#aab7c8'},grid:{color:'rgba(148,163,184,.10)'}},y:{beginAtZero:true,ticks:{color:'#aab7c8'},grid:{color:'rgba(148,163,184,.10)'}}}}});</script><?php endif;?></body></html>
