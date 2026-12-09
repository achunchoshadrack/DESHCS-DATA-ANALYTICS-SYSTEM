<?php
declare(strict_types=1);
require_once __DIR__ . '/app/bootstrap.php'; require_once __DIR__ . '/app/phase32_enforcement.php'; require_once __DIR__ . '/app/phase39_tenant_security.php'; require_once __DIR__ . '/app/analysis_presentation.php'; require_login();
$user=current_user(); $message=null; $result=null; $savedJobId=null; $selectedId=(int)($_POST['dataset_id']??$_GET['dataset_id']??0);$kind=(string)($_POST['analysis_type']??'descriptive');$selectedVariables=[];foreach(['x','y','group'] as $variableKey)$selectedVariables[$variableKey]=(string)($_POST[$variableKey]??'');
$stmt=db()->prepare("SELECT id,user_id,original_filename,storage_path,status FROM datasets WHERE status='ready' ORDER BY created_at DESC"); $stmt->execute(); $allDatasets=$stmt->get_result()->fetch_all(MYSQLI_ASSOC); $datasets=p39_filter_datasets(db(),$allDatasets,(int)$user['id'],'analyze');
$columns=[]; foreach($datasets as $d){if((int)$d['id']===$selectedId){$metaStmt=db()->prepare('SELECT column_name,inferred_type,unique_count FROM dataset_columns WHERE dataset_id=? ORDER BY id');$metaStmt->bind_param('i',$selectedId);$metaStmt->execute();$columns=$metaStmt->get_result()->fetch_all(MYSQLI_ASSOC);}}
if($_SERVER['REQUEST_METHOD']==='POST'){
  verify_csrf(); $allowed=['descriptive','frequency','correlation','ttest','chi_square','regression','anova'];
  $dataset=null; foreach($datasets as $d){if((int)$d['id']===$selectedId){$dataset=$d;break;}}
  if(!$dataset || !in_array($kind,$allowed,true)) $message='Choose a dataset you can read and a valid analysis.';
  elseif(!p39_dataset_allowed(db(),(int)$selectedId,(int)$user['id'],'analyze')) $message='You do not have read permission for this dataset.';
  else {
    $python=require __DIR__.'/config/python.php'; $script=__DIR__.'/python_engine/analyze_dataset.py'; $file=realpath(__DIR__.'/'.$dataset['storage_path']); $storageRoot=realpath(__DIR__.'/uploads/datasets/'.(int)$dataset['user_id']); if(!$file||!$storageRoot||!str_starts_with($file,$storageRoot.DIRECTORY_SEPARATOR))$file=false;
    if(!$file || !is_file($file)) $message='The stored dataset file could not be found.';
    else {
      $args=[(string)$python['executable'],$script,'--file',$file,'--analysis',$kind];
      foreach(['x','y','group'] as $key){$v=trim((string)($_POST[$key]??'')); if($v!==''){$args[]='--'.$key;$args[]=$v;}}
      $pipes=[]; $proc=proc_open($args,[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes,__DIR__);
      if(!is_resource($proc)) $message='Could not start the Python analysis engine.';
      else {fclose($pipes[0]); $stdout=stream_get_contents($pipes[1]);$stderr=stream_get_contents($pipes[2]);fclose($pipes[1]);fclose($pipes[2]);$exit=proc_close($proc);$payload=json_decode($stdout,true);if(!is_array($payload)||empty($payload['success'])){$detail=is_array($payload)?trim((string)($payload['error']??'')):'';if($detail==='')$detail=trim((string)$stderr);if($detail==='')$detail=trim((string)$stdout);$message=$detail!==''?'Analysis engine error: '.substr($detail,0,600):'Analysis engine returned no output. Check the web server Python configuration and logs.';}else{$result=$payload['result'];$result['discussion']=analysis_discussion($kind,$result);try{$db=db();$parameters=json_encode(['x'=>trim((string)($_POST['x']??'')),'y'=>trim((string)($_POST['y']??'')),'group'=>trim((string)($_POST['group']??''))],JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE);$db->begin_transaction();$job=$db->prepare("INSERT INTO analysis_jobs(user_id,dataset_id,analysis_type,status,parameters_json,engine_version,started_at,completed_at) VALUES(?,?,?,'completed',?,'phase3',NOW(),NOW())");$job->bind_param('iiss',$user['id'],$selectedId,$kind,$parameters);$job->execute();$savedJobId=(int)$db->insert_id;$resultJson=json_encode($result,JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE|JSON_PARTIAL_OUTPUT_ON_ERROR);$resultType=(string)($result['title']??$kind);$interpretation=(string)($result['interpretation']??'');$save=$db->prepare('INSERT INTO analysis_results(job_id,result_type,result_json,interpretation) VALUES(?,?,?,?)');$save->bind_param('isss',$savedJobId,$resultType,$resultJson,$interpretation);$save->execute();$db->commit();}catch(Throwable $saveError){if(isset($db)){try{$db->rollback();}catch(Throwable $ignored){}}$savedJobId=null;$message='Analysis completed, but saving the result failed: '.$saveError->getMessage();}}}
    }
  }
}
$pageTitle='Analysis Studio';
?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Analysis Studio · DESHCS</title><link rel="stylesheet" href="assets/css/app.css"><script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script><style>.analysis-grid{display:grid;grid-template-columns:minmax(260px,340px) 1fr;gap:22px}.field{display:grid;gap:7px;margin:14px 0}.field label{color:var(--muted,#9ca3af);font-size:13px}.field select{width:100%;padding:12px;border-radius:9px;background:#111827;color:#e5e7eb;border:1px solid #374151}.result-json{white-space:pre-wrap;overflow:auto;background:#0b1220;padding:18px;border-radius:10px;color:#d1fae5;font-size:13px}.notice{padding:12px;border-radius:9px;background:#3b1d25;color:#fecaca;margin:14px 0}@media(max-width:850px){.analysis-grid{grid-template-columns:1fr}}</style></head><body><div class="app-shell"><aside class="sidebar"><a class="brand" href="dashboard.php"><span class="brand-mark">D</span><span>DESHCS<span class="brand-sub">DATA ANALYTICS</span></span></a><div class="workspace-label">WORKSPACE</div><nav><a class="nav-item" href="dashboard.php">▦ Overview</a><a class="nav-item" href="datasets.php">▤ Datasets</a><a class="nav-item active" href="analysis.php">⌁ Analysis studio</a></nav><div class="sidebar-bottom"><a class="nav-item" href="logout.php">↪ Sign out</a></div></aside><main class="main-content"><header class="topbar"><div><span class="eyebrow">STATISTICAL WORKSPACE</span><h2>Analysis Studio</h2></div><a class="btn secondary" href="analysis_history.php">Saved analyses</a><a class="btn secondary" href="datasets.php">Manage datasets</a></header><section class="page-intro"><div><p class="eyebrow">PHASE 3 · ANALYTICS</p><h1>Turn data into evidence.</h1><p>Run statistical methods on your uploaded datasets and inspect the results.</p></div></section>
<?php if($message): ?><div class="notice"><?=e($message)?></div><?php endif; ?><div class="analysis-grid"><section class="panel"><div class="panel-heading"><div><p class="eyebrow">CONFIGURATION</p><h3>New analysis</h3></div></div><form method="post"><input type="hidden" name="_csrf" value="<?=e(csrf_token())?>"><div class="field"><label>Dataset</label><select name="dataset_id" required onchange="location.href='analysis.php?dataset_id='+this.value"><option value="">Select dataset</option><?php foreach($datasets as $d):?><option value="<?= (int)$d['id']?>" <?=$selectedId===(int)$d['id']?'selected':''?>><?=e($d['original_filename'])?></option><?php endforeach;?></select></div><div class="field"><label>Analysis method</label><select name="analysis_type" id="analysis-method" required><option value="descriptive" <?=$kind==='descriptive'?'selected':''?>>Descriptive statistics</option><option value="frequency" <?=$kind==='frequency'?'selected':''?>>Frequency distribution</option><option value="correlation" <?=$kind==='correlation'?'selected':''?>>Pearson correlation matrix</option><option value="ttest" <?=$kind==='ttest'?'selected':''?>>Welch independent t-test</option><option value="chi_square" <?=$kind==='chi_square'?'selected':''?>>Chi-square independence test</option><option value="regression" <?=$kind==='regression'?'selected':''?>>Simple linear regression</option><option value="anova" <?=$kind==='anova'?'selected':''?>>One-way ANOVA</option></select></div><?php foreach(['x'=>'Variable X','y'=>'Variable Y','group'=>'Grouping variable'] as $key=>$label):?><div class="field" data-variable-field="<?=$key?>" style="display:none"><label id="variable-label-<?=$key?>"><?=e($label)?></label><select name="<?=$key?>" id="variable-<?=$key?>"><option value="">Choose a variable</option><?php foreach($columns as $c):?><option value="<?=e($c['column_name'])?>" data-type="<?=e($c['inferred_type'])?>" data-unique="<?=(int)$c['unique_count']?>" <?=$selectedVariables[$key]===$c['column_name']?'selected':''?>><?=e($c['column_name'])?> (<?=e($c['inferred_type'])?>)</option><?php endforeach;?></select></div><?php endforeach;?><p class="muted">Variable fields and suggested defaults update automatically for the selected analysis. Review or change them before running.</p><button class="btn primary" type="submit">Run analysis →</button></form></section><section class="panel"><div class="panel-heading"><div><p class="eyebrow">OUTPUT</p><h3><?= $result?e($result['title']):'Analysis results'?></h3></div></div><?php if($result):?><h3>Results</h3><p><?=e($result['interpretation']??'Results generated.')?></p><?php if($savedJobId):?><div class="analysis-actions"><strong>Saved analysis #<?=(int)$savedJobId?></strong><a class="btn secondary" href="analysis_result.php?id=<?=(int)$savedJobId?>">Open saved result</a><a class="btn secondary" href="analysis_export.php?id=<?=(int)$savedJobId?>&amp;format=docx">Download Word + chart</a><a class="btn secondary" href="analysis_export.php?id=<?=(int)$savedJobId?>&amp;format=pdf">Download PDF + chart</a><a class="btn secondary" href="analysis_export.php?id=<?=(int)$savedJobId?>&amp;format=xlsx">Download Excel + chart</a><a class="btn secondary" href="analysis_export.php?id=<?=(int)$savedJobId?>&amp;format=csv">Download CSV + chart data</a></div><p class="muted">Downloads include explanations beneath the result tables and a best-fit method recommendation.</p><?php endif;?><div class="analysis-actions"><button class="btn primary" id="generate-analysis-visual" type="button">Generate visualization</button></div><div id="analysis-visual-wrap" class="panel" style="display:none;height:360px"><canvas id="analysis-visual"></canvas></div><?=render_analysis_tables($result)?><h3>Discussion</h3><p><?=e($result['discussion']??analysis_discussion($kind,$result))?></p><details><summary>View technical results</summary><pre class="result-json"><?=e(json_encode($result,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_INVALID_UTF8_SUBSTITUTE))?></pre></details><p class="muted">Statistical results support analysis; they do not establish causation. Review assumptions and study design before drawing conclusions.</p><?php else:?><p class="muted">Choose a ready dataset, select a statistical method and run your analysis. Your results will appear here.</p><ul><li>Descriptive statistics and frequency tables</li><li>Correlation and association tests</li><li>t-tests and one-way ANOVA</li><li>Linear regression</li></ul><?php endif;?></section></div><footer class="footer">© <?=date('Y')?> DESH COMPUTER SOLUTION <span>Statistical analysis · Phase 3</span></footer></main></div><script>
(()=>{
 const method=document.getElementById('analysis-method');
 if(!method)return;
 const specs={
  descriptive:{},
  correlation:{},
  frequency:{x:{label:'Category / variable',type:'any',prefer:['D8_main_challenge']}},
  ttest:{x:{label:'Numeric outcome',type:'numeric',prefer:['D7_satisfaction']},group:{label:'Grouping variable (exactly 2 groups)',type:'binary',prefer:['F1_ai_use']}},
  chi_square:{x:{label:'Category X',type:'category',prefer:['A2_role']},y:{label:'Category Y',type:'category',prefer:['D8_main_challenge']}},
  regression:{x:{label:'Predictor X (numeric)',type:'numeric',prefer:['E2_perceived_usefulness']},y:{label:'Outcome Y (numeric)',type:'numeric',prefer:['E1_continue_intent']}},
  anova:{x:{label:'Numeric outcome',type:'numeric',prefer:['D7_satisfaction']},group:{label:'Grouping variable (2 or more groups)',type:'category',prefer:['A2_role']}}
 };
 const normalizeName=name=>String(name||'').toLowerCase().replace(/[^a-z0-9]/g,'');
 const usable=(option,type)=>{
  if(!option.value)return true;
  const unique=Number(option.dataset.unique||0),numeric=option.dataset.type==='numeric';
  if(type==='any')return true;
  if(type==='numeric')return numeric&&unique>1;
  if(type==='binary')return unique===2;
  if(type==='category')return unique>=2&&unique<=30;
  return true;
 };
 const update=(applySuggestedDefaults=false)=>{
  const config=specs[method.value]||{};
  const assigned=new Set();
  ['x','y','group'].forEach(key=>{
   const field=document.querySelector(`[data-variable-field="${key}"]`),select=document.getElementById(`variable-${key}`),label=document.getElementById(`variable-label-${key}`),spec=config[key];
   field.style.display=spec?'grid':'none';select.required=!!spec;
   if(!spec){select.value='';return;}
   label.textContent=spec.label;
   Array.from(select.options).forEach(option=>{option.hidden=!!option.value&&!usable(option,spec.type);});
   const available=Array.from(select.options).filter(option=>option.value&&!option.hidden);
   let current=available.find(option=>option.value===select.value&&!assigned.has(option.value));
   if(applySuggestedDefaults||!current){
    const preferredNames=(spec.prefer||[]).map(normalizeName);
    const preferred=preferredNames.map(name=>available.find(option=>normalizeName(option.value)===name&&!assigned.has(option.value))).find(Boolean);
    const fallback=available.find(option=>!assigned.has(option.value));
    current=preferred||current||fallback;
    select.value=current?current.value:'';
   }
   if(current)assigned.add(current.value);
  });
 };
 method.addEventListener('change',()=>update(true));update(false);
})();
const analysisResult=<?=json_encode($result??null,JSON_HEX_TAG|JSON_HEX_APOS|JSON_HEX_AMP|JSON_HEX_QUOT)?>;
const visualButton=document.getElementById('generate-analysis-visual'),visualWrap=document.getElementById('analysis-visual-wrap');let resultChart=null;
function analysisChartSpec(r){
 if(!r)return null;
 if(r.table&&typeof r.table==='object'){
  const labels=[],values=[];for(const [name,value] of Object.entries(r.table)){const n=value&&typeof value==='object'?(value.mean??value.count):value;if(Number.isFinite(Number(n))){labels.push(name);values.push(Number(n));}}
  if(labels.length)return{title:r.table&&typeof Object.values(r.table)[0]==='object'?'Variable summaries':'Frequency distribution',labels,values};
 }
 if(r.group_means&&Object.keys(r.group_means).length)return{title:'Outcome means by group',labels:Object.keys(r.group_means),values:Object.values(r.group_means).map(Number)};
 if(r.groups&&Object.keys(r.groups).length){const labels=[],values=[];for(const [name,group] of Object.entries(r.groups)){if(Number.isFinite(Number(group.mean))){labels.push(name);values.push(Number(group.mean));}}if(labels.length)return{title:'Mean by group',labels,values};}
 if(r.contingency_table&&Object.keys(r.contingency_table).length){const groups=Object.entries(r.contingency_table),labels=[...new Set(groups.flatMap(([,values])=>Object.keys(values)))];return{title:'Contingency table',labels,stacked:true,datasets:groups.map(([name,values])=>({label:name,data:labels.map(label=>Number(values[label]||0))}))};}
 if(r.matrix&&Object.keys(r.matrix).length){const first=Object.keys(r.matrix)[0],row=r.matrix[first]||{};const entries=Object.entries(row).filter(([name,value])=>name!==first&&Number.isFinite(Number(value)));if(entries.length)return{title:`Correlation with ${first}`,labels:entries.map(([name])=>name),values:entries.map(([,value])=>Number(value))};}
 if(r.slope!==undefined)return{title:'Regression coefficients',labels:['Intercept','Slope'],values:[Number(r.intercept||0),Number(r.slope||0)]};
 if(r.group_sizes&&r.group_sizes.length)return{title:'Records per ANOVA group',labels:r.group_sizes.map((_,i)=>`Group ${i+1}`),values:r.group_sizes.map(Number)};
 return null;
}
if(visualButton){visualButton.addEventListener('click',()=>{if(visualWrap.style.display==='none'){visualWrap.style.display='block';visualButton.textContent='Hide visualization';if(!resultChart){if(!window.Chart){visualWrap.insertAdjacentHTML('beforeend','<p class="muted">Chart library is unavailable. Connect to the internet and reload.</p>');return;}const spec=analysisChartSpec(analysisResult);if(!spec){visualWrap.insertAdjacentHTML('beforeend','<p class="muted">This result has no chartable values.</p>');return;}const datasets=spec.stacked?spec.datasets:[{label:spec.title,data:spec.values,backgroundColor:'rgba(82,154,240,.7)',borderColor:'#70adff',borderWidth:1}];resultChart=new Chart(document.getElementById('analysis-visual'),{type:spec.stacked?'bar':'bar',data:{labels:spec.labels,datasets},options:{responsive:true,maintainAspectRatio:false,plugins:{title:{display:true,text:spec.title,color:'#e5edf7'},legend:{labels:{color:'#cbd5e1'}}},scales:{x:{stacked:!!spec.stacked,ticks:{color:'#aab8ca'},grid:{color:'#27364a'}},y:{stacked:!!spec.stacked,ticks:{color:'#aab8ca'},grid:{color:'#27364a'}}}}});}}else{visualWrap.style.display='none';visualButton.textContent='Generate visualization';}});}</script></body></html>
