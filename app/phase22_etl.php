<?php
declare(strict_types=1);
require_once __DIR__.'/phase21_database.php';
require_once __DIR__.'/phase40_tenant_jobs.php';
function p22_ident(string $name): string {
    if (!preg_match('/^[A-Za-z_][A-Za-z0-9_]{0,126}$/',$name)) throw new RuntimeException('Table and column names must use letters, numbers and underscores, and cannot start with a number.');
    return $name;
}
function p22_quote(string $name,string $engine): string { $name=p22_ident($name); return $engine==='mysql'?'`'.$name.'`':'"'.$name.'"'; }
function p22_transform(mixed $value,string $operation): mixed {
    if ($value===null) return null;
    return match($operation){'trim'=>is_string($value)?trim($value):$value,'lower'=>is_string($value)?strtolower($value):$value,'upper'=>is_string($value)?strtoupper($value):$value,'null_if_empty'=>($value==='')?null:$value,default=>$value};
}
function p22_run_pipeline(mysqli $db,int $jobId): array {
    $q=$db->prepare('SELECT j.id job_id,j.user_id,p.* FROM phase22_jobs j JOIN phase22_pipelines p ON p.id=j.pipeline_id WHERE j.id=? AND j.status="running"');
    $q->bind_param('i',$jobId);$q->execute();$p=$q->get_result()->fetch_assoc();if(!$p)throw new RuntimeException('Queued ETL job was not found.');p40_assert_resource($db,'etl_pipeline',(int)$p['pipeline_id'],(int)$p['user_id'],'run');
    $get=$db->prepare('SELECT * FROM phase21_connections WHERE id=? AND user_id=?');
    $sid=(int)$p['source_connection_id'];$did=(int)$p['destination_connection_id'];$uid=(int)$p['user_id'];
    $get->bind_param('ii',$sid,$uid);$get->execute();$src=$get->get_result()->fetch_assoc();
    $get->bind_param('ii',$did,$uid);$get->execute();$dst=$get->get_result()->fetch_assoc();if(!$src||!$dst)throw new RuntimeException('Source or destination connection is unavailable.');
    if($sid===$did)throw new RuntimeException('Source and destination must be different connections.');
    $sql=p21_safe_select((string)$p['source_query']);$table=p22_ident((string)$p['destination_table']);$mapping=[];
    if(!empty($p['field_mapping'])){$decoded=json_decode((string)$p['field_mapping'],true,512,JSON_THROW_ON_ERROR);if(!is_array($decoded)||array_is_list($decoded))throw new RuntimeException('Field mapping must be a JSON object.');$mapping=$decoded;}
    $srcPdo=p21_pdo($src);$dstPdo=p21_pdo($dst);$read=0;$written=0;$batch=max(1,min(2000,(int)$p['batch_size']));
    if($src['engine']==='mysql'||$src['engine']==='pgsql'){$srcPdo->beginTransaction();$srcPdo->exec('SET TRANSACTION READ ONLY');}
    $stmt=$srcPdo->query($sql);$first=$stmt->fetch(PDO::FETCH_ASSOC);
    if($first===false){if($srcPdo->inTransaction())$srcPdo->rollBack();return ['read'=>0,'written'=>0];}
    $sourceCols=array_keys($first);$destCols=[];$ops=[];
    foreach($sourceCols as $col){$rule=$mapping[$col]??null;if(is_array($rule)){$target=(string)($rule['name']??$col);$op=(string)($rule['transform']??'none');}elseif(is_string($rule)){$target=$rule;$op='none';}elseif($rule===null){$target=$col;$op='none';}else{throw new RuntimeException('Invalid field mapping for '.$col);} $destCols[]=p22_ident($target);if(!in_array($op,['none','trim','lower','upper','null_if_empty'],true))throw new RuntimeException('Unsupported transform for '.$col);$ops[]=$op;}
    if(count(array_unique($destCols))!==count($destCols))throw new RuntimeException('Field mapping produces duplicate destination column names.');
    $quotedTable=p22_quote($table,(string)$dst['engine']);$colSql=implode(',',array_map(fn($c)=>p22_quote($c,(string)$dst['engine']),$destCols));
    $dstPdo->beginTransaction();
    try{
      $defs=implode(',',array_map(fn($c)=>p22_quote($c,(string)$dst['engine']).' '.($dst['engine']==='sqlsrv'?'NVARCHAR(MAX)':($dst['engine']==='pgsql'?'TEXT':'LONGTEXT')),$destCols));
      $create=$dst['engine']==='sqlsrv'?'IF OBJECT_ID(N\''.str_replace("'","''",$table).'\',N\'U\') IS NULL CREATE TABLE '.$quotedTable.' ('.$defs.')':($dst['engine']==='pgsql'?'CREATE TABLE IF NOT EXISTS '.$quotedTable.' ('.$defs.')':'CREATE TABLE IF NOT EXISTS '.$quotedTable.' ('.$defs.')');
      $dstPdo->exec($create);$marks=implode(',',array_fill(0,count($destCols),'?'));$insert=$dstPdo->prepare('INSERT INTO '.$quotedTable.' ('.$colSql.') VALUES ('.$marks.')');
      $rows=[$first];while(count($rows)<$batch&&($r=$stmt->fetch(PDO::FETCH_ASSOC))!==false)$rows[]=$r;
      do {foreach($rows as $r){$values=[];foreach($sourceCols as $i=>$c)$values[]=p22_transform($r[$c]??null,$ops[$i]);$insert->execute($values);$read++;$written++;}
        $rows=[];while(count($rows)<$batch&&($r=$stmt->fetch(PDO::FETCH_ASSOC))!==false)$rows[]=$r;
      }while($rows);
      $dstPdo->commit();if($srcPdo->inTransaction())$srcPdo->rollBack();return ['read'=>$read,'written'=>$written];
    }catch(Throwable $e){if($dstPdo->inTransaction())$dstPdo->rollBack();if($srcPdo->inTransaction())$srcPdo->rollBack();throw $e;}
}
