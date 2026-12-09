-- Phase 39: tenant authorization and security audit
CREATE TABLE IF NOT EXISTS phase39_tenant_access_events (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 organization_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NULL,
 dataset_id BIGINT UNSIGNED NULL,
 capability VARCHAR(24) NOT NULL,
 decision ENUM('allowed','denied') NOT NULL,
 reason VARCHAR(255) NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 KEY idx_p39_org_created(organization_id,created_at),
 KEY idx_p39_dataset_created(dataset_id,created_at),
 CONSTRAINT fk_p39_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE CASCADE,
 CONSTRAINT fk_p39_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL,
 CONSTRAINT fk_p39_dataset FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Preserve the source dataset on generated reports, including reports with no completed analysis job.
CREATE TABLE IF NOT EXISTS phase39_report_datasets (
 report_id BIGINT UNSIGNED PRIMARY KEY,
 dataset_id BIGINT UNSIGNED NOT NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 KEY idx_p39_report_dataset(dataset_id),
 CONSTRAINT fk_p39rd_report FOREIGN KEY(report_id) REFERENCES reports(id) ON DELETE CASCADE,
 CONSTRAINT fk_p39rd_dataset FOREIGN KEY(dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
