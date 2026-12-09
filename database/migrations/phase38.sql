-- Phase 38: organization memberships, tenant-scoped dataset registry and plans
CREATE TABLE IF NOT EXISTS phase38_memberships (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 organization_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 department_id BIGINT UNSIGNED NULL,
 member_role ENUM('owner','org_admin','analyst','member','viewer') NOT NULL DEFAULT 'member',
 status ENUM('active','invited','suspended') NOT NULL DEFAULT 'active',
 invited_by BIGINT UNSIGNED NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY uq_p38_org_user(organization_id,user_id),
 KEY idx_p38_user_status(user_id,status),
 CONSTRAINT fk_p38m_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE CASCADE,
 CONSTRAINT fk_p38m_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p38m_dept FOREIGN KEY(department_id) REFERENCES phase37_departments(id) ON DELETE SET NULL,
 CONSTRAINT fk_p38m_inviter FOREIGN KEY(invited_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase38_plans (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 organization_id BIGINT UNSIGNED NOT NULL UNIQUE,
 plan_name VARCHAR(80) NOT NULL DEFAULT 'Starter',
 max_users INT UNSIGNED NOT NULL DEFAULT 5,
 max_datasets INT UNSIGNED NOT NULL DEFAULT 25,
 max_storage_bytes BIGINT UNSIGNED NOT NULL DEFAULT 1073741824,
 status ENUM('trial','active','suspended','cancelled') NOT NULL DEFAULT 'trial',
 starts_at DATETIME NULL,
 ends_at DATETIME NULL,
 updated_by BIGINT UNSIGNED NULL,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 CONSTRAINT fk_p38p_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE CASCADE,
 CONSTRAINT fk_p38p_user FOREIGN KEY(updated_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase38_dataset_tenants (
 dataset_id BIGINT UNSIGNED PRIMARY KEY,
 organization_id BIGINT UNSIGNED NOT NULL,
 linked_by BIGINT UNSIGNED NOT NULL,
 linked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 KEY idx_p38_dataset_org(organization_id),
 CONSTRAINT fk_p38dt_dataset FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE,
 CONSTRAINT fk_p38dt_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE CASCADE,
 CONSTRAINT fk_p38dt_user FOREIGN KEY(linked_by) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase38_audit (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 organization_id BIGINT UNSIGNED NOT NULL,
 actor_id BIGINT UNSIGNED NULL,
 event_type VARCHAR(80) NOT NULL,
 details VARCHAR(500) NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 KEY idx_p38_audit_org_date(organization_id,created_at),
 CONSTRAINT fk_p38a_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE CASCADE,
 CONSTRAINT fk_p38a_actor FOREIGN KEY(actor_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- Backfill creator as owner for organizations created in Phase 37
INSERT IGNORE INTO phase38_memberships(organization_id,user_id,member_role,status)
 SELECT id,created_by,'owner','active' FROM phase37_organizations;
INSERT IGNORE INTO phase38_plans(organization_id,plan_name,max_users,max_datasets,max_storage_bytes,status)
 SELECT id,'Starter',5,25,1073741824,'trial' FROM phase37_organizations;
