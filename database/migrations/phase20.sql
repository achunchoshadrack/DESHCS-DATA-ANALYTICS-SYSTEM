-- Phase 20: scheduled report delivery and execution history
CREATE TABLE IF NOT EXISTS phase20_schedules (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NOT NULL,
  workspace_id CHAR(24) NOT NULL,
  title VARCHAR(120) NOT NULL,
  frequency ENUM('daily','weekly','monthly') NOT NULL DEFAULT 'weekly',
  send_time TIME NOT NULL DEFAULT '08:00:00',
  report_format ENUM('pdf','xlsx','csv') NOT NULL DEFAULT 'pdf',
  recipients_json JSON NOT NULL,
  alert_drop_percent DECIMAL(6,2) NULL,
  active TINYINT(1) NOT NULL DEFAULT 1,
  next_run_at DATETIME NOT NULL,
  locked_until DATETIME NULL,
  consecutive_failures INT UNSIGNED NOT NULL DEFAULT 0,
  max_attempts TINYINT UNSIGNED NOT NULL DEFAULT 3,
  last_run_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_p20_schedule_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_p20_due (active,next_run_at,locked_until),
  INDEX idx_p20_user (user_id,created_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS phase20_runs (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  schedule_id BIGINT UNSIGNED NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  status ENUM('running','sent','failed') NOT NULL DEFAULT 'running',
  attempt_number TINYINT UNSIGNED NOT NULL DEFAULT 1,
  recipients_json JSON NOT NULL,
  report_path VARCHAR(500) NULL,
  alert_triggered TINYINT(1) NOT NULL DEFAULT 0,
  error_text TEXT NULL,
  started_at DATETIME NOT NULL,
  finished_at DATETIME NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_p20_run_schedule FOREIGN KEY (schedule_id) REFERENCES phase20_schedules(id) ON DELETE CASCADE,
  CONSTRAINT fk_p20_run_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_p20_run_user (user_id,created_at),
  INDEX idx_p20_run_schedule (schedule_id,created_at)
) ENGINE=InnoDB;
