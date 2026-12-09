CREATE TABLE IF NOT EXISTS phase21_connections (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 user_id BIGINT UNSIGNED NOT NULL,
 name VARCHAR(120) NOT NULL,
 engine ENUM('mysql','pgsql','sqlsrv') NOT NULL,
 host VARCHAR(253) NOT NULL,
 port INT UNSIGNED NOT NULL,
 database_name VARCHAR(128) NOT NULL,
 username VARCHAR(128) NOT NULL,
 password_cipher TEXT NOT NULL,
 status ENUM('saved','tested','error') NOT NULL DEFAULT 'saved',
 last_tested_at DATETIME NULL,
 last_error VARCHAR(500) NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY(id), KEY idx_p21_user(user_id),
 CONSTRAINT fk_p21_connection_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS phase21_query_history (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 user_id BIGINT UNSIGNED NOT NULL,
 connection_id BIGINT UNSIGNED NOT NULL,
 query_text TEXT NOT NULL,
 row_count INT UNSIGNED NOT NULL DEFAULT 0,
 duration_ms INT UNSIGNED NOT NULL DEFAULT 0,
 status ENUM('success','failed') NOT NULL,
 error_text VARCHAR(500) NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(id), KEY idx_p21_history_user(user_id,created_at), KEY idx_p21_history_connection(connection_id),
 CONSTRAINT fk_p21_history_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p21_history_connection FOREIGN KEY(connection_id) REFERENCES phase21_connections(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
