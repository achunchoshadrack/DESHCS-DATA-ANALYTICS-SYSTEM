<?php
$laragonPython = 'C:\\laragon\\bin\\python\\python-3.13\\python.exe';
$python = getenv('DESHCS_PYTHON') ?: (is_file($laragonPython) ? $laragonPython : 'python');

return [
    'executable' => $python,
    'engine_path' => dirname(__DIR__) . DIRECTORY_SEPARATOR . 'python_engine' . DIRECTORY_SEPARATOR . 'main.py',
    'timeout_seconds' => 120,
];
