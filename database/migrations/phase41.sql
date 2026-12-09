-- Phase 41: centralized tenant-aware background job queue
CREATE TABLE IF NOT EXISTS phase41_queue (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 organization_id BIGINT UNSIGNED NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 job_type ENUM('warehouse_automation','etl_transfer') NOT NULL,
 resource_type ENUM('warehouse_object','etl_pipeline') NOT NULL,
 resource_id BIGINT UNSIGNED NOT NULL,
 payload_json JSON NOT NULL,
 priority TINYINT UNSIGNED NOT NULL DEFAULT 5,
 status ENUM('queued','running','succeeded','retry_wait','failed','cancelled') NOT NULL DEFAULT 'queued',
 attempts SMALLINT UNSIGNED NOT NULL DEFAULT 0,
 max_attempts SMALLINT UNSIGNED NOT NULL DEFAULT 3,
 available_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 locked_at DATETIME NULL,
 locked_by VARCHAR(100) NULL,
 started_at DATETIME NULL,
 finished_at DATETIME NULL,
 duration_ms INT UNSIGNED NULL,
 result_json JSON NULL,
 error_text VARCHAR(1000) NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 KEY idx_p41_claim(status,available_at,priority,id),
 KEY idx_p41_org(organization_id,status),
 KEY idx_p41_user(user_id,created_at),
 CONSTRAINT fk_p41_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p41_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase41_worker_heartbeats (
 worker_id VARCHAR(100) PRIMARY KEY,
 hostname VARCHAR(190) NOT NULL,
 last_seen_at DATETIME NOT NULL,
 jobs_completed BIGINT UNSIGNED NOT NULL DEFAULT 0,
 jobs_failed BIGINT UNSIGNED NOT NULL DEFAULT 0,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
