-- Migration for databases created before receipts (e.g. the shared dev database).
-- New databases get this table from schema.sql and do not need this file.
-- Run ONCE against the dev database, then against prod.

-- One billing record (receipt) per completed order.
CREATE TABLE IF NOT EXISTS billing (
    order_id INT PRIMARY KEY,
    total_amount DECIMAL(20, 2) NOT NULL,
    issued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_billing_order FOREIGN KEY (order_id) REFERENCES orders(id),
    CONSTRAINT chk_billing_total CHECK (total_amount >= 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Backfill: orders completed before this change get a receipt too.
-- issued_at is the time this migration runs, not the original completion time.
INSERT IGNORE INTO billing (order_id, total_amount)
SELECT id, total_amount
FROM orders
WHERE status = 'completed';
