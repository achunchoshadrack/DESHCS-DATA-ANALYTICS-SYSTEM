-- Phase 19: controlled sharing and audit trail for Phase 18 BI workspaces.
-- Run once after the base schema and previous phase migrations.
CREATE TABLE IF NOT EXISTS phase19_workspace_shares (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  owner_user_id BIGINT UNSIGNED NOT NULL,
  recipient_user_id BIGINT UNSIGNED NOT NULL,
  workspace_id CHAR(24) NOT NULL,
  permission ENUM('viewer') NOT NULL DEFAULT 'viewer',
  status ENUM('active','revoked') NOT NULL DEFAULT 'active',
  expires_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  revoked_at DATETIME NULL,
  CONSTRAINT fk_p19_share_owner FOREIGN KEY (owner_user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_p19_share_recipient FOREIGN KEY (recipient_user_id) REFERENCES users(id) ON DELETE CASCADE,
  UNIQUE KEY uq_p19_share (owner_user_id, recipient_user_id, workspace_id),
  INDEX idx_p19_recipient (recipient_user_id, status),
  INDEX idx_p19_workspace (owner_user_id, workspace_id, status)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS phase19_audit_logs (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  actor_user_id BIGINT UNSIGNED NULL,
  share_id BIGINT UNSIGNED NULL,
  action VARCHAR(40) NOT NULL,
  details_json JSON NULL,
  ip_address VARCHAR(45) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_p19_audit_actor FOREIGN KEY (actor_user_id) REFERENCES users(id) ON DELETE SET NULL,
  CONSTRAINT fk_p19_audit_share FOREIGN KEY (share_id) REFERENCES phase19_workspace_shares(id) ON DELETE SET NULL,
  INDEX idx_p19_audit_created (created_at),
  INDEX idx_p19_audit_actor (actor_user_id)
) ENGINE=InnoDB;
