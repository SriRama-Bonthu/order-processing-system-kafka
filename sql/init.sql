CREATE DATABASE IF NOT EXISTS orderdb;
USE orderdb;

CREATE TABLE IF NOT EXISTS orders (
  id CHAR(36) PRIMARY KEY,
  user_id CHAR(36) NOT NULL,
  items JSON NOT NULL,
  status ENUM('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED') NOT NULL DEFAULT 'PENDING',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  event_id CHAR(36) NOT NULL,
  INDEX idx_orders_status (status),
  INDEX idx_orders_user_id (user_id)
);

CREATE TABLE IF NOT EXISTS outbox_events (
  id CHAR(36) PRIMARY KEY,
  aggregate_type VARCHAR(50) NOT NULL,
  aggregate_id CHAR(36) NOT NULL,
  event_type VARCHAR(100) NOT NULL,
  payload JSON NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  processed BOOLEAN NOT NULL DEFAULT FALSE,
  processed_at TIMESTAMP NULL,
  INDEX idx_outbox_processed_created (processed, created_at)
);

CREATE TABLE IF NOT EXISTS inventory (
  sku VARCHAR(64) PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  stock INT NOT NULL,
  last_updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_inventory_stock (stock)
);

CREATE TABLE IF NOT EXISTS processed_events (
  consumer_id VARCHAR(100) NOT NULL,
  event_id CHAR(36) NOT NULL,
  processed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (consumer_id, event_id)
);

INSERT INTO inventory (sku, name, stock) VALUES
  ('SKU-IPHONE-15', 'iPhone 15', 20),
  ('SKU-MACBOOK-AIR', 'MacBook Air', 15),
  ('SKU-AIRPODS-PRO', 'AirPods Pro', 50),
  ('SKU-IPAD-10', 'iPad 10', 25),
  ('SKU-APPLE-WATCH', 'Apple Watch', 30)
ON DUPLICATE KEY UPDATE
  name = VALUES(name),
  stock = VALUES(stock);
