-- Migration for databases created before reservation expiry (e.g. the shared dev database).
-- New databases get these changes from schema.sql and do not need this file.
-- Run ONCE against the dev database, then against prod, after the PR is merged.
-- Requires migration 001 to have been run first.

-- Allow the new "expired" status, and record when stock was reserved and when it expires.
ALTER TABLE orders
    MODIFY COLUMN status ENUM('placed', 'reserved', 'completed', 'cancelled', 'expired', 'payment-failed')
        NOT NULL DEFAULT 'placed',
    ADD COLUMN reserved_at DATETIME NULL AFTER updated_at,
    ADD COLUMN reservation_expires_at DATETIME NULL AFTER reserved_at,
    ADD INDEX idx_orders_reservation_expiry (status, reservation_expires_at);

-- Orders that are already reserved have no deadline yet. A NULL deadline never expires,
-- so give them one: one hour from now (UTC), the same window as a new reservation.
UPDATE orders
SET reserved_at = updated_at,
    reservation_expires_at = DATE_ADD(UTC_TIMESTAMP(), INTERVAL 1 HOUR)
WHERE status = 'reserved'
  AND reservation_expires_at IS NULL;
