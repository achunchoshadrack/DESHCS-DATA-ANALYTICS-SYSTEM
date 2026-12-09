-- Phase 34: sessions, devices and one-time MFA recovery codes
CREATE TABLE IF NOT EXISTS phase34_sessions (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL, session_hash CHAR(64) NOT NULL,
 device_label VARCHAR(120) NOT NULL, ip_address VARCHAR(45) NULL, user_agent VARCHAR(255) NULL,
 created_at DATETIME NOT NULL, last_seen_at DATETIME NOT NULL, revoked_at DATETIME NULL,
 UNIQUE KEY uq_p34_session(user_id,session_hash), KEY idx_p34_user_active(user_id,revoked_at,last_seen_at),
 CONSTRAINT fk_p34_session_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase34_recovery_codes (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY, user_id BIGINT UNSIGNED NOT NULL,
 code_hash VARCHAR(255) NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, used_at DATETIME NULL,
 KEY idx_p34_codes_user(user_id,used_at),
 CONSTRAINT fk_p34_codes_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
