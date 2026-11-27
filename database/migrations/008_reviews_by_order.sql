-- Migration for databases created before reviews were tied to orders (e.g. the shared dev
-- database). New databases get this from schema.sql and do not need this file.
-- Run ONCE against the dev database, then against prod. Requires 007 first.
--
-- Reviews used to belong to a store (one per buyer per store). Now each review belongs to
-- one completed order, and its buyer and store are read from that order.

-- 1. Add the order to each review.
ALTER TABLE reviews ADD COLUMN order_id INT NULL AFTER id;

-- 2. Attach each existing review to the buyer's most recent completed order at that store.
--    (The app only offered reviews from completed orders, and allowed one per store.)
UPDATE reviews r
SET r.order_id = (
    SELECT o.id
    FROM orders o
    WHERE o.buyer_user_id = r.buyer_user_id
      AND o.store_id = r.store_id
      AND o.status = 'completed'
    ORDER BY o.id DESC
    LIMIT 1
);

-- 3. A review with no completed order behind it cannot be kept (the API did not check
--    purchases before). Check how many there are first:
--    SELECT COUNT(*) FROM reviews WHERE order_id IS NULL;
DELETE FROM reviews WHERE order_id IS NULL;

-- 4. Replace the store link with the order link. The foreign keys go first, because the
--    unique (buyer_user_id, store_id) index backs the buyer foreign key.
ALTER TABLE reviews
    DROP FOREIGN KEY fk_reviews_buyer,
    DROP FOREIGN KEY fk_reviews_store;
ALTER TABLE reviews
    DROP INDEX uq_reviews_buyer_store,
    DROP COLUMN buyer_user_id,
    DROP COLUMN store_id,
    MODIFY COLUMN order_id INT NOT NULL,
    ADD CONSTRAINT uq_reviews_order UNIQUE (order_id),
    ADD CONSTRAINT fk_reviews_order FOREIGN KEY (order_id) REFERENCES orders(id);
