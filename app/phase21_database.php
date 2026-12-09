<?php
declare(strict_types=1);
/** Phase 21: encrypted database credentials and read-only database access. */
function p21_vault_key(): string {
    $hex = (string)(getenv('DESHCS_DB_VAULT_KEY') ?: '');
    if (!preg_match('/^[a-f0-9]{64}$/i', $hex)) throw new RuntimeException('Database credential vault is not configured. Set DESHCS_DB_VAULT_KEY to a random 64-character hexadecimal key in the PHP environment.');
    return hex2bin($hex);
}
function p21_encrypt(string $plain): string {
    $key=p21_vault_key(); $iv=random_bytes(12); $tag='';
    $cipher=openssl_encrypt($plain,'aes-256-gcm',$key,OPENSSL_RAW_DATA,$iv,$tag,'DESHCS-PHASE21',16);
    if($cipher===false) throw new RuntimeException('Could not encrypt database credentials.');
    return base64_encode($iv.$tag.$cipher);
}
function p21_decrypt(string $packed): string {
    $raw=base64_decode($packed,true); if($raw===false||strlen($raw)<29) throw new RuntimeException('Stored credential record is invalid.');
    $plain=openssl_decrypt(substr($raw,28),'aes-256-gcm',p21_vault_key(),OPENSSL_RAW_DATA,substr($raw,0,12),substr($raw,12,16),'DESHCS-PHASE21');
    if($plain===false) throw new RuntimeException('Could not decrypt stored credentials. Check the vault key.'); return $plain;
}
function p21_validate_host(string $host): string {
    $host=strtolower(rtrim(trim($host),'.'));
    if($host===''||strlen($host)>253||preg_match('/[\x00-\x20\/\\;]/',$host)) throw new RuntimeException('Enter a valid database hostname or IP address.');
    $allowed=array_filter(array_map('trim',explode(',',(string)(getenv('DESHCS_DB_ALLOWED_HOSTS')?:''))));
    $isIp=filter_var($host,FILTER_VALIDATE_IP)!==false;
    $isDns=(bool)preg_match('/^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))*$/D',$host);
    if(!$isIp&&!$isDns) throw new RuntimeException('Enter a valid database hostname or IP address.');
    $local=$host==='localhost'||$host==='::1'||str_starts_with($host,'127.');
    if(!$local&&!in_array($host,array_map(static fn($value)=>strtolower(rtrim($value,'.')),$allowed),true)) throw new RuntimeException('This database host is not allowed. Add it to DESHCS_DB_ALLOWED_HOSTS to enable remote connections.');
    return $host;
}
function p21_pdo(array $row, ?string $password=null): PDO {
    $engine=(string)$row['engine']; $host=p21_validate_host((string)$row['host']); $port=(int)$row['port']; $database=(string)$row['database_name'];
    if(!in_array($engine,['mysql','pgsql','sqlsrv'],true)) throw new RuntimeException('Unsupported database engine.');
    if($port<1||$port>65535||!preg_match('/^[A-Za-z0-9_.-]{1,128}$/D',$database)) throw new RuntimeException('Database name or port is invalid.');
    $dsn=match($engine){'mysql'=>"mysql:host={$host};port={$port};dbname={$database};charset=utf8mb4",'pgsql'=>"pgsql:host={$host};port={$port};dbname={$database}",'sqlsrv'=>"sqlsrv:Server={$host},{$port};Database={$database};TrustServerCertificate=0"};
    $pwd=$password??p21_decrypt((string)$row['password_cipher']);
    return new PDO($dsn,(string)$row['username'],$pwd,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC,PDO::ATTR_TIMEOUT=>8,PDO::ATTR_EMULATE_PREPARES=>false]);
}
function p21_safe_select(string $sql): string {
    $sql=trim($sql); if($sql===''||strlen($sql)>50000) throw new RuntimeException('Enter a SQL query (maximum 50,000 characters).');
    if(str_contains($sql,';')||preg_match('/(--|#|\/\*)/',$sql)) throw new RuntimeException('Only one SELECT statement is allowed. SQL comments and statement separators are disabled.');
    if(!preg_match('/^(SELECT|WITH)\b/i',$sql)) throw new RuntimeException('Only SELECT or WITH queries are permitted.');
    if(preg_match('/\b(INSERT|UPDATE|DELETE|REPLACE|DROP|ALTER|CREATE|TRUNCATE|GRANT|REVOKE|EXEC(?:UTE)?|CALL|MERGE|LOAD|OUTFILE|DUMPFILE|INTO\s+OUTFILE|INTO\s+DUMPFILE)\b/i',$sql)) throw new RuntimeException('The query contains a prohibited write or administrative operation.');
    return $sql;
}
function p21_schema(PDO $pdo,string $engine): array {
    if($engine==='mysql') $sql='SELECT TABLE_NAME AS table_name, TABLE_TYPE AS table_type FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME';
    elseif($engine==='pgsql') $sql="SELECT table_name, table_type FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog','information_schema') ORDER BY table_name";
    else $sql="SELECT TABLE_NAME AS table_name, TABLE_TYPE AS table_type FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE IN ('BASE TABLE','VIEW') ORDER BY TABLE_NAME";
    return $pdo->query($sql)->fetchAll();
}
