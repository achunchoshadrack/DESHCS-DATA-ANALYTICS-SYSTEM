<?php
declare(strict_types=1);
require_once __DIR__ . '/app/bootstrap.php';
require_once __DIR__ . '/app/phase34_security.php';
require_once __DIR__ . '/app/phase35_security.php';
require_once __DIR__ . '/app/phase36_notifications.php';
if (is_authenticated()) redirect('dashboard.php');
$error = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    verify_csrf(); $db=db();
    if(isset($_SESSION['p31_mfa_pending'])){
        $uid=(int)$_SESSION['p31_mfa_pending'];$code=(string)($_POST['totp_code']??'');$mfa=p31_mfa_record($db,$uid);$fingerprint=(string)($_SESSION['p31_mfa_fingerprint']??'');$throttle=$fingerprint!==''?p31_login_state($db,$fingerprint):['locked'=>true,'until'=>'unknown'];
        if(!$throttle['locked']&&$mfa&&$mfa['enabled_at']&&!p36_protection_status($db,$uid)&&(p31_verify_totp(p31_decrypt_secret($mfa['encrypted_secret']),$code)||p34_consume_recovery_code($db,$uid,$code))){
            $s=$db->prepare('SELECT id,name,email,role FROM users WHERE id=? AND status="active"');$s->bind_param('i',$uid);$s->execute();$user=$s->get_result()->fetch_assoc();unset($_SESSION['p31_mfa_pending'],$_SESSION['p31_mfa_fingerprint']);p31_login_success($db,$fingerprint);
            if($user){session_regenerate_id(true);$_SESSION['user']=['id'=>(int)$user['id'],'name'=>$user['name'],'email'=>$user['email'],'role'=>$user['role']];p35_observe_login_success($db,(int)$uid);p34_register_session($db,(int)$uid);$db->query('UPDATE users SET last_login=NOW() WHERE id='.(int)$uid);p31_audit($db,$uid,'mfa_login_success','TOTP challenge completed.');redirect('dashboard.php');}
        }
        if($fingerprint!=='')p31_login_failure($db,$fingerprint);p31_audit($db,$uid,'mfa_login_failed','Invalid, expired or throttled TOTP challenge.');$protection=p36_protection_status($db,$uid);$error=$throttle['locked']?'Too many authenticator attempts. Try again after '.$throttle['until'].'.':($protection?'Sign-in is temporarily paused for account security. Try again after '.$protection['expires_at'].'.':'The authenticator code is invalid. Try again.');
    } else {
        $email=trim((string)($_POST['email']??''));$password=(string)($_POST['password']??'');$ip=(string)($_SERVER['REMOTE_ADDR']??'unknown');
        try{$fingerprint=p31_fingerprint($email,$ip);$state=p31_login_state($db,$fingerprint);
            if($state['locked']){$error='Too many unsuccessful attempts. Try again after '.$state['until'].'.';}
            else{$stmt=$db->prepare('SELECT id,name,email,password_hash,role FROM users WHERE email=? AND status="active" LIMIT 1');$stmt->bind_param('s',$email);$stmt->execute();$user=$stmt->get_result()->fetch_assoc();
                if($user&&password_verify($password,$user['password_hash'])){ $protection=p36_protection_status($db,(int)$user['id']); if($protection){$error='Sign-in is temporarily paused for account security. Try again after '.$protection['expires_at'].'.';} else {p31_login_success($db,$fingerprint);$mfa=p31_mfa_record($db,(int)$user['id']);if($mfa&&$mfa['enabled_at']){session_regenerate_id(true);$_SESSION['p31_mfa_pending']=(int)$user['id'];$_SESSION['p31_mfa_fingerprint']=$fingerprint;}else{session_regenerate_id(true);$_SESSION['user']=['id'=>(int)$user['id'],'name'=>$user['name'],'email'=>$user['email'],'role'=>$user['role']];p35_observe_login_success($db,(int)$user['id']);p34_register_session($db,(int)$user['id']);$db->query('UPDATE users SET last_login=NOW() WHERE id='.(int)$user['id']);redirect('dashboard.php');}}}
                else{p31_login_failure($db,$fingerprint);p30_event($db,null,'password_login_failed','warning','authentication',null,'A password sign-in attempt failed or used an inactive account.');p35_observe_login_failure($db,isset($user['id'])?(int)$user['id']:null);$error='Invalid email or password.';}
            }
        }catch(Throwable $e){$error=$e->getMessage();}
    }
}
$pageTitle='Sign in';
require __DIR__ . '/app/views/auth_login.php';
