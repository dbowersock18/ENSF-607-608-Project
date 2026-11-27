-- Development and demo data for MySQL 8: realistic Alberta farms, bakeries and buyers.
-- To reset a DEVELOPMENT database, run in order:
--   1. database/drop_all.sql   (deletes every table)
--   2. database/schema.sql
--   3. database/seed.sql       (this file)
-- Command line: mysql --host=<host> --port=<port> --user=<user> -p <database> < database/seed.sql
-- Load it into an empty database: rows use fixed IDs starting at 1, and rows created in
-- the app afterwards continue from the highest ID.
-- Stop on any SQL error and execute ROLLBACK; do not continue to COMMIT.
--
-- Every account uses the password: MarketDemo2026!
--   Buyers:  demo_alex, demo_jordan, demo_sam, priya_s, marcus_l, aisha_k, liam_t, emily_c,
--            noah_b, sofia_m, daniel_w, hannah_g (no saved address), former_buyer (deactivated)
--   Sellers: demo_garden, demo_orchard, demo_bakery, bow_valley_greens, red_deer_roots,
--            strathcona_bakehouse, nose_creek_honey, three_sisters_berries
--   Admin:   demo_admin
-- The Argon2id hash below is compatible with app/core/security.py.
--
-- Dates are relative to the day the file is loaded, so the data never goes stale:
-- best-before dates are a few days ahead (a few products are best before tomorrow, so the
-- worker warns their sellers), and order history covers the previous six weeks.
-- Times use UTC_TIMESTAMP() because the app stores times in UTC.
--
-- Inserting orders here does not publish RabbitMQ events, and notifications and the event
-- log are left empty for the real consumers; place an order in the app to see the flow.
-- backend/tests/integration/test_seed.py loads this file into the test database and checks
-- that it is consistent (order totals, stock, receipts, payments, reviews of completed orders).

START TRANSACTION;

SET @password_hash = '$argon2id$v=19$m=65536,t=3,p=4$s61PY5LwoIA/75wJpTB5gQ$RH4ey5EP45z0HVg+tNuowJzLKvNPiv4U83GzWbEc9+k';

INSERT INTO users (id, username, password_hash, email, role, is_active) VALUES
(1, 'demo_alex', @password_hash, 'demo.alex@example.com', 'buyer', TRUE),
(2, 'demo_jordan', @password_hash, 'demo.jordan@example.com', 'buyer', TRUE),
(3, 'demo_sam', @password_hash, 'demo.sam@example.com', 'buyer', TRUE),
(4, 'priya_s', @password_hash, 'priya.s@example.com', 'buyer', TRUE),
(5, 'marcus_l', @password_hash, 'marcus.l@example.com', 'buyer', TRUE),
(6, 'aisha_k', @password_hash, 'aisha.k@example.com', 'buyer', TRUE),
(7, 'liam_t', @password_hash, 'liam.t@example.com', 'buyer', TRUE),
(8, 'emily_c', @password_hash, 'emily.c@example.com', 'buyer', TRUE),
(9, 'noah_b', @password_hash, 'noah.b@example.com', 'buyer', TRUE),
(10, 'sofia_m', @password_hash, 'sofia.m@example.com', 'buyer', TRUE),
(11, 'daniel_w', @password_hash, 'daniel.w@example.com', 'buyer', TRUE),
(12, 'hannah_g', @password_hash, 'hannah.g@example.com', 'buyer', TRUE),
(13, 'demo_garden', @password_hash, 'demo.garden@example.com', 'seller', TRUE),
(14, 'demo_orchard', @password_hash, 'demo.orchard@example.com', 'seller', TRUE),
(15, 'demo_bakery', @password_hash, 'demo.bakery@example.com', 'seller', TRUE),
(16, 'bow_valley_greens', @password_hash, 'bow.valley.greens@example.com', 'seller', TRUE),
(17, 'red_deer_roots', @password_hash, 'red.deer.roots@example.com', 'seller', TRUE),
(18, 'strathcona_bakehouse', @password_hash, 'strathcona.bakehouse@example.com', 'seller', TRUE),
(19, 'nose_creek_honey', @password_hash, 'nose.creek.honey@example.com', 'seller', TRUE),
(20, 'three_sisters_berries', @password_hash, 'three.sisters.berries@example.com', 'seller', TRUE),
(21, 'demo_admin', @password_hash, 'admin@example.com', 'admin', TRUE),
(22, 'former_buyer', @password_hash, 'former.buyer@example.com', 'buyer', FALSE);

-- Fictional street addresses in real Alberta towns.
INSERT INTO addresses (id, owner_user_id, street, city, province, postal_code, country) VALUES
(1, 1, '214 Kensington Rd NW', 'Calgary', 'AB', 'T2N 3P5', 'Canada'),
(2, 2, '1120 17 Ave SW', 'Calgary', 'AB', 'T2T 0B4', 'Canada'),
(3, 3, '58 Main St N', 'Airdrie', 'AB', 'T4B 0R3', 'Canada'),
(4, 4, '33 Bridgeland Ave NE', 'Calgary', 'AB', 'T2E 2B6', 'Canada'),
(5, 5, '15 River Heights Dr', 'Cochrane', 'AB', 'T4C 0N8', 'Canada'),
(6, 6, '71 Elizabeth St', 'Okotoks', 'AB', 'T1S 1B2', 'Canada'),
(7, 7, '4920 Ross St', 'Red Deer', 'AB', 'T4N 1X9', 'Canada'),
(8, 8, '10340 Whyte Ave NW', 'Edmonton', 'AB', 'T6E 1Z9', 'Canada'),
(9, 9, '905 Edmonton Trail NE', 'Calgary', 'AB', 'T2E 3K1', 'Canada'),
(10, 10, '702 Bow Valley Trail', 'Canmore', 'AB', 'T1W 1N6', 'Canada'),
(11, 11, '48 Inglewood Pl SE', 'Calgary', 'AB', 'T2G 1B5', 'Canada'),
(12, 13, '262 Griffin Rd W', 'Cochrane', 'AB', 'T4C 2B8', 'Canada'),
(13, 14, '48 Southridge Dr', 'Okotoks', 'AB', 'T1S 2N3', 'Canada'),
(14, 15, '1414 9 Ave SE', 'Calgary', 'AB', 'T2G 0T3', 'Canada'),
(15, 16, '6220 Bowness Rd NW', 'Calgary', 'AB', 'T3B 0E1', 'Canada'),
(16, 17, '37534 Range Rd 272', 'Red Deer', 'AB', 'T4E 1A1', 'Canada'),
(17, 18, '8210 104 St NW', 'Edmonton', 'AB', 'T6E 4E6', 'Canada'),
(18, 19, '301 Veterans Blvd NE', 'Airdrie', 'AB', 'T4B 3C3', 'Canada'),
(19, 20, '1702 3 Ave', 'Canmore', 'AB', 'T1W 2H8', 'Canada'),
(20, 15, '803 1 St SW', 'Calgary', 'AB', 'T2P 1N2', 'Canada');

