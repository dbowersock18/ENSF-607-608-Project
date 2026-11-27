-- Drop every table, so the database can be rebuilt from schema.sql and seed.sql.
-- WARNING: this deletes ALL data in the selected database. Never run it on production.
-- Run order to reset a database:
--   1. database/drop_all.sql
--   2. database/schema.sql
--   3. database/seed.sql
-- Foreign key checks are switched off while dropping, so the order below does not matter.
-- When you add a table to schema.sql, add it here too.

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS event_log;
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS report_orders;
DROP TABLE IF EXISTS reports;
DROP TABLE IF EXISTS billing;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS deliveries;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS item_requests;
DROP TABLE IF EXISTS promotions;
DROP TABLE IF EXISTS shopping_cart_items;
DROP TABLE IF EXISTS shopping_carts;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS listings;
DROP TABLE IF EXISTS stores;
DROP TABLE IF EXISTS admins;
DROP TABLE IF EXISTS sellers;
DROP TABLE IF EXISTS buyers;
DROP TABLE IF EXISTS addresses;
DROP TABLE IF EXISTS users;

SET FOREIGN_KEY_CHECKS = 1;
