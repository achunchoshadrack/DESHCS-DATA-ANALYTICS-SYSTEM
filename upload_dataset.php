<?php
declare(strict_types=1);
require_once __DIR__ . '/app/bootstrap.php';
require_once __DIR__ . '/app/phase39_tenant_security.php';
require_login();
if ($_SERVER['REQUEST_METHOD'] !== 'POST') redirect('datasets.php');
verify_csrf();
$user = current_user();
$maxBytes = 100 * 1024 * 1024;
$organizationId = (int)($_POST['organization_id'] ?? 0);
$transactionOpen = false;
$allowed = ['csv','tsv','txt','xlsx','xls','json','jsonl','ndjson','xml'];
try {
    if (!isset($_FILES['dataset']) || $_FILES['dataset']['error'] !== UPLOAD_ERR_OK) throw new RuntimeException('Choose a valid file and try again.');
    $file = $_FILES['dataset'];
    if ($file['size'] <= 0 || $file['size'] > $maxBytes) throw new RuntimeException('File must be larger than 0 bytes and no bigger than 100 MB.');
    $db = db();
    if ($organizationId > 0) { $db->begin_transaction(); $transactionOpen = true; p39_upload_organization($db, $organizationId, (int)$user['id'], (int)$file['size']); }
    $ext = strtolower(pathinfo((string)$file['name'], PATHINFO_EXTENSION));
    if (!in_array($ext, $allowed, true)) throw new RuntimeException('Unsupported file type. Allowed: CSV, TSV, TXT, Excel, JSON, JSONL and XML.');
    $userDir = BASE_PATH . '/uploads/datasets/' . (int)$user['id'];
    if (!is_dir($userDir) && !mkdir($userDir, 0750, true) && !is_dir($userDir)) throw new RuntimeException('Could not create dataset storage directory.');
    $stored = bin2hex(random_bytes(20)) . '.' . $ext;
    $absolute = $userDir . DIRECTORY_SEPARATOR . $stored;
    if (!move_uploaded_file($file['tmp_name'], $absolute)) throw new RuntimeException('Could not store uploaded file.');
    $relative = 'uploads/datasets/' . (int)$user['id'] . '/' . $stored;
    $mime = (new finfo(FILEINFO_MIME_TYPE))->file($absolute) ?: 'application/octet-stream';
    $stmt = $db->prepare("INSERT INTO datasets (user_id,original_filename,stored_filename,storage_path,mime_type,file_extension,file_size,status) VALUES (?,?,?,?,?,?,?,'processing')");
    $size = (int)$file['size']; $original = basename((string)$file['name']);
    $stmt->bind_param('isssssi', $user['id'], $original, $stored, $relative, $mime, $ext, $size);
    $stmt->execute(); $datasetId = (int)$db->insert_id;
    if ($organizationId > 0) { $link = $db->prepare('INSERT INTO phase38_dataset_tenants(dataset_id,organization_id,linked_by) VALUES(?,?,?)'); $link->bind_param('iii', $datasetId, $organizationId, $user['id']); $link->execute(); p38_audit($db, $organizationId, (int)$user['id'], 'dataset_uploaded', 'Dataset #'.$datasetId); }
    if ($transactionOpen) { $db->commit(); $transactionOpen = false; }
    $cfg = require BASE_PATH . '/config/python.php';
    $cmd = [$cfg['executable'], $cfg['engine_path']];
    $descriptor = [0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']];
    $process = proc_open($cmd, $descriptor, $pipes, BASE_PATH);
    if (!is_resource($process)) throw new RuntimeException('Could not start the Python data engine.');
    fwrite($pipes[0], json_encode(['action'=>'profile','path'=>$absolute])); fclose($pipes[0]);
    $output = stream_get_contents($pipes[1]); fclose($pipes[1]);
    $errorOutput = stream_get_contents($pipes[2]); fclose($pipes[2]);
    $exitCode = proc_close($process);
    $profile = json_decode((string)$output, true);
    if ($exitCode !== 0 || !is_array($profile) || empty($profile['ok'])) { if (is_array($profile) && !empty($profile['error'])) $failure=(string)$profile['error']; elseif ($exitCode!==0) $failure='Python profiler exited with code '.$exitCode.(trim((string)$errorOutput)!==''?': '.trim((string)$errorOutput):'.'); else $failure='Python profiler returned invalid JSON output.'; throw new RuntimeException($failure); }
    $metadata = json_encode($profile, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE);
    $update = $db->prepare("UPDATE datasets SET row_count=?,column_count=?,metadata_json=?,status='ready' WHERE id=? AND user_id=?");
    $rows = (int)$profile['row_count']; $cols = (int)$profile['column_count'];
    $update->bind_param('iisii', $rows, $cols, $metadata, $datasetId, $user['id']); $update->execute();
    $insertCol = $db->prepare('INSERT INTO dataset_columns (dataset_id,column_name,inferred_type,missing_count,unique_count,profile_json) VALUES (?,?,?,?,?,?)');
    foreach ($profile['columns'] as $column) {
        $name = substr((string)$column['name'], 0, 255); $type = (string)$column['inferred_type'];
        $missing = (int)$column['missing_count']; $unique = (int)$column['unique_count'];
        $details = json_encode($column, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE);
        $insertCol->bind_param('issiis', $datasetId, $name, $type, $missing, $unique, $details); $insertCol->execute();
    }
    $_SESSION['flash'] = 'Dataset uploaded and profiled successfully.';
    redirect('dataset_view.php?id=' . $datasetId);
} catch (Throwable $e) {
    if ($transactionOpen) { db()->rollback(); $transactionOpen = false; if (isset($absolute) && is_file($absolute)) @unlink($absolute); }
    elseif (isset($absolute) && is_file($absolute) && !isset($datasetId)) @unlink($absolute);
    if (isset($datasetId)) {
        $failed = $db->prepare("UPDATE datasets SET status='failed' WHERE id=? AND user_id=?");
        $failed->bind_param('ii', $datasetId, $user['id']); $failed->execute();
    }
    $_SESSION['flash'] = 'Upload failed: ' . $e->getMessage();
    redirect('datasets.php');
}