INSERT INTO buyers (user_id, address_id) VALUES
(1, 1),
(2, 2),
(3, 3),
(4, 4),
(5, 5),
(6, 6),
(7, 7),
(8, 8),
(9, 9),
(10, 10),
(11, 11),
(12, NULL),
(21, NULL),
(22, NULL);

-- Like accounts made with POST /api/admin/users, demo_admin also has buyer and seller
-- profiles; admin permission comes from users.role = 'admin'.
INSERT INTO sellers (user_id, display_name, address_id) VALUES
(13, 'Prairie Garden', 12),
(14, 'Foothills Orchard', 13),
(15, 'Neighbourhood Bakery', 14),
(16, 'Bow Valley Greenhouse', 15),
(17, 'Red Deer River Farm', 16),
(18, 'Old Strathcona Bakehouse', 17),
(19, 'Nose Creek Honey Co.', 18),
(20, 'Three Sisters Berry Farm', 19),
(21, 'Market Admin', NULL);

INSERT INTO admins (id, user_id) VALUES
(1, 21);

-- Store 9 is closed (inactive): its products must not appear in the marketplace.
INSERT INTO stores (id, seller_user_id, name, description, address_id, is_active) VALUES
(1, 13, 'Prairie Garden Stand', 'Vegetables from a family market garden west of Cochrane. Surplus and cosmetically imperfect produce at lower prices.', 12, TRUE),
(2, 14, 'Foothills Fruit and Preserves', 'Orchard fruit and small-batch preserves from the foothills south of Calgary.', 13, TRUE),
(3, 15, 'Neighbourhood Bread Basket', 'Day-old bread and baking from an Inglewood bakery, sold before it goes to waste.', 14, TRUE),
(4, 16, 'Bow Valley Greenhouse', 'Year-round greenhouse tomatoes, cucumbers, peppers and greens in northwest Calgary.', 15, TRUE),
(5, 17, 'Red Deer River Farm', 'Potatoes, root vegetables and squash grown along the Red Deer River.', 16, TRUE),
(6, 18, 'Old Strathcona Bakehouse', 'Sourdough and pastries baked daily in Edmonton; yesterday''s bake at half price.', 17, TRUE),
(7, 19, 'Nose Creek Honey Co.', 'Raw honey, jams and pickles made in Airdrie.', 18, TRUE),
(8, 20, 'Three Sisters Berry Farm', 'U-pick and pre-picked berries near Canmore; soft fruit sold quickly at a discount.', 19, TRUE),
(9, 15, 'Bread Basket Downtown', 'Closed location kept for order history.', 20, FALSE);

INSERT INTO listings (id, store_id, title, description, is_active) VALUES
(1, 1, 'This week''s harvest', 'Freshly picked vegetables from the garden.', TRUE),
(2, 1, 'Seconds and surplus', 'Odd-shaped and oversized vegetables at a lower price; just as good cooked.', TRUE),
(3, 2, 'Orchard fruit', 'Apples, pears and plums from the orchard.', TRUE),
(4, 2, 'Pantry preserves', 'Sealed jars made from our own fruit.', TRUE),
(5, 3, 'Yesterday''s bread', 'Loaves baked yesterday, still great for toast and sandwiches.', TRUE),
(6, 3, 'Pastry case', 'Muffins, scones and buns from the morning bake.', TRUE),
(7, 4, 'Greenhouse produce', 'Tomatoes, cucumbers and peppers picked this morning.', TRUE),
(8, 4, 'Salad greens', 'Lettuce, spinach and herbs.', TRUE),
(9, 5, 'Root cellar', 'Storage potatoes, carrots, beets and onions.', TRUE),
(10, 5, 'Squash and pumpkins', 'Fall squash that keeps for weeks.', TRUE),
(11, 6, 'Sourdough', 'Naturally leavened loaves from yesterday''s bake.', TRUE),
(12, 6, 'Pastries', 'Croissants and danishes, best eaten today.', TRUE),
(13, 7, 'Honey and jams', 'Raw honey and berry jams.', TRUE),
(14, 7, 'Pickles', 'Dill pickles and pickled beets.', TRUE),
(15, 8, 'Fresh berries', 'Picked yesterday; berries are soft and sell fast.', TRUE),
(16, 3, 'Holiday baking', 'Seasonal baking from last month (no longer offered).', FALSE),
(17, 9, 'Downtown day-old', 'Listing from the closed downtown store.', TRUE);

