/*

*/

-- Listing Table
CREATE TABLE listings (
    id INT NOT NULL AUTO_INCREMENT,
    product VARCHAR(200) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    quantity DECIMAL(10, 3) NOT NULL DEFAULT 0,

    PRIMARY KEY (id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Order Table
-- An order for one listing. The status is updated by event consumers:
-- placed -> reserved (stock was available) or cancelled (not enough stock).
CREATE TABLE orders (
    id INT NOT NULL AUTO_INCREMENT,
    listing_id INT NOT NULL,
    buyer_name VARCHAR(100) NOT NULL,
    quantity DECIMAL(10, 3) NOT NULL,
    status ENUM('placed', 'reserved', 'completed', 'cancelled', 'payment-failed') NOT NULL DEFAULT 'placed',
    status_reason VARCHAR(255) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    CONSTRAINT fk_orders_listing FOREIGN KEY (listing_id) REFERENCES listings (id),
    CONSTRAINT chk_orders_quantity CHECK (quantity > 0)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Notification Table
-- Messages created by the notification consumer, one per relevant event.
CREATE TABLE notifications (
    id INT NOT NULL AUTO_INCREMENT,
    type VARCHAR(50) NOT NULL,
    message VARCHAR(500) NOT NULL,
    severity ENUM('neutral', 'good', 'warning', 'critical') NOT NULL DEFAULT 'neutral',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;

-- Event Log Table
-- Every event that passed through the broker, recorded by the audit consumer.
-- event_id is the primary key, so an event delivered twice is only recorded once.
CREATE TABLE event_log (
    event_id CHAR(36) NOT NULL,
    name VARCHAR(50) NOT NULL,
    payload JSON NOT NULL,
    occurred_at DATETIME(6) NOT NULL,
    recorded_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),

    PRIMARY KEY (event_id),
    INDEX idx_event_log_occurred_at (occurred_at)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;
