<?php
declare(strict_types=1);
require_once __DIR__ . '/app/bootstrap.php';
if (is_authenticated()) { require_once __DIR__.'/app/phase34_security.php'; $uid=(int)current_user()['id']; $hash=p34_session_hash(); $db=db(); $q=$db->prepare('UPDATE phase34_sessions SET revoked_at=NOW() WHERE user_id=? AND session_hash=? AND revoked_at IS NULL'); $q->bind_param('is',$uid,$hash); $q->execute(); p31_audit($db,$uid,'session_signed_out','User signed out and the session was revoked.'); }
$_SESSION = [];
if (ini_get('session.use_cookies')) {
    $p = session_get_cookie_params();
    setcookie(session_name(), '', time()-42000, $p['path'], $p['domain'], $p['secure'], $p['httponly']);
}
session_destroy();
redirect('login.php');