-- Best-before dates are days from today. Preserves have none. Products 51-53 are hidden
-- from buyers: past best-before, in an inactive listing, and at a closed store.
-- Product 10 (Plums) is sold out; product 20 (Cinnamon Buns) is inactive.
INSERT INTO products (id, listing_id, name, description, category, price, unit, best_before, is_active) VALUES
(1, 1, 'Carrots', 'Bunched carrots with tops; wash before use.', 'Vegetables', 2.50, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 9 DAY), TRUE),
(2, 1, 'Kale', 'Curly kale, picked this week.', 'Vegetables', 2.00, 'bunch', DATE_ADD(UTC_DATE(), INTERVAL 4 DAY), TRUE),
(3, 1, 'Green Beans', 'Tender bush beans.', 'Vegetables', 4.50, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 3 DAY), TRUE),
(4, 1, 'Zucchini', 'Medium zucchini, good for grilling.', 'Vegetables', 2.25, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 6 DAY), TRUE),
(5, 2, 'Oversized Zucchini', 'Large zucchini for baking or soup.', 'Vegetables', 1.20, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 5 DAY), TRUE),
(6, 2, 'Misshapen Carrots', 'Forked and twisted carrots; peel and cook.', 'Vegetables', 1.40, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 12 DAY), TRUE),
(7, 2, 'Swiss Chard', 'Leaves a little wilted; best cooked today or tomorrow.', 'Vegetables', 1.50, 'bunch', DATE_ADD(UTC_DATE(), INTERVAL 1 DAY), TRUE),
(8, 3, 'Apples', 'Cosmetically imperfect apples; great for eating and baking.', 'Fruit', 3.00, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 14 DAY), TRUE),
(9, 3, 'Pears', 'Ripe pears ready to eat.', 'Fruit', 3.50, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 3 DAY), TRUE),
(10, 3, 'Plums', 'Italian plums.', 'Fruit', 4.00, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 4 DAY), TRUE),
(11, 3, 'Bruised Apples', 'Bruised but sound; ideal for sauce.', 'Fruit', 1.75, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 5 DAY), TRUE),
(12, 4, 'Strawberry Jam', 'Sealed 250 mL jar.', 'Preserves', 6.00, 'jar', NULL, TRUE),
(13, 4, 'Apple Butter', 'Sealed 250 mL jar.', 'Preserves', 6.50, 'jar', NULL, TRUE),
(14, 4, 'Spiced Pear Chutney', 'Sealed 250 mL jar.', 'Preserves', 7.00, 'jar', NULL, TRUE),
(15, 5, 'Sourdough Loaf', 'Baked yesterday; contains wheat.', 'Bakery', 6.00, 'loaf', DATE_ADD(UTC_DATE(), INTERVAL 1 DAY), TRUE),
(16, 5, 'Whole Wheat Sandwich Loaf', 'Sliced; contains wheat.', 'Bakery', 4.50, 'loaf', DATE_ADD(UTC_DATE(), INTERVAL 2 DAY), TRUE),
(17, 5, 'Rye Bread', 'Dark rye; contains wheat and rye.', 'Bakery', 5.50, 'loaf', DATE_ADD(UTC_DATE(), INTERVAL 2 DAY), TRUE),
(18, 6, 'Blueberry Muffins', 'Pack of four; contains wheat, milk and eggs.', 'Bakery', 5.00, 'pack', DATE_ADD(UTC_DATE(), INTERVAL 1 DAY), TRUE),
(19, 6, 'Cheddar Scones', 'Pack of four; contains wheat and milk.', 'Bakery', 5.50, 'pack', DATE_ADD(UTC_DATE(), INTERVAL 2 DAY), TRUE),
(20, 6, 'Cinnamon Buns', 'Pack of four; contains wheat, milk and eggs.', 'Bakery', 6.50, 'pack', DATE_ADD(UTC_DATE(), INTERVAL 1 DAY), FALSE),
(21, 7, 'Tomatoes', 'Vine-ripened greenhouse tomatoes.', 'Vegetables', 4.80, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 6 DAY), TRUE),
(22, 7, 'Cherry Tomatoes', 'Mixed colours, 500 g clamshell.', 'Vegetables', 4.00, 'pack', DATE_ADD(UTC_DATE(), INTERVAL 5 DAY), TRUE),
(23, 7, 'English Cucumbers', 'Long seedless cucumbers.', 'Vegetables', 1.75, 'each', DATE_ADD(UTC_DATE(), INTERVAL 7 DAY), TRUE),
(24, 7, 'Sweet Peppers', 'Red, yellow and orange.', 'Vegetables', 6.50, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 8 DAY), TRUE),
(25, 7, 'Soft Tomatoes', 'Overripe tomatoes, perfect for sauce.', 'Vegetables', 2.00, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 2 DAY), TRUE),
(26, 8, 'Butter Lettuce', 'Living lettuce with roots.', 'Vegetables', 3.25, 'head', DATE_ADD(UTC_DATE(), INTERVAL 4 DAY), TRUE),
(27, 8, 'Baby Spinach', '200 g bag.', 'Vegetables', 3.75, 'bag', DATE_ADD(UTC_DATE(), INTERVAL 3 DAY), TRUE),
(28, 8, 'Fresh Basil', 'Potted basil.', 'Vegetables', 3.00, 'bunch', DATE_ADD(UTC_DATE(), INTERVAL 5 DAY), TRUE),
(29, 9, 'Russet Potatoes', 'Storage potatoes for baking and mashing.', 'Vegetables', 1.60, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 30 DAY), TRUE),
(30, 9, 'Yellow Onions', 'Cured storage onions.', 'Vegetables', 1.90, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 30 DAY), TRUE),
(31, 9, 'Red Beets', 'Topped beets.', 'Vegetables', 2.20, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 21 DAY), TRUE),
(32, 9, 'Parsnips', 'Sweet after the first frost.', 'Vegetables', 3.10, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 18 DAY), TRUE),
(33, 10, 'Butternut Squash', 'Keeps for weeks in a cool place.', 'Vegetables', 2.40, 'kg', DATE_ADD(UTC_DATE(), INTERVAL 35 DAY), TRUE),
(34, 10, 'Pie Pumpkins', 'Small sugar pumpkins.', 'Vegetables', 3.50, 'each', DATE_ADD(UTC_DATE(), INTERVAL 28 DAY), TRUE),
(35, 11, 'Country Sourdough', 'Large loaf from yesterday''s bake.', 'Bakery', 7.50, 'loaf', DATE_ADD(UTC_DATE(), INTERVAL 1 DAY), TRUE),
(36, 11, 'Seeded Sourdough', 'Flax, sunflower and sesame.', 'Bakery', 8.00, 'loaf', DATE_ADD(UTC_DATE(), INTERVAL 2 DAY), TRUE),
(37, 11, 'Baguette', 'Best warmed in the oven.', 'Bakery', 3.50, 'each', DATE_ADD(UTC_DATE(), INTERVAL 1 DAY), TRUE),
(38, 12, 'Butter Croissants', 'Pack of three; contains wheat, milk and eggs.', 'Bakery', 7.50, 'pack', DATE_ADD(UTC_DATE(), INTERVAL 1 DAY), TRUE),
(39, 12, 'Apple Danish', 'Pack of two; contains wheat, milk and eggs.', 'Bakery', 6.00, 'pack', DATE_ADD(UTC_DATE(), INTERVAL 1 DAY), TRUE),
(40, 13, 'Raw Wildflower Honey', '500 g jar.', 'Preserves', 12.00, 'jar', NULL, TRUE),
(41, 13, 'Creamed Honey', '250 g jar.', 'Preserves', 8.50, 'jar', NULL, TRUE),
(42, 13, 'Saskatoon Berry Jam', 'Sealed 250 mL jar.', 'Preserves', 7.00, 'jar', NULL, TRUE),
(43, 13, 'Haskap Jam', 'Sealed 250 mL jar.', 'Preserves', 7.50, 'jar', NULL, TRUE),
(44, 14, 'Dill Pickles', 'Sealed 500 mL jar.', 'Preserves', 6.50, 'jar', NULL, TRUE),
(45, 14, 'Pickled Beets', 'Sealed 500 mL jar.', 'Preserves', 6.00, 'jar', NULL, TRUE),
(46, 15, 'Raspberries', 'Pint; very ripe, eat within a day.', 'Fruit', 6.00, 'pint', DATE_ADD(UTC_DATE(), INTERVAL 1 DAY), TRUE),
(47, 15, 'Saskatoon Berries', 'Pint; great for pies.', 'Fruit', 6.50, 'pint', DATE_ADD(UTC_DATE(), INTERVAL 2 DAY), TRUE),
(48, 15, 'Haskap Berries', 'Half pint.', 'Fruit', 5.50, 'pint', DATE_ADD(UTC_DATE(), INTERVAL 3 DAY), TRUE),
(49, 15, 'Strawberries', 'Day-neutral strawberries, quart.', 'Fruit', 8.00, 'quart', DATE_ADD(UTC_DATE(), INTERVAL 2 DAY), TRUE),
(50, 15, 'Frozen Saskatoons', '1 kg bag, frozen at picking.', 'Fruit', 11.00, 'bag', DATE_ADD(UTC_DATE(), INTERVAL 60 DAY), TRUE),
(51, 5, 'Raisin Bread', 'Past its best-before date; sellers see it flagged.', 'Bakery', 5.00, 'loaf', DATE_SUB(UTC_DATE(), INTERVAL 2 DAY), TRUE),
(52, 16, 'Gingerbread Cookies', 'Product under an inactive listing.', 'Bakery', 4.00, 'pack', DATE_ADD(UTC_DATE(), INTERVAL 10 DAY), TRUE),
(53, 17, 'Downtown Bagels', 'Product at a closed store.', 'Bakery', 4.50, 'pack', DATE_ADD(UTC_DATE(), INTERVAL 3 DAY), TRUE);

