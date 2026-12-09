CREATE TABLE IF NOT EXISTS phase29_policies (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 policy_name VARCHAR(160) NOT NULL,
 policy_type ENUM('classification','masking','retention','access','sharing') NOT NULL,
 description TEXT NOT NULL,
 policy_rule TEXT NULL,
 status ENUM('draft','active','retired') NOT NULL DEFAULT 'active',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 INDEX idx_p29_policy_user(user_id,status),
 CONSTRAINT fk_p29_policy_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS phase29_findings (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 column_id BIGINT UNSIGNED NOT NULL,
 suggested_sensitivity ENUM('personal','financial','health','credential','other_sensitive') NOT NULL,
 reason VARCHAR(255) NOT NULL,
 status ENUM('pending','confirmed','dismissed') NOT NULL DEFAULT 'pending',
 reviewed_at TIMESTAMP NULL DEFAULT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY uq_p29_finding(column_id,suggested_sensitivity),
 INDEX idx_p29_findings_user(user_id,status),
 CONSTRAINT fk_p29_finding_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p29_finding_column FOREIGN KEY(column_id) REFERENCES phase27_columns(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS phase29_access_requests (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 asset_id BIGINT UNSIGNED NOT NULL,
 asset_owner_id BIGINT UNSIGNED NOT NULL,
 requester_id BIGINT UNSIGNED NOT NULL,
 purpose VARCHAR(500) NOT NULL,
 requested_access ENUM('read','export','edit','administer') NOT NULL DEFAULT 'read',
 status ENUM('pending','approved','denied','revoked') NOT NULL DEFAULT 'pending',
 reviewer_id BIGINT UNSIGNED NULL,
 review_note VARCHAR(500) NULL,
 reviewed_at TIMESTAMP NULL DEFAULT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 INDEX idx_p29_request_owner(asset_owner_id,status),
 INDEX idx_p29_requester(requester_id,status),
 CONSTRAINT fk_p29_request_asset FOREIGN KEY(asset_id) REFERENCES phase27_assets(id) ON DELETE CASCADE,
 CONSTRAINT fk_p29_request_owner FOREIGN KEY(asset_owner_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p29_requester FOREIGN KEY(requester_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p29_reviewer FOREIGN KEY(reviewer_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
