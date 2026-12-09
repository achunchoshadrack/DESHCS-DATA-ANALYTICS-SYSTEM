-- Phase 12: secure model deployment and prediction audit
CREATE TABLE IF NOT EXISTS model_deployments (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 model_id BIGINT UNSIGNED NOT NULL,
 deployment_name VARCHAR(190) NOT NULL,
 token_hash CHAR(64) NOT NULL,
 token_prefix VARCHAR(16) NOT NULL,
 status ENUM('active','disabled') NOT NULL DEFAULT 'active',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 last_used_at DATETIME NULL,
 UNIQUE KEY uq_deployment_token_hash(token_hash),
 KEY idx_deployment_owner(user_id,model_id,status),
 CONSTRAINT fk_deployment_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_deployment_model FOREIGN KEY(model_id) REFERENCES machine_learning_models(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS model_prediction_logs (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 deployment_id BIGINT UNSIGNED NOT NULL,
 model_id BIGINT UNSIGNED NOT NULL,
 rows_predicted INT UNSIGNED NOT NULL DEFAULT 0,
 request_bytes INT UNSIGNED NOT NULL DEFAULT 0,
 status ENUM('success','failed') NOT NULL,
 error_message VARCHAR(500) NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 KEY idx_prediction_model(model_id,created_at),
 CONSTRAINT fk_prediction_deployment FOREIGN KEY(deployment_id) REFERENCES model_deployments(id) ON DELETE CASCADE,
 CONSTRAINT fk_prediction_model FOREIGN KEY(model_id) REFERENCES machine_learning_models(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS model_drift_baselines (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 model_id BIGINT UNSIGNED NOT NULL,
 feature_name VARCHAR(190) NOT NULL,
 baseline_json JSON NOT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY uq_model_feature(model_id,feature_name),
 CONSTRAINT fk_drift_model FOREIGN KEY(model_id) REFERENCES machine_learning_models(id) ON DELETE CASCADE
) ENGINE=InnoDB;