-- Available stock excludes reserved stock. The reserved quantities are filled in below
-- from the reserved orders, matching what the inventory consumer would have done.
INSERT INTO inventory (id, product_id, quantity_available, quantity_reserved) VALUES
(1, 1, 18.500, 0),
(2, 2, 11, 0),
(3, 3, 6.000, 0),
(4, 4, 9.000, 0),
(5, 5, 7.500, 0),
(6, 6, 15.000, 0),
(7, 7, 8, 0),
(8, 8, 14.000, 0),
(9, 9, 8.500, 0),
(10, 10, 0, 0),
(11, 11, 10.000, 0),
(12, 12, 12, 0),
(13, 13, 9, 0),
(14, 14, 6, 0),
(15, 15, 8, 0),
(16, 16, 6, 0),
(17, 17, 4, 0),
(18, 18, 7, 0),
(19, 19, 5, 0),
(20, 20, 4, 0),
(21, 21, 20.000, 0),
(22, 22, 15, 0),
(23, 23, 24, 0),
(24, 24, 8.000, 0),
(25, 25, 6.000, 0),
(26, 26, 12, 0),
(27, 27, 10, 0),
(28, 28, 9, 0),
(29, 29, 45.000, 0),
(30, 30, 25.000, 0),
(31, 31, 12.000, 0),
(32, 32, 8.000, 0),
(33, 33, 16.000, 0),
(34, 34, 10, 0),
(35, 35, 10, 0),
(36, 36, 6, 0),
(37, 37, 12, 0),
(38, 38, 6, 0),
(39, 39, 5, 0),
(40, 40, 20, 0),
(41, 41, 14, 0),
(42, 42, 11, 0),
(43, 43, 3, 0),
(44, 44, 10, 0),
(45, 45, 8, 0),
(46, 46, 10, 0),
(47, 47, 12, 0),
(48, 48, 7, 0),
(49, 49, 6, 0),
(50, 50, 9, 0),
(51, 51, 3, 0),
(52, 52, 5, 0),
(53, 53, 6, 0);

-- Discounts on near-date and surplus food. Promotion 10 has ended (inactive).
INSERT INTO promotions (id, product_id, discount_percent, is_active) VALUES
(1, 7, 40.00, TRUE),
(2, 15, 30.00, TRUE),
(3, 18, 25.00, TRUE),
(4, 25, 35.00, TRUE),
(5, 35, 50.00, TRUE),
(6, 37, 50.00, TRUE),
(7, 38, 40.00, TRUE),
(8, 46, 30.00, TRUE),
(9, 11, 15.00, TRUE),
(10, 9, 10.00, FALSE),
(11, 5, 20.00, TRUE);

