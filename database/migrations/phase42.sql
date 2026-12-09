-- Phase 42: scheduling, tenant concurrency, stale-worker recovery and resource telemetry
CREATE TABLE IF NOT EXISTS phase42_schedules (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 organization_id BIGINT UNSIGNED NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 job_type ENUM('warehouse_automation','etl_transfer') NOT NULL,
 source_job_id BIGINT UNSIGNED NOT NULL,
 interval_seconds INT UNSIGNED NOT NULL,
 priority TINYINT UNSIGNED NOT NULL DEFAULT 5,
 max_attempts SMALLINT UNSIGNED NOT NULL DEFAULT 3,
 next_run_at DATETIME NOT NULL,
 last_enqueued_at DATETIME NULL,
 enabled TINYINT(1) NOT NULL DEFAULT 1,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 KEY idx_p42_due(enabled,next_run_at), KEY idx_p42_org(organization_id,enabled),
 CONSTRAINT fk_p42_schedule_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p42_schedule_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase42_org_limits (
 organization_id BIGINT UNSIGNED PRIMARY KEY,
 max_concurrent_jobs TINYINT UNSIGNED NOT NULL DEFAULT 2,
 max_queue_depth INT UNSIGNED NOT NULL DEFAULT 100,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 CONSTRAINT fk_p42_limit_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
ALTER TABLE phase41_worker_heartbeats
 ADD COLUMN memory_peak_bytes BIGINT UNSIGNED NOT NULL DEFAULT 0,
 ADD COLUMN last_job_duration_ms INT UNSIGNED NULL;
ALTER TABLE phase41_queue
 ADD COLUMN recovered_count SMALLINT UNSIGNED NOT NULL DEFAULT 0,
 ADD COLUMN heartbeat_at DATETIME NULL;
