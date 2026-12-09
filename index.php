<?php
declare(strict_types=1);
require_once __DIR__ . '/app/bootstrap.php';
if (is_authenticated()) {
    redirect('dashboard.php');
}
redirect('login.php');