-- No 'placed' orders: nothing is waiting for events that were never published.
-- Totals are filled in below from the order items. Orders 38-40 are reserved now and
-- expire one hour after loading (if the worker is running), like a real reservation.
INSERT INTO orders (id, buyer_user_id, store_id, total_amount, buyer_name, status, status_reason, stock_reserved, created_at, updated_at, reserved_at, reservation_expires_at) VALUES
(1, 1, 1, 0, 'Alex Morgan', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 987 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 987 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 987 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 986 HOUR)),
(2, 2, 4, 0, 'Jordan Lee', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 939 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 939 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 939 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 938 HOUR)),
(3, 4, 3, 0, 'Priya Sharma', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 891 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 891 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 891 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 890 HOUR)),
(4, 5, 1, 0, 'Marcus Lam', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 843 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 843 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 843 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 842 HOUR)),
(5, 6, 2, 0, 'Aisha Khan', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 819 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 819 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 819 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 818 HOUR)),
(6, 7, 5, 0, 'Liam Tremblay', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 771 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 771 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 771 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 770 HOUR)),
(7, 8, 6, 0, 'Emily Chen', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 723 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 723 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 723 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 722 HOUR)),
(8, 9, 4, 0, 'Noah Bergeron', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 699 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 699 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 699 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 698 HOUR)),
(9, 3, 7, 0, 'Sam Patel', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 651 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 651 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 651 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 650 HOUR)),
(10, 10, 8, 0, 'Sofia Martinez', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 627 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 627 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 627 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 626 HOUR)),
(11, 11, 3, 0, 'Daniel Wright', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 579 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 579 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 579 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 578 HOUR)),
(12, 1, 4, 0, 'Alex Morgan', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 555 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 555 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 555 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 554 HOUR)),
(13, 2, 2, 0, 'Jordan Lee', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 507 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 507 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 507 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 506 HOUR)),
(14, 4, 1, 0, 'Priya Sharma', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 483 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 483 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 483 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 482 HOUR)),
(15, 7, 5, 0, 'Liam Tremblay', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 435 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 435 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 435 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 434 HOUR)),
(16, 8, 6, 0, 'Emily Chen', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 411 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 411 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 411 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 410 HOUR)),
(17, 9, 7, 0, 'Noah Bergeron', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 363 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 363 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 363 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 362 HOUR)),
(18, 5, 4, 0, 'Marcus Lam', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 339 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 339 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 339 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 338 HOUR)),
(19, 6, 2, 0, 'Aisha Khan', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 291 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 291 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 291 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 290 HOUR)),
(20, 11, 4, 0, 'Daniel Wright', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 267 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 267 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 267 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 266 HOUR)),
(21, 3, 3, 0, 'Sam Patel', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 219 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 219 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 219 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 218 HOUR)),
(22, 10, 8, 0, 'Sofia Martinez', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 195 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 195 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 195 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 194 HOUR)),
(23, 1, 5, 0, 'Alex Morgan', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 147 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 147 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 147 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 146 HOUR)),
(24, 2, 1, 0, 'Jordan Lee', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 123 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 123 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 123 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 122 HOUR)),
(25, 9, 3, 0, 'Noah Bergeron', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 99 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 99 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 99 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 98 HOUR)),
(26, 4, 7, 0, 'Priya Sharma', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 75 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 75 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 75 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 74 HOUR)),
(27, 11, 6, 0, 'Daniel Wright', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 51 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 51 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 51 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 50 HOUR)),
(28, 1, 9, 0, 'Alex Morgan', 'completed', NULL, FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 963 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 963 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 963 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 962 HOUR)),
(29, 2, 5, 0, 'Jordan Lee', 'cancelled', 'Cancelled by buyer', FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 603 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 603 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 603 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 602 HOUR)),
(30, 6, 8, 0, 'Aisha Khan', 'cancelled', 'Cancelled by seller', FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 387 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 387 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 387 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 386 HOUR)),
(31, 8, 4, 0, 'Emily Chen', 'cancelled', 'Cancelled by admin', FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 243 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 243 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 243 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 242 HOUR)),
(32, 9, 2, 0, 'Noah Bergeron', 'cancelled', 'Not enough stock', FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 171 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 171 HOUR), NULL, NULL),
(33, 4, 6, 0, 'Priya Sharma', 'expired', 'Reservation expired after one hour', FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 459 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 459 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 459 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 458 HOUR)),
(34, 10, 1, 0, 'Sofia Martinez', 'expired', 'Reservation expired after one hour', FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 315 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 315 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 315 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 314 HOUR)),
(35, 11, 8, 0, 'Daniel Wright', 'expired', 'Reservation expired after one hour', FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 147 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 147 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 147 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 146 HOUR)),
(36, 5, 3, 0, 'Marcus Lam', 'payment-failed', 'Payment declined: Your card was declined', FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 531 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 531 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 531 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 530 HOUR)),
(37, 3, 4, 0, 'Sam Patel', 'payment-failed', 'Payment declined: Insufficient funds', FALSE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 99 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 99 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 99 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 98 HOUR)),
(38, 1, 4, 0, 'Alex Morgan', 'reserved', NULL, TRUE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 0 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 0 HOUR), UTC_TIMESTAMP(), DATE_ADD(UTC_TIMESTAMP(), INTERVAL 1 HOUR)),
(39, 7, 5, 0, 'Liam Tremblay', 'reserved', NULL, TRUE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 0 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 0 HOUR), UTC_TIMESTAMP(), DATE_ADD(UTC_TIMESTAMP(), INTERVAL 1 HOUR)),
(40, 2, 3, 0, 'Jordan Lee', 'reserved', NULL, TRUE, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 0 HOUR), DATE_SUB(UTC_TIMESTAMP(), INTERVAL 0 HOUR), UTC_TIMESTAMP(), DATE_ADD(UTC_TIMESTAMP(), INTERVAL 1 HOUR));

