-- Development/demo data for MySQL 8.
-- To reset a database, select the DEVELOPMENT database and run, in order:
--   1. database/drop_all.sql   (deletes every table)
--   2. database/schema.sql
--   3. database/seed.sql       (this file)
-- Command-line alternative: mysql --host=<host> --port=<port> --user=<user> -p <database> < database/seed.sql
-- This file inserts data only; it never deletes or replaces existing rows.
-- Run ONCE per database. IDs 900001-900099 and demo_* usernames must be unused.
-- Stop on any SQL error and execute ROLLBACK; do not continue to COMMIT.
-- All seven fictional accounts use password: MarketDemo2026!
-- Buyers: demo_alex, demo_jordan, demo_sam
-- Sellers: demo_garden, demo_orchard, demo_bakery
-- Admin: demo_admin
-- other Admin: test_admin, admin. Password: 12345678
-- The Argon2id hash below is compatible with app/core/security.py.
-- Event logs and notifications are intentionally left for the real event consumers.
-- Inserting orders here does not publish RabbitMQ events; use the app to demo that flow.
-- IDs start at 900001, so rows created through the app afterwards get IDs above 900099.
-- Use these IDs when calling the API, e.g. storeId 900001 for Prairie Garden Stand.

START TRANSACTION;

SET @demo_password_hash = '$argon2id$v=19$m=65536,t=3,p=4$s61PY5LwoIA/75wJpTB5gQ$RH4ey5EP45z0HVg+tNuowJzLKvNPiv4U83GzWbEc9+k';

INSERT INTO users (id, username, password_hash, email, role) VALUES
(900001, 'demo_alex', @demo_password_hash, 'alex@example.com', 'buyer'),
(900002, 'demo_jordan', @demo_password_hash, 'jordan@example.com', 'buyer'),
(900003, 'demo_sam', @demo_password_hash, 'sam@example.com', 'buyer'),
(900004, 'demo_garden', @demo_password_hash, 'garden@example.com', 'seller'),
(900005, 'demo_orchard', @demo_password_hash, 'orchard@example.com', 'seller'),
(900006, 'demo_bakery', @demo_password_hash, 'bakery@example.com', 'seller'),
(900007, 'demo_admin', @demo_password_hash, 'admin@example.com', 'admin');

-- Fictional addresses for demonstration only.
INSERT INTO addresses (id, owner_user_id, street, city, province, postal_code, country) VALUES
(900001, 900001, '101 Demo Lane NW', 'Calgary', 'AB', NULL, 'Canada'),
(900002, 900002, '202 Sample Avenue SW', 'Calgary', 'AB', NULL, 'Canada'),
(900003, 900003, '303 Example Road NE', 'Calgary', 'AB', NULL, 'Canada'),
(900004, 900004, '404 Garden Demo Road', 'Cochrane', 'AB', NULL, 'Canada'),
(900005, 900005, '505 Orchard Demo Trail', 'Okotoks', 'AB', NULL, 'Canada'),
(900006, 900006, '606 Bakery Demo Street', 'Calgary', 'AB', NULL, 'Canada');

INSERT INTO buyers (user_id, address_id) VALUES
(900001, 900001), (900002, 900002), (900003, 900003),
(900007, NULL);

-- Admin permission comes from users.role = 'admin' (see app/core/security.py).
-- Like accounts made with POST /api/admin/users, demo_admin also has an admins row
-- and buyer and seller profiles, so it can use buyer and seller pages too.
INSERT INTO admins (id, user_id) VALUES
(900001, 900007);

INSERT INTO sellers (user_id, display_name, address_id) VALUES
(900004, 'Prairie Garden', 900004),
(900005, 'Foothills Orchard', 900005),
(900006, 'Neighbourhood Bakery', 900006),
(900007, 'Market Admin', NULL);

INSERT INTO stores (id, seller_user_id, name, description, address_id) VALUES
(900001, 900004, 'Prairie Garden Stand', 'Surplus vegetables from a fictional community garden.', 900004),
(900002, 900005, 'Foothills Fruit and Preserves', 'Seasonal fruit and small-batch preserves for local pickup.', 900005),
(900003, 900006, 'Neighbourhood Bread Basket', 'Discounted surplus baking to help reduce food waste.', 900006);

INSERT INTO listings (id, store_id, title, description, is_active) VALUES
(900001, 900001, 'Community Garden Harvest', 'Fresh surplus vegetables available for pickup.', TRUE),
(900002, 900002, 'Orchard Surplus', 'Fruit with cosmetic imperfections, suitable for eating and baking.', TRUE),
(900003, 900002, 'Pantry Preserves', 'Sealed jars of fruit preserves and pickles.', TRUE),
(900004, 900003, 'Bakery Surplus', 'Day-old baking at reduced prices.', TRUE),
(900005, 900003, 'Previous Weekend Specials', 'An inactive listing for testing visibility filters.', FALSE);

