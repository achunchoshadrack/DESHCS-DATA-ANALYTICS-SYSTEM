-- Phase 35: security monitoring, risk signals and incident review
CREATE TABLE IF NOT EXISTS phase35_incidents (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NULL,
 incident_type VARCHAR(60) NOT NULL,
 severity ENUM('info','warning','critical') NOT NULL DEFAULT 'warning',
 risk_score TINYINT UNSIGNED NOT NULL DEFAULT 0,
 title VARCHAR(180) NOT NULL,
 details TEXT NULL,
 ip_address VARCHAR(45) NULL,
 occurrences INT UNSIGNED NOT NULL DEFAULT 1,
 status ENUM('open','investigating','resolved','dismissed') NOT NULL DEFAULT 'open',
 reviewed_by BIGINT UNSIGNED NULL,
 review_note VARCHAR(1000) NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 last_seen_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 reviewed_at DATETIME NULL,
 KEY idx_p35_status(status,severity,last_seen_at),
 KEY idx_p35_user(user_id,last_seen_at),
 KEY idx_p35_type(incident_type,last_seen_at),
 CONSTRAINT fk_p35_incident_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