-- Unit prices are the price paid: orders from the last two days include today's
-- promotions; older orders were placed at the regular price.
INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, unit) VALUES
(1, 1, 'Carrots', 2.000, 2.50, 'kg'),
(1, 2, 'Kale', 1, 2.00, 'bunch'),
(2, 21, 'Tomatoes', 1.500, 4.80, 'kg'),
(2, 23, 'English Cucumbers', 2, 1.75, 'each'),
(3, 16, 'Whole Wheat Sandwich Loaf', 1, 4.50, 'loaf'),
(3, 19, 'Cheddar Scones', 1, 5.50, 'pack'),
(4, 4, 'Zucchini', 1.500, 2.25, 'kg'),
(4, 3, 'Green Beans', 0.500, 4.50, 'kg'),
(5, 8, 'Apples', 3.000, 3.00, 'kg'),
(5, 12, 'Strawberry Jam', 2, 6.00, 'jar'),
(6, 29, 'Russet Potatoes', 5.000, 1.60, 'kg'),
(6, 30, 'Yellow Onions', 2.000, 1.90, 'kg'),
(6, 31, 'Red Beets', 1.000, 2.20, 'kg'),
(7, 36, 'Seeded Sourdough', 1, 8.00, 'loaf'),
(7, 39, 'Apple Danish', 1, 6.00, 'pack'),
(8, 26, 'Butter Lettuce', 2, 3.25, 'head'),
(8, 27, 'Baby Spinach', 1, 3.75, 'bag'),
(8, 28, 'Fresh Basil', 1, 3.00, 'bunch'),
(9, 40, 'Raw Wildflower Honey', 1, 12.00, 'jar'),
(9, 42, 'Saskatoon Berry Jam', 1, 7.00, 'jar'),
(10, 47, 'Saskatoon Berries', 2, 6.50, 'pint'),
(10, 50, 'Frozen Saskatoons', 1, 11.00, 'bag'),
(11, 17, 'Rye Bread', 1, 5.50, 'loaf'),
(11, 18, 'Blueberry Muffins', 1, 5.00, 'pack'),
(12, 22, 'Cherry Tomatoes', 2, 4.00, 'pack'),
(12, 24, 'Sweet Peppers', 0.750, 6.50, 'kg'),
(13, 9, 'Pears', 1.500, 3.50, 'kg'),
(13, 13, 'Apple Butter', 1, 6.50, 'jar'),
(14, 6, 'Misshapen Carrots', 3.000, 1.40, 'kg'),
(14, 2, 'Kale', 2, 2.00, 'bunch'),
(15, 33, 'Butternut Squash', 2.500, 2.40, 'kg'),
(15, 34, 'Pie Pumpkins', 1, 3.50, 'each'),
(16, 35, 'Country Sourdough', 2, 7.50, 'loaf'),
(16, 38, 'Butter Croissants', 1, 7.50, 'pack'),
(17, 44, 'Dill Pickles', 2, 6.50, 'jar'),
(17, 41, 'Creamed Honey', 1, 8.50, 'jar'),
(18, 21, 'Tomatoes', 2.000, 4.80, 'kg'),
(18, 23, 'English Cucumbers', 3, 1.75, 'each'),
(19, 11, 'Bruised Apples', 2.000, 1.75, 'kg'),
(19, 14, 'Spiced Pear Chutney', 1, 7.00, 'jar'),
(20, 27, 'Baby Spinach', 2, 3.75, 'bag'),
(20, 26, 'Butter Lettuce', 1, 3.25, 'head'),
(21, 15, 'Sourdough Loaf', 1, 6.00, 'loaf'),
(21, 18, 'Blueberry Muffins', 1, 5.00, 'pack'),
(22, 48, 'Haskap Berries', 2, 5.50, 'pint'),
(22, 49, 'Strawberries', 1, 8.00, 'quart'),
(23, 32, 'Parsnips', 1.000, 3.10, 'kg'),
(23, 29, 'Russet Potatoes', 3.000, 1.60, 'kg'),
(24, 1, 'Carrots', 1.500, 2.50, 'kg'),
(24, 4, 'Zucchini', 1.000, 2.25, 'kg'),
(25, 16, 'Whole Wheat Sandwich Loaf', 1, 4.50, 'loaf'),
(25, 17, 'Rye Bread', 1, 5.50, 'loaf'),
(26, 43, 'Haskap Jam', 1, 7.50, 'jar'),
(26, 45, 'Pickled Beets', 1, 6.00, 'jar'),
(27, 37, 'Baguette', 2, 1.75, 'each'),
(27, 35, 'Country Sourdough', 1, 3.75, 'loaf'),
(28, 53, 'Downtown Bagels', 2, 4.50, 'pack'),
(29, 29, 'Russet Potatoes', 4.000, 1.60, 'kg'),
(30, 46, 'Raspberries', 2, 6.00, 'pint'),
(31, 24, 'Sweet Peppers', 1.000, 6.50, 'kg'),
(32, 10, 'Plums', 3.000, 4.00, 'kg'),
(33, 38, 'Butter Croissants', 2, 7.50, 'pack'),
(34, 7, 'Swiss Chard', 2, 1.50, 'bunch'),
(35, 46, 'Raspberries', 1, 6.00, 'pint'),
(36, 15, 'Sourdough Loaf', 2, 6.00, 'loaf'),
(37, 21, 'Tomatoes', 1.000, 4.80, 'kg'),
(38, 22, 'Cherry Tomatoes', 1, 4.00, 'pack'),
(38, 26, 'Butter Lettuce', 1, 3.25, 'head'),
(39, 31, 'Red Beets', 2.000, 2.20, 'kg'),
(40, 18, 'Blueberry Muffins', 1, 3.75, 'pack'),
(40, 15, 'Sourdough Loaf', 1, 4.20, 'loaf');

-- Each order total is the sum of its line totals, rounded like the app (ROUND_HALF_UP).
UPDATE orders o
JOIN (
    SELECT order_id, SUM(ROUND(quantity * unit_price, 2)) AS total
    FROM order_items
    GROUP BY order_id
) t ON t.order_id = o.id
SET o.total_amount = t.total,
    o.updated_at = o.updated_at;

