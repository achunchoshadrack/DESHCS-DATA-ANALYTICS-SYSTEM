<?php
declare(strict_types=1);
require_once __DIR__ . '/app/bootstrap.php';
if (is_authenticated()) redirect('dashboard.php');
$error = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    verify_csrf();
    $name = trim((string)($_POST['name'] ?? ''));
    $email = filter_var(trim((string)($_POST['email'] ?? '')), FILTER_VALIDATE_EMAIL);
    $password = (string)($_POST['password'] ?? '');
    if ($name === '' || !$email || strlen($password) < 10) {
        $error = 'Enter a name, valid email and password of at least 10 characters.';
    } else {
        $hash = password_hash($password, PASSWORD_DEFAULT);
        try {
            $stmt = db()->prepare('INSERT INTO users (name,email,password_hash,role,status) VALUES (?,?,?,"analyst","active")');
            $stmt->bind_param('sss', $name, $email, $hash);
            $stmt->execute();
            $_SESSION['flash'] = 'Account created. You can now sign in.';
            redirect('login.php');
        } catch (mysqli_sql_exception $e) {
            error_log('Account registration failed (' . $e->getCode() . '): ' . $e->getMessage());
            $error = $e->getCode() === 1062 ? 'That email address is already registered.' : 'Unable to create account. Check the server log.';
        }
    }
}
$pageTitle = 'Create account';
require __DIR__ . '/app/views/auth_register.php';
