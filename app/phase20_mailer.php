<?php
declare(strict_types=1);
/** Small SMTP client for report attachments. Supports AUTH LOGIN and STARTTLS/implicit TLS. */
function p20_smtp_send(array $cfg, array $recipients, string $subject, string $body, string $attachment, string $filename, string $mime): void {
    foreach (['smtp_host','smtp_port','from_email'] as $k) if (empty($cfg[$k])) throw new RuntimeException('SMTP configuration is incomplete: '.$k);
    if (!is_file($attachment)) throw new RuntimeException('Report attachment is missing.');
    if (filesize($attachment)>15*1024*1024) throw new RuntimeException('Report attachment exceeds the 15 MB email limit.');
    $host=(string)$cfg['smtp_host']; $port=(int)$cfg['smtp_port']; $enc=(string)($cfg['smtp_encryption']??'tls');
    if (!in_array($enc,['tls','ssl','none'],true)) throw new RuntimeException('SMTP encryption must be tls, ssl or none.');
    if (!filter_var((string)$cfg['from_email'],FILTER_VALIDATE_EMAIL)) throw new RuntimeException('SMTP sender email address is invalid.');
    $target=($enc==='ssl'?'ssl://':'tcp://').$host.':'.$port;
    $errno=0;$errstr='';$fp=stream_socket_client($target,$errno,$errstr,(int)($cfg['timeout_seconds']??20),STREAM_CLIENT_CONNECT);
    if(!$fp)throw new RuntimeException('SMTP connection failed: '.$errstr.' ('.$errno.').');
    stream_set_timeout($fp,(int)($cfg['timeout_seconds']??20));
    try {
        p20_smtp_expect($fp,[220]); p20_smtp_cmd($fp,'EHLO deshcs.local',[250]);
        if($enc==='tls') { p20_smtp_cmd($fp,'STARTTLS',[220]); if(!stream_socket_enable_crypto($fp,true,STREAM_CRYPTO_METHOD_TLS_CLIENT))throw new RuntimeException('SMTP TLS negotiation failed.'); p20_smtp_cmd($fp,'EHLO deshcs.local',[250]); }
        $user=(string)($cfg['smtp_username']??'');$pass=(string)($cfg['smtp_password']??'');
        if($user!==''){p20_smtp_cmd($fp,'AUTH LOGIN',[334]);p20_smtp_cmd($fp,base64_encode($user),[334]);p20_smtp_cmd($fp,base64_encode($pass),[235]);}
        $from=(string)$cfg['from_email'];p20_smtp_cmd($fp,'MAIL FROM:<'.$from.'>',[250]);
        $valid=[];foreach($recipients as $to){$to=trim((string)$to);if(filter_var($to,FILTER_VALIDATE_EMAIL)){$valid[]=$to;p20_smtp_cmd($fp,'RCPT TO:<'.$to.'>',[250,251]);}}
        if(!$valid)throw new RuntimeException('No valid report recipients are configured.');
        p20_smtp_cmd($fp,'DATA',[354]);
        $boundary='=_DESHCS_'.bin2hex(random_bytes(12));$fromName=(string)($cfg['from_name']??'DESHCS Data Analytics');
        $encodedName='=?UTF-8?B?'.base64_encode($fromName).'?=';
        $headers="From: {$encodedName} <{$from}>\r\n".'To: '.implode(', ',$valid)."\r\n".'Subject: =?UTF-8?B?'.base64_encode($subject)."?=\r\n"."MIME-Version: 1.0\r\n"."Content-Type: multipart/mixed; boundary=\"{$boundary}\"\r\n";
        $msg=$headers."\r\n--{$boundary}\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n".chunk_split(base64_encode($body));
        $msg.="\r\n--{$boundary}\r\nContent-Type: {$mime}; name=\"{$filename}\"\r\nContent-Transfer-Encoding: base64\r\nContent-Disposition: attachment; filename=\"{$filename}\"\r\n\r\n".chunk_split(base64_encode((string)file_get_contents($attachment)))."\r\n--{$boundary}--\r\n";
        $msg=preg_replace('/(?m)^\./','..',$msg);fwrite($fp,$msg."\r\n.\r\n");p20_smtp_expect($fp,[250]);p20_smtp_cmd($fp,'QUIT',[221]);
    } finally { fclose($fp); }
}
function p20_smtp_cmd($fp,string $cmd,array $codes): string { fwrite($fp,$cmd."\r\n");return p20_smtp_expect($fp,$codes); }
function p20_smtp_expect($fp,array $codes): string { $out='';do{$line=fgets($fp,8192);if($line===false)throw new RuntimeException('SMTP server closed the connection.');$out.=$line;}while(isset($line[3])&&$line[3]==='-');$code=(int)substr($out,0,3);if(!in_array($code,$codes,true))throw new RuntimeException('SMTP error: '.trim($out));return $out; }
