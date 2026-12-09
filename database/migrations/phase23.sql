CREATE TABLE IF NOT EXISTS phase23_warehouses (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 user_id BIGINT UNSIGNED NOT NULL,
 name VARCHAR(140) NOT NULL,
 description TEXT NULL,
 schema_style ENUM('star','snowflake','custom') NOT NULL DEFAULT 'star',
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY(id), KEY idx_p23_user(user_id),
 CONSTRAINT fk_p23_wh_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS phase23_objects (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 warehouse_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 object_name VARCHAR(128) NOT NULL,
 object_type ENUM('fact','dimension') NOT NULL,
 description TEXT NULL,
 scd_strategy ENUM('none','type1','type2') NOT NULL DEFAULT 'none',
 columns_json JSON NOT NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(id), UNIQUE KEY uq_p23_object(warehouse_id,object_name), KEY idx_p23_objects_user(user_id),
 CONSTRAINT fk_p23_obj_wh FOREIGN KEY(warehouse_id) REFERENCES phase23_warehouses(id) ON DELETE CASCADE,
 CONSTRAINT fk_p23_obj_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS phase23_lineage (
 id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 warehouse_id BIGINT UNSIGNED NOT NULL,
 user_id BIGINT UNSIGNED NOT NULL,
 event_type VARCHAR(60) NOT NULL,
 source_label VARCHAR(190) NULL,
 destination_label VARCHAR(190) NULL,
 details_json JSON NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(id), KEY idx_p23_lineage(warehouse_id,created_at),
 CONSTRAINT fk_p23_lin_wh FOREIGN KEY(warehouse_id) REFERENCES phase23_warehouses(id) ON DELETE CASCADE,
 CONSTRAINT fk_p23_lin_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
