-- Migration for databases created before best-before alerts (e.g. the shared dev database).
-- New databases get this column from schema.sql and do not need this file.
-- Run ONCE against the dev database, then against prod.
-- Requires add_product_best_before.sql to have been run first.

-- The best-before date the seller was last warned about, so each date is warned about once.
ALTER TABLE products
    ADD COLUMN best_before_alert_for DATE NULL AFTER best_before;
