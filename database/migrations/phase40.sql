-- Phase 40: bind ETL pipelines and warehouse model objects to organizations.
CREATE TABLE IF NOT EXISTS phase40_resource_tenants (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 resource_type ENUM('etl_pipeline','warehouse_object') NOT NULL,
 resource_id BIGINT UNSIGNED NOT NULL,
 organization_id BIGINT UNSIGNED NOT NULL,
 linked_by BIGINT UNSIGNED NOT NULL,
 linked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY uq_p40_resource(resource_type,resource_id),
 KEY idx_p40_org(organization_id),
 CONSTRAINT fk_p40_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE CASCADE,
 CONSTRAINT fk_p40_user FOREIGN KEY(linked_by) REFERENCES users(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase40_job_access_audit (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 organization_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NULL,
 resource_type VARCHAR(24) NOT NULL,
 resource_id BIGINT UNSIGNED NOT NULL,
 decision ENUM('allowed','denied') NOT NULL,
 details VARCHAR(255) NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 KEY idx_p40_org_time(organization_id,created_at),
 KEY idx_p40_resource(resource_type,resource_id),
 CONSTRAINT fk_p40a_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE CASCADE,
 CONSTRAINT fk_p40a_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
