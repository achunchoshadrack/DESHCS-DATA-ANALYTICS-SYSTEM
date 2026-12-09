<?php
declare(strict_types=1);
define('BASE_PATH', dirname(__DIR__));
$config = require BASE_PATH . '/config/app.php';
date_default_timezone_set($config['timezone'] ?? 'Africa/Douala');
if (session_status() !== PHP_SESSION_ACTIVE) {
    session_name('deshcs_analytics_session');
    session_set_cookie_params(['httponly'=>true,'samesite'=>'Lax','secure'=>!empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off']);
    session_start();
}
require_once BASE_PATH . '/app/helpers.php';
require_once BASE_PATH . '/app/database.php';
