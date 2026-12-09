CREATE TABLE IF NOT EXISTS phase30_asset_permissions (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 asset_id BIGINT UNSIGNED NOT NULL,
 owner_user_id BIGINT UNSIGNED NOT NULL,
 grantee_user_id BIGINT UNSIGNED NOT NULL,
 permission ENUM('read','export','edit','administer') NOT NULL DEFAULT 'read',
 source_request_id BIGINT UNSIGNED NULL,
 granted_by BIGINT UNSIGNED NOT NULL,
 expires_at DATETIME NULL,
 status ENUM('active','revoked','expired') NOT NULL DEFAULT 'active',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 UNIQUE KEY uq_p30_asset_grantee_permission(asset_id,grantee_user_id,permission),
 INDEX idx_p30_grantee(grantee_user_id,status),
 INDEX idx_p30_owner(owner_user_id,status),
 CONSTRAINT fk_p30_permission_asset FOREIGN KEY(asset_id) REFERENCES phase27_assets(id) ON DELETE CASCADE,
 CONSTRAINT fk_p30_permission_owner FOREIGN KEY(owner_user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p30_permission_grantee FOREIGN KEY(grantee_user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p30_permission_grantor FOREIGN KEY(granted_by) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p30_permission_request FOREIGN KEY(source_request_id) REFERENCES phase29_access_requests(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS phase30_security_events (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NULL,
 event_type VARCHAR(80) NOT NULL,
 severity ENUM('info','warning','critical') NOT NULL DEFAULT 'info',
 entity_type VARCHAR(50) NULL,
 entity_id BIGINT UNSIGNED NULL,
 ip_address VARCHAR(45) NULL,
 user_agent VARCHAR(255) NULL,
 details VARCHAR(500) NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 INDEX idx_p30_events_user(user_id,created_at),
 INDEX idx_p30_events_type(event_type,created_at),
 CONSTRAINT fk_p30_event_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS phase30_retention_rules (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 rule_name VARCHAR(160) NOT NULL,
 target_type ENUM('dataset','report','audit_log','temporary_file') NOT NULL,
 retention_days INT UNSIGNED NOT NULL,
 action ENUM('review','archive','delete') NOT NULL DEFAULT 'review',
 enabled TINYINT(1) NOT NULL DEFAULT 0,
 last_evaluated_at DATETIME NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 INDEX idx_p30_retention_user(user_id,enabled),
 CONSTRAINT fk_p30_retention_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
