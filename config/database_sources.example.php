<?php
/**
 * Phase 21 credential vault configuration.
 * Prefer setting DESHCS_DB_VAULT_KEY in the Windows service/Apache environment.
 * Generate a key once with: php -r "echo bin2hex(random_bytes(32)), PHP_EOL;"
 * Keep the same key across restarts and backups. Losing it makes saved passwords unrecoverable.
 * Remote source hosts must be listed exactly in DESHCS_DB_ALLOWED_HOSTS (comma-separated).
 * Without that variable, only localhost and loopback IP addresses are allowed.
 */
return [
    'vault_key_env' => 'DESHCS_DB_VAULT_KEY',
];
