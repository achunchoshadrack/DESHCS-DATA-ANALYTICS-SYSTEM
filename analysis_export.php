<?php
declare(strict_types=1);
require_once __DIR__ . '/app/bootstrap.php';
require_once __DIR__ . '/app/phase39_tenant_security.php';
require_login();

$uid = (int)current_user()['id'];
$id = (int)($_GET['id'] ?? 0);
$format = strtolower((string)($_GET['format'] ?? ''));
$types = [
    'docx' => 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'pdf' => 'application/pdf',
    'xlsx' => 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'csv' => 'text/csv; charset=utf-8',
];
if ($id < 1 || !isset($types[$format])) { http_response_code(400); exit('Invalid analysis export request.'); }

$db = db();
$stmt = $db->prepare('SELECT j.id,j.user_id,j.dataset_id,j.analysis_type,j.created_at,d.original_filename,r.result_json FROM analysis_jobs j JOIN analysis_results r ON r.job_id=j.id LEFT JOIN datasets d ON d.id=j.dataset_id WHERE j.id=? ORDER BY r.id DESC LIMIT 1');
$stmt->bind_param('i', $id);
$stmt->execute();
$row = $stmt->get_result()->fetch_assoc();
if (!$row) { http_response_code(404); exit('Analysis result not found or access denied.'); }
if (!empty($row['dataset_id'])) {
    if (!p39_dataset_allowed($db, (int)$row['dataset_id'], $uid, 'analyze')) {
        http_response_code(403); exit('You do not have permission to export this analysis.');
    }
} elseif ((int)$row['user_id'] !== $uid) {
    http_response_code(403); exit('You do not have permission to export this analysis.');
}

$result = json_decode((string)$row['result_json'], true);
if (!is_array($result)) { http_response_code(500); exit('Saved analysis data is invalid.'); }
$payload = [
    'title' => (string)($result['title'] ?? $row['analysis_type']),
    'analysis_type' => (string)$row['analysis_type'],
    'dataset_name' => (string)($row['original_filename'] ?? 'Dataset unavailable'),
    'created_at' => (string)$row['created_at'],
    'result' => $result,
];

$directory = __DIR__ . '/storage/analysis_exports/' . $uid;
if (!is_dir($directory) && !mkdir($directory, 0700, true) && !is_dir($directory)) {
    http_response_code(500); exit('Could not prepare the protected export directory.');
}
$output = tempnam($directory, 'analysis_');
if ($output === false) { http_response_code(500); exit('Could not prepare the analysis export.'); }
$python = require __DIR__ . '/config/python.php';
$command = [(string)$python['executable'], __DIR__ . '/python_engine/analysis_export.py', '--format', $format, '--output', $output];
$pipes = [];
$process = proc_open($command, [0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']], $pipes, __DIR__);
if (!is_resource($process)) { @unlink($output); http_response_code(500); exit('Could not start the document exporter.'); }
fwrite($pipes[0], json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE));
fclose($pipes[0]);
$stdout = stream_get_contents($pipes[1]);
$stderr = stream_get_contents($pipes[2]);
fclose($pipes[1]); fclose($pipes[2]);
$exitCode = proc_close($process);
if ($exitCode !== 0 || !is_file($output) || filesize($output) < 1) {
    @unlink($output);
    $detail = json_decode((string)$stdout, true);
    http_response_code(500);
    exit(e((string)($detail['error'] ?? trim((string)$stderr) ?: 'Analysis export failed.')));
}

$filename = 'DESHCS_Analysis_' . $id . '_' . date('Ymd_His') . '.' . $format;
header('Content-Type: ' . $types[$format]);
header('Content-Disposition: attachment; filename="' . $filename . '"');
header('Content-Length: ' . filesize($output));
header('Cache-Control: private, no-store');
header('X-Content-Type-Options: nosniff');
readfile($output);
@unlink($output);