INSERT INTO products (id, listing_id, name, description, category, price, unit, is_active) VALUES
(900001, 900001, 'Carrots', 'Mixed-size carrots; wash before use.', 'Vegetables', 2.50, 'kg', TRUE),
(900002, 900001, 'Potatoes', 'Surplus potatoes for roasting or soup.', 'Vegetables', 1.80, 'kg', TRUE),
(900003, 900001, 'Kale', 'Freshly picked kale.', 'Vegetables', 2.00, 'bunch', TRUE),
(900004, 900002, 'Apples', 'Cosmetically imperfect apples.', 'Fruit', 3.00, 'kg', TRUE),
(900005, 900002, 'Pears', 'Ripe pears ready to eat.', 'Fruit', 3.50, 'kg', TRUE),
(900006, 900002, 'Plums', 'Sold-out item for stock display testing.', 'Fruit', 4.00, 'kg', TRUE),
(900007, 900003, 'Strawberry Jam', 'Sealed 250 mL jar.', 'Preserves', 5.00, 'jar', TRUE),
(900008, 900003, 'Dill Pickles', 'Sealed 500 mL jar.', 'Preserves', 6.00, 'jar', TRUE),
(900009, 900004, 'Sourdough Loaf', 'Day-old loaf; contains wheat.', 'Bakery', 4.00, 'loaf', TRUE),
(900010, 900004, 'Blueberry Muffins', 'Pack of four; contains wheat, milk and eggs.', 'Bakery', 3.00, 'pack', TRUE),
(900011, 900004, 'Cinnamon Buns', 'Inactive product for visibility testing.', 'Bakery', 4.50, 'pack', FALSE),
(900012, 900005, 'Weekend Rolls', 'Product under an inactive listing.', 'Bakery', 2.50, 'pack', TRUE);

-- Available stock excludes reserved stock, matching reserve_stock() in the backend.
-- The reserved quantities below correspond exactly to order 900002, which has
-- stock_reserved = TRUE, so completing or cancelling it settles this stock.
INSERT INTO inventory (id, product_id, quantity_available, quantity_reserved) VALUES
(900001, 900001, 18.500, 0),
(900002, 900002, 30.000, 0),
(900003, 900003, 12.000, 0),
(900004, 900004, 14.000, 2.000),
(900005, 900005, 8.500, 0),
(900006, 900006, 0, 0),
(900007, 900007, 9.000, 1.000),
(900008, 900008, 10.000, 0),
(900009, 900009, 8.000, 0),
(900010, 900010, 6.000, 0),
(900011, 900011, 4.000, 0),
(900012, 900012, 5.000, 0);

-- Near-best-before bakery items discounted to sell before they go to waste.
INSERT INTO promotions (id, product_id, discount_percent, is_active) VALUES
(900001, 900009, 30.00, TRUE),
(900002, 900010, 25.00, TRUE),
(900003, 900005, 10.00, FALSE);

-- Finalized snapshots only: no 'placed' orders waiting for events that were never published.
-- Each order contains products from its own store, and totals equal its item line totals.
-- stock_reserved is TRUE only for the reserved order, whose stock is held in inventory.
-- Like a real reservation, order 900002 expires one hour after the seed is loaded, if the
-- worker is running and the seller has not completed it.
INSERT INTO orders (id, buyer_user_id, store_id, total_amount, buyer_name, status, status_reason,
                    stock_reserved, reserved_at, reservation_expires_at) VALUES
(900001, 900001, 900001, 8.25, 'Alex Demo', 'completed', NULL, FALSE, NULL, NULL),
(900002, 900002, 900002, 11.00, 'Jordan Demo', 'reserved', NULL, TRUE,
 UTC_TIMESTAMP(), DATE_ADD(UTC_TIMESTAMP(), INTERVAL 1 HOUR)),
(900003, 900003, 900003, 7.00, 'Sam Demo', 'cancelled', 'Cancelled by buyer', FALSE, NULL, NULL);

INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, unit) VALUES
(900001, 900001, 'Carrots', 1.500, 2.50, 'kg'),
(900001, 900002, 'Potatoes', 2.500, 1.80, 'kg'),
(900002, 900004, 'Apples', 2.000, 3.00, 'kg'),
(900002, 900007, 'Strawberry Jam', 1.000, 5.00, 'jar'),
(900003, 900009, 'Sourdough Loaf', 1.000, 4.00, 'loaf'),
(900003, 900010, 'Blueberry Muffins', 1.000, 3.00, 'pack');

-- Receipt for the completed order (GET /api/orders/900001/receipt).
INSERT INTO billing (order_id, total_amount) VALUES
(900001, 8.25);

INSERT INTO item_requests (id, buyer_user_id, item_name, description, quantity, unit, max_unit_price, status) VALUES
(900001, 900001, 'Tomatoes', 'Surplus tomatoes for making sauce.', 3.000, 'kg', 4.00, 'open'),
(900002, 900002, 'Bread Rolls', 'Looking for bread rolls for a community meal.', 4.000, 'pack', NULL, 'open'),
(900003, 900003, 'Apples', 'Fruit for a baking project.', 2.000, 'kg', 3.50, 'fulfilled'),
(900004, 900001, 'Pumpkins', 'Request no longer needed.', 2.000, 'each', 5.00, 'cancelled');

-- One review per buyer per store.
INSERT INTO reviews (id, buyer_user_id, store_id, rating, comment) VALUES
(900001, 900001, 900001, 5, 'Great carrots, and good to know they did not go to waste.'),
(900002, 900002, 900002, 4, 'Apples had a few marks but tasted great.'),
(900003, 900003, 900003, 3, NULL);

COMMIT;

-- Optional checks after loading:
-- SELECT u.id, u.username, u.role, a.id IS NOT NULL AS is_admin
-- FROM users u LEFT JOIN admins a ON a.user_id = u.id WHERE u.id BETWEEN 900001 AND 900007;
-- SELECT o.id, o.total_amount, SUM(ROUND(i.quantity * i.unit_price, 2)) AS calculated_total
-- FROM orders o JOIN order_items i ON i.order_id = o.id
-- WHERE o.id BETWEEN 900001 AND 900003 GROUP BY o.id, o.total_amount;