-- Stock held by the reserved orders.
UPDATE inventory i
JOIN (
    SELECT oi.product_id, SUM(oi.quantity) AS reserved
    FROM order_items oi
    JOIN orders o ON o.id = oi.order_id
    WHERE o.status = 'reserved'
    GROUP BY oi.product_id
) r ON r.product_id = i.product_id
SET i.quantity_reserved = r.reserved;

-- One receipt per completed order, at the order total.
INSERT INTO billing (order_id, total_amount, issued_at)
SELECT o.id, o.total_amount, b.issued_at
FROM orders o
JOIN (
SELECT 1 AS order_id, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 985 HOUR) AS issued_at
    UNION ALL SELECT 2, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 937 HOUR)
    UNION ALL SELECT 3, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 889 HOUR)
    UNION ALL SELECT 4, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 841 HOUR)
    UNION ALL SELECT 5, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 817 HOUR)
    UNION ALL SELECT 6, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 769 HOUR)
    UNION ALL SELECT 7, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 721 HOUR)
    UNION ALL SELECT 8, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 697 HOUR)
    UNION ALL SELECT 9, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 649 HOUR)
    UNION ALL SELECT 10, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 625 HOUR)
    UNION ALL SELECT 11, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 577 HOUR)
    UNION ALL SELECT 12, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 553 HOUR)
    UNION ALL SELECT 13, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 505 HOUR)
    UNION ALL SELECT 14, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 481 HOUR)
    UNION ALL SELECT 15, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 433 HOUR)
    UNION ALL SELECT 16, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 409 HOUR)
    UNION ALL SELECT 17, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 361 HOUR)
    UNION ALL SELECT 18, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 337 HOUR)
    UNION ALL SELECT 19, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 289 HOUR)
    UNION ALL SELECT 20, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 265 HOUR)
    UNION ALL SELECT 21, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 217 HOUR)
    UNION ALL SELECT 22, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 193 HOUR)
    UNION ALL SELECT 23, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 145 HOUR)
    UNION ALL SELECT 24, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 121 HOUR)
    UNION ALL SELECT 25, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 97 HOUR)
    UNION ALL SELECT 26, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 73 HOUR)
    UNION ALL SELECT 27, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 49 HOUR)
    UNION ALL SELECT 28, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 961 HOUR)
) b ON b.order_id = o.id;

-- How each order was paid. Card payments were charged through the mock gateway: test
-- cards ending 4242 (Visa) and 4444 (Mastercard) were approved; 0002 and 9995 were
-- declined. Paid card orders that were cancelled or expired were refunded.
INSERT INTO payments (order_id, method, status, card_brand, card_last4, gateway_token, failure_reason, created_at) VALUES
(1, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 987 HOUR)),
(2, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0002', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 939 HOUR)),
(3, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0003', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 891 HOUR)),
(4, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 843 HOUR)),
(5, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0005', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 819 HOUR)),
(6, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 771 HOUR)),
(7, 'card', 'paid', 'Mastercard', '4444', 'tok_ok_seed0007', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 723 HOUR)),
(8, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0008', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 699 HOUR)),
(9, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0009', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 651 HOUR)),
(10, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0010', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 627 HOUR)),
(11, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 579 HOUR)),
(12, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0012', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 555 HOUR)),
(13, 'card', 'paid', 'Mastercard', '4444', 'tok_ok_seed0013', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 507 HOUR)),
(14, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 483 HOUR)),
(15, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0015', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 435 HOUR)),
(16, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0016', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 411 HOUR)),
(17, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 363 HOUR)),
(18, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0018', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 339 HOUR)),
(19, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0019', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 291 HOUR)),
(20, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0020', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 267 HOUR)),
(21, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 219 HOUR)),
(22, 'card', 'paid', 'Mastercard', '4444', 'tok_ok_seed0022', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 195 HOUR)),
(23, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0023', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 147 HOUR)),
(24, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0024', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 123 HOUR)),
(25, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0025', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 99 HOUR)),
(26, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 75 HOUR)),
(27, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0027', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 51 HOUR)),
(28, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 963 HOUR)),
(29, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 603 HOUR)),
(30, 'card', 'refunded', 'Visa', '4242', 'tok_ok_seed0030', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 387 HOUR)),
(31, 'card', 'refunded', 'Visa', '4242', 'tok_ok_seed0031', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 243 HOUR)),
(32, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 171 HOUR)),
(33, 'card', 'refunded', 'Visa', '4242', 'tok_ok_seed0033', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 459 HOUR)),
(34, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 315 HOUR)),
(35, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 147 HOUR)),
(36, 'card', 'declined', 'Visa', '0002', 'tok_declined_seed0036', 'Your card was declined', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 531 HOUR)),
(37, 'card', 'declined', 'Visa', '9995', 'tok_insufficient_seed0037', 'Insufficient funds', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 99 HOUR)),
(38, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0038', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 0 HOUR)),
(39, 'pickup', 'pay_at_pickup', NULL, NULL, NULL, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 0 HOUR)),
(40, 'card', 'paid', 'Visa', '4242', 'tok_ok_seed0040', NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 0 HOUR));

-- Pickup details copied from the store when each order was placed, as the app does.
INSERT INTO deliveries (order_id, pickup_store_name, pickup_address, picked_up_at)
SELECT d.order_id, s.name,
       CONCAT_WS(', ', a.street, a.city, CONCAT_WS(' ', a.province, NULLIF(a.postal_code, '')), a.country),
       d.picked_up_at
