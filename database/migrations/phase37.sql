-- Phase 37: administration, organization structure, platform settings and backup registry
CREATE TABLE IF NOT EXISTS phase37_settings (
 setting_key VARCHAR(100) PRIMARY KEY,
 setting_value TEXT NULL,
 updated_by BIGINT UNSIGNED NULL,
 updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 CONSTRAINT fk_p37_setting_user FOREIGN KEY(updated_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase37_organizations (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(180) NOT NULL,
 code VARCHAR(40) NULL UNIQUE,
 status ENUM('active','inactive') NOT NULL DEFAULT 'active',
 created_by BIGINT UNSIGNED NOT NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_p37_org_creator FOREIGN KEY(created_by) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase37_departments (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 organization_id BIGINT UNSIGNED NOT NULL,
 name VARCHAR(160) NOT NULL,
 description VARCHAR(500) NULL,
 status ENUM('active','inactive') NOT NULL DEFAULT 'active',
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY uq_p37_department(organization_id,name),
 CONSTRAINT fk_p37_dept_org FOREIGN KEY(organization_id) REFERENCES phase37_organizations(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS phase37_backup_registry (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 backup_name VARCHAR(255) NOT NULL,
 backup_path VARCHAR(700) NOT NULL,
 file_size BIGINT UNSIGNED NOT NULL DEFAULT 0,
 sha256 CHAR(64) NOT NULL,
 status ENUM('completed','failed') NOT NULL,
 created_by BIGINT UNSIGNED NULL,
 notes VARCHAR(500) NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 KEY idx_p37_backup_created(created_at),
 CONSTRAINT fk_p37_backup_user FOREIGN KEY(created_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT IGNORE INTO phase37_settings(setting_key,setting_value) VALUES
 ('platform_name','DESHCS-DATA-ANALYTICS-SYSTEM'),
 ('maintenance_mode','0'),
 ('default_timezone','Africa/Douala'),
 ('support_email','');
