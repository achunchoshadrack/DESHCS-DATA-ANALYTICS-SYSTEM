<?php
declare(strict_types=1);
function e(?string $value): string { return htmlspecialchars($value ?? '', ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }
function redirect(string $path): never {
    $base = rtrim((require BASE_PATH . '/config/app.php')['base_url'], '/');
    header('Location: ' . $base . '/' . ltrim($path, '/')); exit;
}
function is_authenticated(): bool { return isset($_SESSION['user']['id']); }
function current_user(): array { return $_SESSION['user'] ?? []; }
function require_login(): void {
    if (!is_authenticated()) redirect('login.php');
    require_once __DIR__ . '/phase34_security.php';
    p34_touch_session(db(), (int) current_user()['id']);
}
function csrf_token(): string {
    if (empty($_SESSION['csrf'])) $_SESSION['csrf'] = bin2hex(random_bytes(32));
    return $_SESSION['csrf'];
}
function verify_csrf(): void {
    $token = (string)($_POST['_csrf'] ?? '');
    if (!hash_equals(csrf_token(), $token)) { http_response_code(419); exit('Security token expired. Reload and try again.'); }
}
function flash_message(): ?string { $m = $_SESSION['flash'] ?? null; unset($_SESSION['flash']); return $m; }
