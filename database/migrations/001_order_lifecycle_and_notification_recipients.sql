-- Migration for databases created before this change (e.g. the shared dev database).
-- New databases get these columns from schema.sql and do not need this file.
-- Run ONCE against the dev database, then against prod, after the PR is merged.

-- Orders: track whether the order is holding reserved stock.
ALTER TABLE orders
    ADD COLUMN stock_reserved BOOLEAN NOT NULL DEFAULT FALSE AFTER status_reason;

-- Existing reserved orders were reserved by the inventory consumer, so they hold stock.
-- (Seed orders were inserted directly and their inventory has no reserved quantity.)
UPDATE orders o
SET o.stock_reserved = TRUE
WHERE o.status = 'reserved'
  AND NOT EXISTS (
      SELECT 1 FROM order_items i
      JOIN inventory inv ON inv.product_id = i.product_id
      WHERE i.order_id = o.id AND inv.quantity_reserved < i.quantity
  );

-- Notifications: each one now belongs to a user and to the event that created it.
-- Old notifications have no recipient, so they are removed.
DELETE FROM notifications;

ALTER TABLE notifications
    ADD COLUMN user_id INT NOT NULL AFTER id,
    ADD COLUMN event_id CHAR(36) NOT NULL AFTER user_id,
    ADD CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users(id),
    ADD CONSTRAINT uq_notifications_event_user UNIQUE (event_id, user_id),
    ADD INDEX idx_notifications_user (user_id, id);
