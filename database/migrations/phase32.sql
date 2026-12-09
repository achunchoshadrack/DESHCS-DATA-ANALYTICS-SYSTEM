-- Phase 32: central dataset permission enforcement and audit integration.
-- Requires Phase 27, 30 and 31 migrations. Run once.
ALTER TABLE phase27_assets
  ADD COLUMN source_entity_type VARCHAR(40) NULL,
  ADD COLUMN source_entity_id BIGINT UNSIGNED NULL,
  ADD UNIQUE KEY uq_p27_source_entity(source_entity_type,source_entity_id),
  ADD INDEX idx_p27_source_entity(source_entity_type,source_entity_id);

CREATE TABLE IF NOT EXISTS phase32_security_reviews (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 review_name VARCHAR(160) NOT NULL,
 review_scope ENUM('datasets','asset_permissions','security_events','all') NOT NULL DEFAULT 'all',
 status ENUM('open','completed','dismissed') NOT NULL DEFAULT 'open',
 findings_json LONGTEXT NULL,
 reviewed_at DATETIME NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 INDEX idx_p32_review_user(user_id,status,created_at),
 CONSTRAINT fk_p32_review_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
