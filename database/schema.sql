/*
Create SQL table
*/

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(32) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(254) NULL UNIQUE,
    role VARCHAR(10) NOT NULL DEFAULT 'buyer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_users_role
        CHECK (role IN ('buyer', 'seller', 'admin'))
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;


CREATE TABLE IF NOT EXISTS addresses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    owner_user_id INT NOT NULL,
    street VARCHAR(255) NOT NULL,
    city VARCHAR(100) NOT NULL,
    province VARCHAR(20) NOT NULL DEFAULT 'AB',
    postal_code VARCHAR(10) NULL,
    country VARCHAR(20) NOT NULL DEFAULT 'Canada',

    CONSTRAINT fk_addresses_user
        FOREIGN KEY (owner_user_id) REFERENCES users(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;


CREATE TABLE IF NOT EXISTS buyers (
    user_id INT PRIMARY KEY,
    address_id INT NULL,

    CONSTRAINT fk_buyers_user
        FOREIGN KEY (user_id) REFERENCES users(id),

    CONSTRAINT fk_buyers_address
        FOREIGN KEY (address_id) REFERENCES addresses(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;


CREATE TABLE IF NOT EXISTS sellers (
    user_id INT PRIMARY KEY,
    display_name VARCHAR(100) NULL,
    address_id INT NULL,

    CONSTRAINT fk_sellers_user
        FOREIGN KEY (user_id) REFERENCES users(id),

    CONSTRAINT fk_sellers_address
        FOREIGN KEY (address_id) REFERENCES addresses(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Admins table
CREATE TABLE IF NOT EXISTS admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_admins_user
        FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Seller owned storefronts. Different stores may use the same physical location,
-- recorded as separate address rows owned by each seller.
CREATE TABLE IF NOT EXISTS stores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    seller_user_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT NULL,
    address_id INT NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_stores_seller
        FOREIGN KEY (seller_user_id) REFERENCES sellers(user_id),
    CONSTRAINT fk_stores_address
        FOREIGN KEY (address_id) REFERENCES addresses(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Listing table
CREATE TABLE IF NOT EXISTS listings (
    id INT NOT NULL AUTO_INCREMENT,
    -- New listings created through the API must belong to an active store.
    store_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    
    PRIMARY KEY (id),
    CONSTRAINT fk_listings_store FOREIGN KEY (store_id) REFERENCES stores(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Product Table
-- Each product is associated with a specific listing.
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    listing_id INT NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT NULL,
    category VARCHAR(50) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    -- Last day the product may be sold; buyers cannot see or order it after this date.
    best_before DATE NULL,
    -- The best-before date the seller was last warned about (ProductNearBestBefore), so each
    -- date is only warned about once. A new best_before date gets a new warning.
    best_before_alert_for DATE NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_products_listing
        FOREIGN KEY (listing_id) REFERENCES listings(id),
    CONSTRAINT chk_products_category
        CHECK (category IN ('Vegetables', 'Fruit', 'Bakery', 'Preserves')),
    CONSTRAINT chk_products_price
        CHECK (price >= 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Inventory Table
CREATE TABLE IF NOT EXISTS inventory (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL UNIQUE,
    quantity_available DECIMAL(10, 3) NOT NULL DEFAULT 0,
    quantity_reserved DECIMAL(10, 3) NOT NULL DEFAULT 0,
    last_updated DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_inventory_product
        FOREIGN KEY (product_id) REFERENCES products(id),
    CONSTRAINT chk_inventory_available
        CHECK (quantity_available >= 0),
    CONSTRAINT chk_inventory_reserved
        CHECK (quantity_reserved >= 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS shopping_carts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    buyer_user_id INT NOT NULL UNIQUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_shopping_carts_buyer
        FOREIGN KEY (buyer_user_id) REFERENCES buyers(user_id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Each buyer's saved cart is the set of their rows in this table.
CREATE TABLE IF NOT EXISTS shopping_cart_items (
    buyer_user_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity DECIMAL(10, 3) NOT NULL,

    PRIMARY KEY (buyer_user_id, product_id),
    CONSTRAINT fk_cart_items_buyer
        FOREIGN KEY (buyer_user_id) REFERENCES buyers(user_id),
    CONSTRAINT fk_cart_items_cart
        FOREIGN KEY (buyer_user_id) REFERENCES shopping_carts(buyer_user_id),
    CONSTRAINT fk_cart_items_product
        FOREIGN KEY (product_id) REFERENCES products(id),
    CONSTRAINT chk_cart_items_quantity CHECK (quantity > 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- One reusable percentage promotion per product; deactivate it instead of deleting it.
CREATE TABLE IF NOT EXISTS promotions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL UNIQUE,
    discount_percent DECIMAL(5, 2) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_promotions_product
        FOREIGN KEY (product_id) REFERENCES products(id),
    CONSTRAINT chk_promotions_discount
        CHECK (discount_percent > 0 AND discount_percent < 100)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Buyer requests for items that may not yet have a product or listing.
CREATE TABLE IF NOT EXISTS item_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    buyer_user_id INT NOT NULL,
    item_name VARCHAR(200) NOT NULL,
    description TEXT NULL,
    quantity DECIMAL(10, 3) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    max_unit_price DECIMAL(10, 2) NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'open',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_item_requests_buyer
        FOREIGN KEY (buyer_user_id) REFERENCES buyers(user_id),
    CONSTRAINT chk_item_requests_status
        CHECK (status IN ('open', 'fulfilled', 'cancelled')),
    CONSTRAINT chk_item_requests_quantity CHECK (quantity > 0),
    CONSTRAINT chk_item_requests_price CHECK (max_unit_price IS NULL OR max_unit_price > 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Order Table
-- Status changes (see Docs/architecture/event-flow.md):
--   placed -> reserved (inventory consumer: stock was available)
--   placed -> cancelled (inventory consumer: not enough stock, or buyer/seller cancelled)
--   reserved -> completed (seller marks it picked up) or cancelled (buyer/seller cancelled)
--   reserved -> expired (not picked up within one hour; the worker publishes OrderExpired)
--   reserved -> payment-failed (payment consumer: the card was declined; stock is released)
-- stock_reserved is TRUE while the order holds reserved stock in the inventory table.
-- reservation_expires_at is set when stock is reserved: one hour later, in UTC.
CREATE TABLE IF NOT EXISTS orders (
    id INT NOT NULL AUTO_INCREMENT,
    buyer_user_id INT NOT NULL,
    store_id INT NOT NULL,
    total_amount DECIMAL(20, 2) NOT NULL,
    buyer_name VARCHAR(100) NOT NULL,
    status ENUM('placed', 'reserved', 'completed', 'cancelled', 'expired', 'payment-failed') NOT NULL DEFAULT 'placed',
    status_reason VARCHAR(255) NULL,
    stock_reserved BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    reserved_at DATETIME NULL,
    reservation_expires_at DATETIME NULL,

    PRIMARY KEY (id),
    -- The worker looks up overdue reservations every 30 seconds.
    INDEX idx_orders_reservation_expiry (status, reservation_expires_at),
    CONSTRAINT fk_orders_buyer
        FOREIGN KEY (buyer_user_id) REFERENCES buyers(user_id),
    CONSTRAINT fk_orders_store
        FOREIGN KEY (store_id) REFERENCES stores(id),
    CONSTRAINT chk_orders_total
        CHECK (total_amount >= 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Order Items Table
CREATE TABLE IF NOT EXISTS order_items (
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    product_name VARCHAR(200) NOT NULL,
    quantity DECIMAL(10, 3) NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    unit VARCHAR(20) NOT NULL,

    PRIMARY KEY (order_id, product_id),

    CONSTRAINT fk_order_items_order
        FOREIGN KEY (order_id) REFERENCES orders(id),
    CONSTRAINT fk_order_items_product
        FOREIGN KEY (product_id) REFERENCES products(id),
    CONSTRAINT chk_order_items_quantity
        CHECK (quantity > 0),
    CONSTRAINT chk_order_items_price
        CHECK (unit_price >= 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Billing Table
-- One billing record (receipt) per completed order, created when the seller completes it.
CREATE TABLE IF NOT EXISTS billing (
    order_id INT PRIMARY KEY,
    total_amount DECIMAL(20, 2) NOT NULL,
    issued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_billing_order FOREIGN KEY (order_id) REFERENCES orders(id),
    CONSTRAINT chk_billing_total CHECK (total_amount >= 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Payments Table
-- One payment per order. Card payments are charged by the payment consumer through a mock
-- gateway after the stock is reserved (see Docs/architecture/event-flow.md):
--   pending -> paid (PaymentSucceeded) or declined (PaymentFailed)
--   paid -> refunded (the order was cancelled or expired after payment)
--   pending -> cancelled (the order was cancelled before the card was charged)
-- pay_at_pickup: the buyer pays the seller in person; nothing is charged online.
-- Only the card brand and last four digits are kept. The card number and CVC are never stored.
-- gateway_token stands in for the token a real gateway returns for the card.
CREATE TABLE IF NOT EXISTS payments (
    order_id INT NOT NULL,
    method ENUM('card', 'pickup') NOT NULL,
    status ENUM('pending', 'paid', 'declined', 'refunded', 'cancelled', 'pay_at_pickup') NOT NULL,
    card_brand VARCHAR(20) NULL,
    card_last4 CHAR(4) NULL,
    gateway_token VARCHAR(64) NULL,
    failure_reason VARCHAR(255) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (order_id),
    CONSTRAINT fk_payments_order
        FOREIGN KEY (order_id) REFERENCES orders(id),
    CONSTRAINT chk_payments_card
        CHECK (method <> 'card' OR (card_last4 IS NOT NULL AND gateway_token IS NOT NULL))
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Deliveries Table
CREATE TABLE IF NOT EXISTS deliveries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL UNIQUE,
    method VARCHAR(10) NOT NULL DEFAULT 'pickup',
    pickup_store_name VARCHAR(100) NOT NULL,
    pickup_address VARCHAR(512) NOT NULL,
    picked_up_at DATETIME(6) NULL,
    CONSTRAINT fk_deliveries_order
        FOREIGN KEY (order_id) REFERENCES orders(id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Review Table
-- A buyer reviews a completed order: one review per order. The buyer and the store are
-- the order's, so they are read from orders rather than stored again here.
CREATE TABLE IF NOT EXISTS reviews (
    id INT NOT NULL AUTO_INCREMENT,
    order_id INT NOT NULL,
    rating INT NOT NULL,
    comment TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    CONSTRAINT uq_reviews_order UNIQUE (order_id),
    CONSTRAINT fk_reviews_order
        FOREIGN KEY (order_id) REFERENCES orders(id),
    CONSTRAINT chk_reviews_rating CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Notification Table
-- Messages created by the notification consumer for the users an event concerns.
-- (event_id, user_id) is unique, so an event delivered twice notifies each user once.
CREATE TABLE IF NOT EXISTS notifications (
    id INT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    event_id CHAR(36) NOT NULL,
    type VARCHAR(50) NOT NULL,
    title VARCHAR(120) NOT NULL DEFAULT '',
    message VARCHAR(500) NOT NULL,
    -- Frontend page the notification opens, e.g. /buyer for a buyer's orders.
    link VARCHAR(255) NULL,
    severity ENUM('neutral', 'good', 'warning', 'critical') NOT NULL DEFAULT 'neutral',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    CONSTRAINT fk_notifications_user
        FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT uq_notifications_event_user
        UNIQUE (event_id, user_id),
    INDEX idx_notifications_user (user_id, id),
    INDEX idx_notifications_unread (user_id, is_read)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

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

-- Event Log Table
-- Every event that passed through the broker, recorded by the audit consumer.
-- event_id is the primary key, so an event delivered twice is only recorded once.
CREATE TABLE IF NOT EXISTS event_log (
    event_id CHAR(36) NOT NULL,
    name VARCHAR(50) NOT NULL,
    payload JSON NOT NULL,
    occurred_at DATETIME(6) NOT NULL,
    recorded_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),

    PRIMARY KEY (event_id),
    INDEX idx_event_log_occurred_at (occurred_at)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;
