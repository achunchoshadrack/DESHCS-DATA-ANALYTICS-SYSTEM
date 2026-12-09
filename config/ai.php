<?php
declare(strict_types=1);
// Optional .env loader. Keep .env outside public deployments where possible.
$envFile = dirname(__DIR__) . DIRECTORY_SEPARATOR . '.env';
if (is_file($envFile) && is_readable($envFile)) {
    foreach (file($envFile, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) ?: [] as $line) {
        $line = trim($line);
        if ($line === '' || str_starts_with($line, '#') || !str_contains($line, '=')) continue;
        [$key, $value] = explode('=', $line, 2);
        $key = trim($key); $value = trim(trim($value), "\"'");
        if ($key !== '' && getenv($key) === false) putenv($key . '=' . $value);
    }
}
return [
    'enabled' => filter_var(getenv('AI_ENABLED') ?: 'false', FILTER_VALIDATE_BOOLEAN),
    'base_url' => rtrim((string)(getenv('AI_API_BASE_URL') ?: ''), '/'),
    'api_key' => (string)(getenv('AI_API_KEY') ?: ''),
    'model' => (string)(getenv('AI_MODEL') ?: ''),
    'timeout' => max(10, min(120, (int)(getenv('AI_TIMEOUT') ?: 45))),
];
