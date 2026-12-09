<?php
declare(strict_types=1);
require_once __DIR__ . '/app/bootstrap.php';
require_login();
require_once __DIR__ . '/app/phase36_notifications.php';
$user = current_user();
$notificationUnread = p36_unread_count(db(), (int)$user['id']);
$stats = ['datasets'=>0,'analyses'=>0,'reports'=>0,'projects'=>0];
foreach (['datasets'=>'datasets','analyses'=>'analysis_jobs','reports'=>'reports','projects'=>'projects'] as $key=>$table) {
    $stmt = db()->prepare("SELECT COUNT(*) AS total FROM `$table` WHERE user_id = ?");
    $stmt->bind_param('i', $user['id']); $stmt->execute();
    $stats[$key] = (int)$stmt->get_result()->fetch_assoc()['total'];
}
$pageTitle = 'Overview';
require __DIR__ . '/app/views/dashboard.php';
