-- Phase 36: notification centre, email queue, preferences and temporary protection
CREATE TABLE IF NOT EXISTS phase36_preferences (
 user_id BIGINT UNSIGNED PRIMARY KEY,
 in_app_enabled TINYINT(1) NOT NULL DEFAULT 1,
 email_enabled TINYINT(1) NOT NULL DEFAULT 0,
 security_alerts TINYINT(1) NOT NULL DEFAULT 1,
 admin_alerts TINYINT(1) NOT NULL DEFAULT 1,
 auto_protect TINYINT(1) NOT NULL DEFAULT 1,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 CONSTRAINT fk_p36_pref_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase36_notifications (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 notification_type VARCHAR(60) NOT NULL,
 severity ENUM('info','warning','critical') NOT NULL DEFAULT 'info',
 title VARCHAR(180) NOT NULL,
 body TEXT NOT NULL,
 action_url VARCHAR(255) NULL,
 read_at DATETIME NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 KEY idx_p36_user_unread(user_id,read_at,created_at),
 CONSTRAINT fk_p36_notification_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase36_email_queue (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NULL,
 recipient_email VARCHAR(254) NOT NULL,
 subject VARCHAR(180) NOT NULL,
 body TEXT NOT NULL,
 status ENUM('pending','sending','sent','failed') NOT NULL DEFAULT 'pending',
 attempts TINYINT UNSIGNED NOT NULL DEFAULT 0,
 last_error VARCHAR(1000) NULL,
 sent_at DATETIME NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 KEY idx_p36_queue(status,created_at),
 CONSTRAINT fk_p36_email_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase36_account_protections (
 user_id BIGINT UNSIGNED PRIMARY KEY,
 reason VARCHAR(500) NOT NULL,
 expires_at DATETIME NOT NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 released_at DATETIME NULL,
 released_by BIGINT UNSIGNED NULL,
 KEY idx_p36_protection_expiry(expires_at,released_at),
 CONSTRAINT fk_p36_protection_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p36_protection_reviewer FOREIGN KEY(released_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
