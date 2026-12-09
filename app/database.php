<?php
declare(strict_types=1);
function db(): mysqli {
    static $connection = null;
    if ($connection instanceof mysqli) return $connection;
    $cfg = require BASE_PATH . '/config/database.php';
    mysqli_report(MYSQLI_REPORT_ERROR | MYSQLI_REPORT_STRICT);
    $connection = new mysqli($cfg['host'], $cfg['username'], $cfg['password'], $cfg['database'], $cfg['port']);
    $connection->set_charset('utf8mb4');
    return $connection;
}
