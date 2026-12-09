CREATE TABLE IF NOT EXISTS phase22_pipelines (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 user_id BIGINT UNSIGNED NOT NULL,
 name VARCHAR(140) NOT NULL,
 source_connection_id BIGINT UNSIGNED NOT NULL,
 destination_connection_id BIGINT UNSIGNED NOT NULL,
 source_query TEXT NOT NULL,
 destination_table VARCHAR(128) NOT NULL,
 field_mapping JSON NULL,
 batch_size INT UNSIGNED NOT NULL DEFAULT 500,
 status ENUM('active','paused') NOT NULL DEFAULT 'active',
 last_run_at DATETIME NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY(id), KEY idx_p22_user(user_id),
 CONSTRAINT fk_p22_pipeline_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_p22_source FOREIGN KEY(source_connection_id) REFERENCES phase21_connections(id) ON DELETE CASCADE,
 CONSTRAINT fk_p22_destination FOREIGN KEY(destination_connection_id) REFERENCES phase21_connections(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS phase22_jobs (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 pipeline_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 status ENUM('queued','running','success','failed') NOT NULL DEFAULT 'queued',
 rows_read INT UNSIGNED NOT NULL DEFAULT 0,
 rows_written INT UNSIGNED NOT NULL DEFAULT 0,
 error_text VARCHAR(1000) NULL,
 started_at DATETIME NULL,
 finished_at DATETIME NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(id), KEY idx_p22_queue(status,created_at), KEY idx_p22_user(user_id,created_at),
 CONSTRAINT fk_p22_job_pipeline FOREIGN KEY(pipeline_id) REFERENCES phase22_pipelines(id) ON DELETE CASCADE,
 CONSTRAINT fk_p22_job_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