FROM (
SELECT 1 AS order_id, 1 AS store_id, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 985 HOUR) AS picked_up_at
    UNION ALL SELECT 2, 4, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 937 HOUR)
    UNION ALL SELECT 3, 3, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 889 HOUR)
    UNION ALL SELECT 4, 1, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 841 HOUR)
    UNION ALL SELECT 5, 2, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 817 HOUR)
    UNION ALL SELECT 6, 5, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 769 HOUR)
    UNION ALL SELECT 7, 6, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 721 HOUR)
    UNION ALL SELECT 8, 4, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 697 HOUR)
    UNION ALL SELECT 9, 7, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 649 HOUR)
    UNION ALL SELECT 10, 8, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 625 HOUR)
    UNION ALL SELECT 11, 3, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 577 HOUR)
    UNION ALL SELECT 12, 4, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 553 HOUR)
    UNION ALL SELECT 13, 2, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 505 HOUR)
    UNION ALL SELECT 14, 1, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 481 HOUR)
    UNION ALL SELECT 15, 5, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 433 HOUR)
    UNION ALL SELECT 16, 6, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 409 HOUR)
    UNION ALL SELECT 17, 7, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 361 HOUR)
    UNION ALL SELECT 18, 4, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 337 HOUR)
    UNION ALL SELECT 19, 2, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 289 HOUR)
    UNION ALL SELECT 20, 4, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 265 HOUR)
    UNION ALL SELECT 21, 3, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 217 HOUR)
    UNION ALL SELECT 22, 8, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 193 HOUR)
    UNION ALL SELECT 23, 5, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 145 HOUR)
    UNION ALL SELECT 24, 1, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 121 HOUR)
    UNION ALL SELECT 25, 3, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 97 HOUR)
    UNION ALL SELECT 26, 7, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 73 HOUR)
    UNION ALL SELECT 27, 6, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 49 HOUR)
    UNION ALL SELECT 28, 9, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 961 HOUR)
    UNION ALL SELECT 29, 5, NULL
    UNION ALL SELECT 30, 8, NULL
    UNION ALL SELECT 31, 4, NULL
    UNION ALL SELECT 32, 2, NULL
    UNION ALL SELECT 33, 6, NULL
    UNION ALL SELECT 34, 1, NULL
    UNION ALL SELECT 35, 8, NULL
    UNION ALL SELECT 36, 3, NULL
    UNION ALL SELECT 37, 4, NULL
    UNION ALL SELECT 38, 4, NULL
    UNION ALL SELECT 39, 5, NULL
    UNION ALL SELECT 40, 3, NULL
) d
JOIN stores s ON s.id = d.store_id
JOIN addresses a ON a.id = s.address_id;

-- Each review is for one completed order (one review per order). Its buyer and store are
-- the order's; buyers 7 and 8 reviewed two orders from the same store.
INSERT INTO reviews (id, order_id, rating, comment, created_at) VALUES
(1, 1, 5, 'Carrots were sweet and the stand was easy to find. Love that this produce would otherwise go to waste.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 960 HOUR)),
(2, 2, 5, 'The greenhouse tomatoes taste like summer, even in November.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 912 HOUR)),
(3, 3, 4, 'Day-old bread was perfect for toast. Pickup was quick.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 864 HOUR)),
(4, 5, 5, 'Imperfect apples, perfect pie.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 792 HOUR)),
(5, 6, 4, 'Great storage potatoes; a few were a bit small.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 744 HOUR)),
(6, 7, 5, 'Best sourdough in Edmonton, and half price the next day.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 696 HOUR)),
(7, 8, 4, 'Lettuce stayed fresh for a week thanks to the roots.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 672 HOUR)),
(8, 9, 5, 'The wildflower honey is fantastic.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 624 HOUR)),
(9, 10, 5, 'Saskatoons made the best pie I''ve had in years.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 600 HOUR)),
(10, 11, 3, 'Muffins were a little dry, but fine for the price.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 552 HOUR)),
(11, 4, 4, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 816 HOUR)),
(12, 18, 5, 'Cucumbers were crisp and the staff were friendly.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 312 HOUR)),
(13, 12, 4, 'Cherry tomatoes were great; peppers a little soft.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 528 HOUR)),
(14, 17, 5, 'Pickles have just the right crunch.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 336 HOUR)),
(15, 14, 4, 'Misshapen carrots are a great deal for soup.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 456 HOUR)),
(16, 24, 5, NULL, DATE_SUB(UTC_TIMESTAMP(), INTERVAL 96 HOUR)),
(17, 15, 5, 'Second order from the farm: the squash kept for weeks.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 408 HOUR)),
(18, 16, 4, 'Croissants were a day old but still flaky.', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 384 HOUR));

INSERT INTO item_requests (id, buyer_user_id, item_name, description, quantity, unit, max_unit_price, status, created_at) VALUES
(1, 1, 'Roma Tomatoes', 'For canning a big batch of sauce.', 10.000, 'kg', 3.50, 'open', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 72 HOUR)),
(2, 2, 'Bread Rolls', 'For a community lunch on Saturday.', 6.000, 'pack', NULL, 'open', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 48 HOUR)),
(3, 4, 'Fresh Dill', 'For pickling.', 4.000, 'bunch', 2.50, 'open', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 24 HOUR)),
(4, 8, 'Rhubarb', 'For a crumble.', 2.000, 'kg', 5.00, 'open', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 120 HOUR)),
(5, 10, 'Blackcurrants', 'Jam making.', 3.000, 'kg', NULL, 'open', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 96 HOUR)),
(6, 11, 'Brussels Sprouts', NULL, 1.500, 'kg', 6.00, 'open', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 48 HOUR)),
(7, 3, 'Apples', 'Baking project at school.', 2.000, 'kg', 3.50, 'fulfilled', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 480 HOUR)),
(8, 6, 'Pumpkins', 'For carving with the kids.', 3.000, 'each', 6.00, 'fulfilled', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 720 HOUR)),
(9, 5, 'Garlic', 'No longer needed.', 0.500, 'kg', NULL, 'cancelled', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 360 HOUR)),
(10, 9, 'Sourdough Starter', 'Happy to pay for a jar of starter.', 1.000, 'jar', 5.00, 'cancelled', DATE_SUB(UTC_TIMESTAMP(), INTERVAL 288 HOUR));

COMMIT;
