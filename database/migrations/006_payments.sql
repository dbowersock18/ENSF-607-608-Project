-- Migration for databases created before mock card payments (e.g. the shared dev database).
-- New databases get this table from schema.sql and do not need this file.
-- Run ONCE against the dev database, then against prod.

-- One payment per order (see the comment in schema.sql).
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

-- Orders placed before this change have no payment row; their receipts show the payment
-- status as "unrecorded".
