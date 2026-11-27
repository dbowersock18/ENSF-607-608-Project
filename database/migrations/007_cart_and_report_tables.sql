-- Pause cart writes while applying this migration.

-- 1. Create shopping cart headers.
CREATE TABLE IF NOT EXISTS shopping_carts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    buyer_user_id INT NOT NULL UNIQUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_shopping_carts_buyer
        FOREIGN KEY (buyer_user_id) REFERENCES buyers(user_id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- 2. Create stored report snapshots.
CREATE TABLE IF NOT EXISTS reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    report_type VARCHAR(40) NOT NULL,
    generated_by_user_id INT NOT NULL,
    generated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    report_data JSON NOT NULL,
    CONSTRAINT fk_reports_user
        FOREIGN KEY (generated_by_user_id) REFERENCES users(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- 3. Link reports to their associated orders.
CREATE TABLE IF NOT EXISTS report_orders (
    report_id INT NOT NULL,
    order_id INT NOT NULL,
    PRIMARY KEY (report_id, order_id),
    CONSTRAINT fk_report_orders_report
        FOREIGN KEY (report_id) REFERENCES reports(id),
    CONSTRAINT fk_report_orders_order
        FOREIGN KEY (order_id) REFERENCES orders(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- 4. Create one cart header for each buyer who already has cart items.
-- Preserve all existing cart items and reuse existing cart headers.
INSERT INTO shopping_carts (buyer_user_id)
SELECT DISTINCT ci.buyer_user_id
FROM shopping_cart_items ci
LEFT JOIN shopping_carts c
    ON c.buyer_user_id = ci.buyer_user_id
WHERE c.id IS NULL;

-- 5. Check whether the new cart foreign key already exists.
SET @cart_fk_exists = (
    SELECT COUNT(*)
    FROM information_schema.TABLE_CONSTRAINTS
    WHERE CONSTRAINT_SCHEMA = DATABASE()
      AND TABLE_NAME = 'shopping_cart_items'
      AND CONSTRAINT_NAME = 'fk_cart_items_cart'
      AND CONSTRAINT_TYPE = 'FOREIGN KEY'
);

-- 6. Add the foreign key only when it is missing.
SET @cart_fk_sql = IF(
    @cart_fk_exists = 0,
    'ALTER TABLE shopping_cart_items ADD CONSTRAINT fk_cart_items_cart FOREIGN KEY (buyer_user_id) REFERENCES shopping_carts(buyer_user_id)',
    'SELECT ''fk_cart_items_cart already exists'' AS migration_message'
);

PREPARE cart_fk_statement FROM @cart_fk_sql;
EXECUTE cart_fk_statement;
DEALLOCATE PREPARE cart_fk_statement;
