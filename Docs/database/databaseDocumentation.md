# Virtual Farmers Market — Database Documentation

> **Purpose:** This document describes the Virtual Farmers Market relational database, including its tables, columns, relationships, constraints, and key design considerations.
>
> **Source of truth:** `database/schema.sql`. If the schema changes, update this document to keep it consistent.

## 1. Database Overview

The database uses **MySQL 8** with the **InnoDB** storage engine and `utf8mb4` character encoding.

The schema contains 23 tables:

| Table | Purpose |
|---|---|
| `users` | Stores account credentials, role, and account status. |
| `addresses` | Stores address details associated with user accounts. |
| `buyers` | Stores buyer-specific profile information. |
| `sellers` | Stores seller-specific profile information. |
| `admins` | Marks which users are administrators. |
| `stores` | Stores seller-owned storefronts. |
| `listings` | Stores storefront listings with a title and description. |
| `products` | Stores products associated with individual listings, including price and unit. |
| `inventory` | Tracks available and reserved quantities for products. |
| `shopping_carts` | One saved cart per buyer (the cart header). |
| `shopping_cart_items` | Stores the products in each buyer's saved cart. |
| `promotions` | Stores a percentage discount for a product. |
| `item_requests` | Stores buyer requests for items that may not yet be available. |
| `orders` | Stores buyer orders associated with a store. |
| `order_items` | Stores the individual products and quantities included in each order. |
| `billing` | Stores the receipt for each completed order. |
| `payments` | Records how each order is paid (mock card payment or pay at pickup). |
| `deliveries` | Stores the pickup location for each order. |
| `reviews` | Stores buyers' ratings and comments for their completed orders. |
| `notifications` | Stores personal notifications for each user. |
| `reports` | Stored report snapshots (defined for future use; reports are currently calculated on request). |
| `report_orders` | Links a stored report to the orders it covers (defined for future use). |
| `event_log` | Stores event records for audit and event-processing traceability. |

### 1.1 Database conventions

- Primary keys are declared using `PRIMARY KEY`.
- Foreign keys define relationships between related tables.
- `AUTO_INCREMENT` generates numeric identifiers for most entities.
- `DATETIME` columns record creation and update timestamps.
- `DECIMAL` is used for monetary values and fractional quantities.
- `order_items`, `shopping_cart_items` and `report_orders` use composite primary keys; `billing`, `payments` and `deliveries` have one row per order.
- Tables use `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`.
- The `event_log` table uses `DATETIME(6)` for microsecond timestamp precision.

## 2. Entity Relationship Diagram (ERD)

The Mermaid ER diagram below can be rendered directly by GitHub in this Markdown file.

```mermaid
erDiagram
    USERS ||--o| BUYERS : "has profile"
    USERS ||--o| SELLERS : "has profile"
    USERS ||--o{ ADDRESSES : "owns"
    USERS ||--o| ADMINS : "is admin"
    USERS ||--o{ NOTIFICATIONS : "receives"

    ADDRESSES o|--o{ BUYERS : "buyer address"
    ADDRESSES o|--o{ SELLERS : "seller address"

    SELLERS ||--o{ STORES : "owns"
    ADDRESSES ||--o| STORES : "store address"

    STORES ||--o{ LISTINGS : "has"
    LISTINGS ||--o{ PRODUCTS : "contains"
    PRODUCTS ||--o| INVENTORY : "has"
    PRODUCTS ||--o| PROMOTIONS : "discounted by"
    BUYERS ||--o| SHOPPING_CARTS : "has"
    SHOPPING_CARTS ||--o{ SHOPPING_CART_ITEMS : "contains"
    PRODUCTS ||--o{ SHOPPING_CART_ITEMS : "in cart"

    BUYERS ||--o{ ITEM_REQUESTS : "creates"
    BUYERS ||--o{ ORDERS : "places"
    STORES ||--o{ ORDERS : "receives"

    ORDERS ||--|{ ORDER_ITEMS : "contains"
    ORDERS ||--o| PAYMENTS : "paid by"
    ORDERS ||--o| BILLING : "receipt"
    ORDERS ||--o| DELIVERIES : "picked up at"
    ORDERS ||--o| REVIEWS : "reviewed in"
    USERS ||--o{ REPORTS : "generates"
    REPORTS ||--o{ REPORT_ORDERS : "covers"
    ORDERS ||--o{ REPORT_ORDERS : "included in"
    PRODUCTS ||--o{ ORDER_ITEMS : "included in"

    USERS {
        INT id PK
        VARCHAR username UK
        VARCHAR password_hash
        VARCHAR email UK
        VARCHAR role
        BOOLEAN is_active
        DATETIME created_at
    }

    ADDRESSES {
        INT id PK
        INT owner_user_id FK
        VARCHAR street
        VARCHAR city
        VARCHAR province
        VARCHAR postal_code
        VARCHAR country
    }

    BUYERS {
        INT user_id PK, FK
        INT address_id FK
    }

    SELLERS {
        INT user_id PK, FK
        VARCHAR display_name
        INT address_id FK
    }

    STORES {
        INT id PK
        INT seller_user_id FK
        VARCHAR name
        TEXT description
        INT address_id FK, UK
        BOOLEAN is_active
        DATETIME created_at
    }

    LISTINGS {
        INT id PK
        INT store_id FK
        VARCHAR title
        TEXT description
        BOOLEAN is_active
        DATETIME created_at
    }

    PRODUCTS {
        INT id PK
        INT listing_id FK
        VARCHAR name
        TEXT description
        VARCHAR category
        DECIMAL price
        VARCHAR unit
        DATE best_before
        DATE best_before_alert_for
        BOOLEAN is_active
        DATETIME created_at
    }

    INVENTORY {
        INT id PK
        INT product_id FK, UK
        DECIMAL quantity_available
        DECIMAL quantity_reserved
        DATETIME last_updated
    }

    ITEM_REQUESTS {
        INT id PK
        INT buyer_user_id FK
        VARCHAR item_name
        TEXT description
        DECIMAL quantity
        VARCHAR unit
        DECIMAL max_unit_price
        VARCHAR status
        DATETIME created_at
        DATETIME updated_at
    }

    ORDERS {
        INT id PK
        INT buyer_user_id FK
        INT store_id FK
        DECIMAL total_amount
        VARCHAR buyer_name
        ENUM status
        VARCHAR status_reason
        BOOLEAN stock_reserved
        DATETIME created_at
        DATETIME updated_at
        DATETIME reserved_at
        DATETIME reservation_expires_at
    }

    PAYMENTS {
        INT order_id PK, FK
        ENUM method
        ENUM status
        VARCHAR card_brand
        CHAR card_last4
        VARCHAR gateway_token
        VARCHAR failure_reason
        DATETIME created_at
        DATETIME updated_at
    }

    ORDER_ITEMS {
        INT order_id PK, FK
        INT product_id PK, FK
        VARCHAR product_name
        DECIMAL quantity
        DECIMAL unit_price
        VARCHAR unit
    }

    NOTIFICATIONS {
        INT id PK
        INT user_id FK
        CHAR event_id
        VARCHAR type
        VARCHAR title
        VARCHAR message
        VARCHAR link
        ENUM severity
        BOOLEAN is_read
        DATETIME created_at
    }

    ADMINS {
        INT id PK
        INT user_id FK, UK
        DATETIME created_at
    }

    SHOPPING_CARTS {
        INT id PK
        INT buyer_user_id FK, UK
        DATETIME created_at
    }

    SHOPPING_CART_ITEMS {
        INT buyer_user_id PK, FK
        INT product_id PK, FK
        DECIMAL quantity
    }

    PROMOTIONS {
        INT id PK
        INT product_id FK, UK
        DECIMAL discount_percent
        BOOLEAN is_active
        DATETIME created_at
    }

    BILLING {
        INT order_id PK, FK
        DECIMAL total_amount
        DATETIME issued_at
    }

    DELIVERIES {
        INT id PK
        INT order_id FK, UK
        VARCHAR method
        VARCHAR pickup_store_name
        VARCHAR pickup_address
        DATETIME picked_up_at
    }

    REVIEWS {
        INT id PK
        INT order_id FK, UK
        INT rating
        TEXT comment
        DATETIME created_at
        DATETIME updated_at
    }

    REPORTS {
        INT id PK
        VARCHAR report_type
        INT generated_by_user_id FK
        DATETIME generated_at
        JSON report_data
    }

    REPORT_ORDERS {
        INT report_id PK, FK
        INT order_id PK, FK
    }

    EVENT_LOG {
        CHAR event_id PK
        VARCHAR name
        JSON payload
        DATETIME occurred_at
        DATETIME recorded_at
    }
```

**ERD notes**

- `users` is the parent account table. A user may have a buyer profile, a seller profile, an admin row, or none; the database does not enforce that the role and profile rows always match. (Admin accounts are created with buyer, seller and admin rows.)
- A seller can own multiple stores.
- Each listing belongs to one store and can contain multiple products.
- Each product belongs to one listing and stores its name, category, price, and unit.
- Each product can have at most one inventory record. Inventory tracks available and reserved quantities separately.
- A buyer can create multiple item requests and place multiple orders.
- Each order belongs to one buyer and one store.
- An order contains one or more order items. Each order item references a product.
- `order_items` uses a composite primary key (`order_id`, `product_id`), preventing the same product from appearing more than once in an order.
- Each order has at most one receipt (`billing`, created when it is completed), one payment and one pickup record (`deliveries`).
- Each completed order can have one review. The reviewer and the reviewed store are the order's buyer and store, so a buyer who ordered twice from a store can review both orders.
- A buyer has at most one saved cart (`shopping_carts`); its products are the buyer's `shopping_cart_items` rows.
- `reports` and `report_orders` model stored report snapshots. The current app calculates reports on request and does not write to them yet.
- Each notification belongs to one user. `event_log` has no foreign keys; it records events, not entities.

## 3. Table Definitions and Data Dictionary

This section describes the columns in each table. `PK` means primary key, `FK` means foreign key, and `UK` means unique key.

### 3.1 `users`

**Purpose:** Stores the common account information for buyers, sellers and admins.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique user identifier. |
| `username` | `VARCHAR(32)` | No | UNIQUE | User's username. |
| `password_hash` | `VARCHAR(255)` | No | — | Hashed password; the plaintext password should not be stored. |
| `email` | `VARCHAR(254)` | Yes | UNIQUE | User's email address. |
| `role` | `VARCHAR(10)` | No | DEFAULT `'buyer'` | Account role: `buyer`, `seller` or `admin`. |
| `is_active` | `BOOLEAN` | No | DEFAULT `TRUE` | Indicates whether the account is active. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the account was created. |

**Constraint:** `chk_users_role` restricts `role` to `buyer`, `seller` or `admin`. Public registration only creates buyers and sellers; admins are created by another admin.

### 3.2 `addresses`

**Purpose:** Stores address information associated with a user.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique address identifier. |
| `owner_user_id` | `INT` | No | FK → `users.id` | User who owns the address record. |
| `street` | `VARCHAR(255)` | No | — | Street address. |
| `city` | `VARCHAR(100)` | No | — | City. |
| `province` | `VARCHAR(20)` | No | DEFAULT `'AB'` | Province or region. |
| `postal_code` | `VARCHAR(10)` | Yes | — | Postal code. |
| `country` | `VARCHAR(20)` | No | DEFAULT `'Canada'` | Country. |

### 3.3 `buyers`

**Purpose:** Stores buyer-specific profile information. The buyer's `user_id` is both the primary key and a foreign key to `users`.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `user_id` | `INT` | No | PK, FK → `users.id` | User account associated with this buyer profile. |
| `address_id` | `INT` | Yes | FK → `addresses.id` | Optional address associated with the buyer. |

### 3.4 `sellers`

**Purpose:** Stores seller-specific profile information. The seller's `user_id` is both the primary key and a foreign key to `users`.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `user_id` | `INT` | No | PK, FK → `users.id` | User account associated with this seller profile. |
| `display_name` | `VARCHAR(100)` | Yes | — | Seller's display name. |
| `address_id` | `INT` | Yes | FK → `addresses.id` | Optional address associated with the seller. |

### 3.5 `stores`

**Purpose:** Stores seller-owned storefront information. Each store references one seller and one address record.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique store identifier. |
| `seller_user_id` | `INT` | No | FK → `sellers.user_id` | Seller who owns the store. |
| `name` | `VARCHAR(100)` | No | — | Store name. |
| `description` | `TEXT` | Yes | — | Optional store description. |
| `address_id` | `INT` | No | FK → `addresses.id`, UNIQUE | Address record used by the store. |
| `is_active` | `BOOLEAN` | No | DEFAULT `TRUE` | Indicates whether the store is active. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the store was created. |

**Design note:** `address_id` is unique, so one address record cannot be assigned to multiple stores. Different address records can still describe the same physical location.

### 3.6 `listings`

**Purpose:** Stores storefront listing information. A listing belongs to one store and can contain multiple products.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique listing identifier. |
| `store_id` | `INT` | No | FK → `stores.id` | Store associated with the listing. |
| `title` | `VARCHAR(200)` | No | — | Listing title. |
| `description` | `TEXT` | Yes | — | Optional listing description. |
| `is_active` | `BOOLEAN` | No | DEFAULT `TRUE` | Indicates whether the listing is active. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the listing was created. |

**Design notes:**
- Every listing must reference an existing store.
- The listing stores general information about the offer rather than individual product prices or quantities.
- Product details and inventory are maintained in separate tables.
- The schema does not enforce that the referenced store is active; this should be checked by the application when creating listings.

### 3.7 `products`

**Purpose:** Stores products associated with a listing. Each product belongs to one listing and contains its own price and unit information.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique product identifier. |
| `listing_id` | `INT` | No | FK → `listings.id` | Listing associated with the product. |
| `name` | `VARCHAR(200)` | No | — | Product name. |
| `description` | `TEXT` | Yes | — | Optional product description. |
| `category` | `VARCHAR(50)` | No | CHECK constraint | Product category. |
| `price` | `DECIMAL(10,2)` | No | CHECK `>= 0` | Product price. |
| `unit` | `VARCHAR(20)` | No | — | Unit used to describe the product, such as kg or item. |
| `best_before` | `DATE` | Yes | — | Last day the product may be sold. Buyers cannot see or order it after this date (in the market's time zone, `America/Edmonton`). |
| `best_before_alert_for` | `DATE` | Yes | — | The best-before date the seller was last warned about, so each date is warned about only once. |
| `is_active` | `BOOLEAN` | No | DEFAULT `TRUE` | Indicates whether the product is active. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the product was created. |

**Constraints:**
- `fk_products_listing` requires each product to reference an existing listing.
- `chk_products_category` permits `Vegetables`, `Fruit`, `Bakery`, and `Preserves`.
- `chk_products_price` requires the product price to be greater than or equal to zero.

**Design note:** A listing can contain multiple products. Product pricing and units are stored in the `products` table rather than the `listings` table.

### 3.8 `inventory`

**Purpose:** Tracks available and reserved quantities for each product.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique inventory identifier. |
| `product_id` | `INT` | No | FK → `products.id`, UNIQUE | Product associated with this inventory record. |
| `quantity_available` | `DECIMAL(10,3)` | No | DEFAULT `0`, CHECK `>= 0` | Quantity currently available. |
| `quantity_reserved` | `DECIMAL(10,3)` | No | DEFAULT `0`, CHECK `>= 0` | Quantity reserved for orders. |
| `last_updated` | `DATETIME` | No | DEFAULT and ON UPDATE `CURRENT_TIMESTAMP` | Date and time the inventory record was last updated. |

**Design notes:**
- `product_id` is unique, so each product can have at most one inventory record.
- Available and reserved quantities are tracked separately.
- Both quantities must be greater than or equal to zero.
- The schema does not enforce that reserved quantity is less than or equal to available quantity.
- Inventory reservation and stock updates should be handled safely by application logic and event consumers.

### 3.9 `item_requests`

**Purpose:** Stores buyer requests for items that may not yet be available as products or listings.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique item request identifier. |
| `buyer_user_id` | `INT` | No | FK → `buyers.user_id` | Buyer who created the request. |
| `item_name` | `VARCHAR(200)` | No | — | Name of the requested item. |
| `description` | `TEXT` | Yes | — | Optional request description. |
| `quantity` | `DECIMAL(10,3)` | No | CHECK `> 0` | Requested quantity. |
| `unit` | `VARCHAR(20)` | No | — | Unit of measurement. |
| `max_unit_price` | `DECIMAL(10,2)` | Yes | CHECK NULL or `> 0` | Optional maximum acceptable price per unit. |
| `status` | `VARCHAR(10)` | No | DEFAULT `'open'` | Request status: `open`, `fulfilled`, or `cancelled`. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the request was created. |
| `updated_at` | `DATETIME` | No | DEFAULT and ON UPDATE `CURRENT_TIMESTAMP` | Date and time the request was last updated. |

**Constraints:**
- `fk_item_requests_buyer` requires each request to reference an existing buyer.
- `chk_item_requests_status` restricts the status to `open`, `fulfilled`, or `cancelled`.
- `chk_item_requests_quantity` requires quantity to be greater than zero.
- `chk_item_requests_price` permits a NULL maximum price or a value greater than zero.

### 3.10 `orders`

**Purpose:** Stores orders placed by buyers with a particular store.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique order identifier. |
| `buyer_user_id` | `INT` | No | FK → `buyers.user_id` | Buyer who placed the order. |
| `store_id` | `INT` | No | FK → `stores.id` | Store receiving the order. |
| `total_amount` | `DECIMAL(20,2)` | No | CHECK `>= 0` | Total monetary amount of the order. |
| `buyer_name` | `VARCHAR(100)` | No | — | Buyer name stored with the order. |
| `status` | `ENUM` | No | DEFAULT `'placed'` | Order status: `placed`, `reserved`, `completed`, `cancelled`, `expired`, or `payment-failed`. |
| `status_reason` | `VARCHAR(255)` | Yes | — | Optional explanation for the current status. |
| `stock_reserved` | `BOOLEAN` | No | DEFAULT `FALSE` | `TRUE` while the order holds reserved stock in `inventory`, so stock is reserved and released exactly once. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the order was created. |
| `updated_at` | `DATETIME` | No | DEFAULT and ON UPDATE `CURRENT_TIMESTAMP` | Date and time the order was last updated. |
| `reserved_at` | `DATETIME` | Yes | — | When the stock was reserved (UTC). |
| `reservation_expires_at` | `DATETIME` | Yes | INDEX `idx_orders_reservation_expiry` | One hour after reservation (UTC); the worker expires reserved orders that are not picked up by then. |

**Constraints and design notes:**
- `fk_orders_buyer` requires the buyer to exist.
- `fk_orders_store` requires the store to exist.
- `chk_orders_total` requires the total amount to be greater than or equal to zero.
- Each order belongs to one buyer and one store.
- The individual products and quantities in an order are stored in `order_items`.
- The schema does not enforce that the buyer and store are active or that every ordered product belongs to the order's store.
- Order status transitions are handled by application logic and event consumers.

### 3.11 `order_items`

**Purpose:** Stores the individual products included in an order, together with their quantities, prices, and units.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `order_id` | `INT` | No | PK, FK → `orders.id` | Order containing the product. |
| `product_id` | `INT` | No | PK, FK → `products.id` | Product included in the order. |
| `product_name` | `VARCHAR(200)` | No | — | Product name recorded when the order was placed. |
| `quantity` | `DECIMAL(10,3)` | No | CHECK `> 0` | Quantity ordered. |
| `unit_price` | `DECIMAL(10,2)` | No | CHECK `>= 0` | Product price per unit at the time of ordering. |
| `unit` | `VARCHAR(20)` | No | — | Unit associated with the ordered product. |

**Constraints and design notes:**
- `order_id` and `product_id` form a composite primary key.
- `fk_order_items_order` requires the referenced order to exist.
- `fk_order_items_product` requires the referenced product to exist.
- `chk_order_items_quantity` requires the ordered quantity to be greater than zero.
- `chk_order_items_price` requires the unit price to be greater than or equal to zero.
- `product_name`, `unit_price`, and `unit` preserve product details at the time of ordering.
- The schema does not enforce that the product belongs to the same store as the order.

### 3.12 `notifications`

**Purpose:** Stores the personal notifications the notification consumer creates for the users an event concerns.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique notification identifier. |
| `user_id` | `INT` | No | FK → `users.id` | The user the notification is for. |
| `event_id` | `CHAR(36)` | No | UNIQUE with `user_id` | The event that caused the notification. |
| `type` | `VARCHAR(50)` | No | — | The event name, e.g. `OrderReserved`. |
| `title` | `VARCHAR(120)` | No | DEFAULT `''` | Short heading. |
| `message` | `VARCHAR(500)` | No | — | Notification message. |
| `link` | `VARCHAR(255)` | Yes | — | Frontend page the notification opens, e.g. `/buyer`. |
| `severity` | `ENUM` | No | DEFAULT `'neutral'` | Severity: `neutral`, `good`, `warning`, or `critical`. |
| `is_read` | `BOOLEAN` | No | DEFAULT `FALSE` | Whether the user has read it. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the notification was created. |

**Design note:** `uq_notifications_event_user` makes (`event_id`, `user_id`) unique, so an event delivered twice by RabbitMQ notifies each user only once. Indexes on (`user_id`, `id`) and (`user_id`, `is_read`) serve the notification list and the unread count.

### 3.13 `event_log`

**Purpose:** Records events that pass through the broker for audit and traceability.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `event_id` | `CHAR(36)` | No | PK | Unique event identifier. |
| `name` | `VARCHAR(50)` | No | — | Event name. |
| `payload` | `JSON` | No | — | Event data stored as JSON. |
| `occurred_at` | `DATETIME(6)` | No | INDEX `idx_event_log_occurred_at` | Time the event occurred, with microsecond precision. |
| `recorded_at` | `DATETIME(6)` | No | DEFAULT `CURRENT_TIMESTAMP(6)` | Time the event was recorded, with microsecond precision. |

**Design note:** `event_id` is the primary key. If the same event identifier is inserted again, the database rejects the duplicate primary key. This supports duplicate-record prevention in the log; it does not mean the message broker delivers every event only once.

### 3.14 `payments`

**Purpose:** Records how each order is paid. Card payments are simulated by a mock gateway (`backend/app/services/payment_gateway.py`); no real card is charged.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `order_id` | `INT` | No | PK, FK → `orders.id` | The order this payment belongs to. |
| `method` | `ENUM` | No | — | `card` (charged online) or `pickup` (paid to the seller in person). |
| `status` | `ENUM` | No | — | `pending`, `paid`, `declined`, `refunded`, `cancelled` (never charged), or `pay_at_pickup`. |
| `card_brand` | `VARCHAR(20)` | Yes | — | Card brand, e.g. `Visa`. NULL for pay-at-pickup. |
| `card_last4` | `CHAR(4)` | Yes | — | Last four digits of the card. The full number and CVC are never stored. |
| `gateway_token` | `VARCHAR(64)` | Yes | — | Token from the (mock) gateway that stands in for the card when charging. |
| `failure_reason` | `VARCHAR(255)` | Yes | — | Why a card was declined, e.g. `Insufficient funds`. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | When the payment was recorded. |
| `updated_at` | `DATETIME` | No | DEFAULT and ON UPDATE `CURRENT_TIMESTAMP` | When the payment status last changed. |

**Constraints and design notes:**
- `order_id` is both the primary key and a foreign key, so an order has at most one payment.
- `chk_payments_card` requires card payments to have `card_last4` and `gateway_token`.
- Status changes are made by the payment consumer: `pending` → `paid` (`PaymentSucceeded`) or `declined` (`PaymentFailed`, which also sets the order to `payment-failed`), `paid` → `refunded` when a paid order is cancelled or expires, and `pending` → `cancelled` when the order is cancelled before the card is charged.
- Orders placed before this table existed have no payment row (migration `006_payments.sql`).

### 3.15 `admins`

**Purpose:** Marks which users are administrators.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique admin identifier. |
| `user_id` | `INT` | No | FK → `users.id`, UNIQUE | The admin's user account. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | When the admin was created. |

### 3.16 `shopping_cart_items`

**Purpose:** Stores each buyer's saved cart: one row per product in the cart.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `buyer_user_id` | `INT` | No | PK, FK → `buyers.user_id` and `shopping_carts.buyer_user_id` | The buyer whose cart it is. |
| `product_id` | `INT` | No | PK, FK → `products.id` | The product in the cart. |
| `quantity` | `DECIMAL(10,3)` | No | CHECK `> 0` | Quantity in the cart. |

**Design note:** The composite primary key allows each product once per cart. `fk_cart_items_cart` requires the buyer's `shopping_carts` row to exist; saving a cart creates it first. Placing an order removes the ordered products from the cart in the same transaction.

### 3.17 `promotions`

**Purpose:** Stores a percentage discount for a product.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique promotion identifier. |
| `product_id` | `INT` | No | FK → `products.id`, UNIQUE | The discounted product. |
| `discount_percent` | `DECIMAL(5,2)` | No | CHECK `> 0` and `< 100` | The discount percentage. |
| `is_active` | `BOOLEAN` | No | DEFAULT `TRUE` | Whether the discount applies. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | When the promotion was created. |

**Design note:** Each product has at most one promotion, which is deactivated rather than deleted. Orders save the discounted unit price in `order_items.unit_price`, so later promotion changes do not affect existing orders.

### 3.18 `billing`

**Purpose:** Stores the receipt for each completed order.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `order_id` | `INT` | No | PK, FK → `orders.id` | The completed order. |
| `total_amount` | `DECIMAL(20,2)` | No | CHECK `>= 0` | The order total at completion. |
| `issued_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | When the receipt was issued. |

**Design note:** A receipt is created in the same transaction that marks the order `completed`. How the order was paid is read from `payments`.

### 3.19 `deliveries`

**Purpose:** Stores where each order is picked up.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique delivery identifier. |
| `order_id` | `INT` | No | FK → `orders.id`, UNIQUE | The order. |
| `method` | `VARCHAR(10)` | No | DEFAULT `'pickup'` | Always `pickup`; delivery is out of scope. |
| `pickup_store_name` | `VARCHAR(100)` | No | — | Store name at the time of ordering. |
| `pickup_address` | `VARCHAR(512)` | No | — | Store address at the time of ordering. |
| `picked_up_at` | `DATETIME(6)` | Yes | — | When the seller handed the order over. |

**Design note:** The store name and address are copied when the order is placed, so the pickup details stay correct if the store changes later. The pickup status shown to users is derived from the order status.

### 3.20 `reviews`

**Purpose:** Stores a buyer's rating and comment for one of their completed orders.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique review identifier. |
| `order_id` | `INT` | No | FK → `orders.id`, UNIQUE | The reviewed order; the reviewer is its buyer and the reviewed store is its store. |
| `rating` | `INT` | No | CHECK `BETWEEN 1 AND 5` | Star rating. |
| `comment` | `TEXT` | Yes | — | Optional comment. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | When the review was written. |
| `updated_at` | `DATETIME` | No | DEFAULT and ON UPDATE `CURRENT_TIMESTAMP` | When it was last edited. |

**Design note:** `uq_reviews_order` allows one review per order. The buyer and store are not stored again, so they always match the order; a store's reviews and rating come from the reviews of its orders. The API only accepts reviews of completed orders, from the order's buyer. Migration `008_reviews_by_order.sql` moved existing reviews (previously one per buyer per store) onto the buyer's latest completed order at that store.

### 3.21 `shopping_carts`

**Purpose:** The cart header: one saved cart per buyer.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique cart identifier. |
| `buyer_user_id` | `INT` | No | FK → `buyers.user_id`, UNIQUE | The buyer who owns the cart. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | When the cart was first saved. |

**Design note:** Saving a cart (`PUT /api/cart`) creates this row if it does not exist yet (`INSERT … ON DUPLICATE KEY UPDATE`), then replaces the buyer's `shopping_cart_items`. Added by migration `007_cart_and_report_tables.sql`, which also creates a cart row for every buyer who already had cart items.

### 3.22 `reports`

**Purpose:** A stored snapshot of a generated report.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique report identifier. |
| `report_type` | `VARCHAR(40)` | No | — | Which report, e.g. food recovery. |
| `generated_by_user_id` | `INT` | No | FK → `users.id` | The user the report was generated for. |
| `generated_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | When it was generated. |
| `report_data` | `JSON` | No | — | The report's results. |

**Design note:** Defined in the schema for storing report history, but not used yet: the four sustainability reports are calculated from orders and inventory on each request (`backend/app/repositories/reports.py`), so this table stays empty.

### 3.23 `report_orders`

**Purpose:** Links a stored report to the orders it covers.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `report_id` | `INT` | No | PK, FK → `reports.id` | The report. |
| `order_id` | `INT` | No | PK, FK → `orders.id` | An order included in the report. |

**Design note:** A many-to-many link between `reports` and `orders`. Like `reports`, it is not used by the app yet.

## 4. Relationships and Cardinality

| Parent table | Child table | Relationship | Explanation |
|---|---|---|---|
| `users` | `buyers` | 1 to 0..1 | A user may have at most one buyer profile. |
| `users` | `sellers` | 1 to 0..1 | A user may have at most one seller profile. |
| `users` | `addresses` | 1 to many | Each address belongs to one user; a user can own multiple addresses. |
| `addresses` | `buyers` | 1 to 0..many | A buyer may reference zero or one address; an address may be referenced by multiple buyer profiles. |
| `addresses` | `sellers` | 1 to 0..many | A seller may reference zero or one address; an address may be referenced by multiple seller profiles. |
| `sellers` | `stores` | 1 to many | Each store belongs to one seller; a seller can own multiple stores. |
| `addresses` | `stores` | 1 to 0..1 | Each store must reference one address; an address can be used by at most one store. |
| `stores` | `listings` | 1 to many | Each listing belongs to one store; a store can have multiple listings. |
| `listings` | `products` | 1 to many | Each product belongs to one listing; a listing can contain multiple products. |
| `products` | `inventory` | 1 to 0..1 | A product can have at most one inventory record. |
| `buyers` | `item_requests` | 1 to many | Each item request belongs to one buyer; a buyer can create multiple requests. |
| `buyers` | `orders` | 1 to many | Each order belongs to one buyer; a buyer can place multiple orders. |
| `stores` | `orders` | 1 to many | Each order belongs to one store; a store can receive multiple orders. |
| `orders` | `order_items` | 1 to many | Each order item belongs to one order; an order contains one or more order items. |
| `products` | `order_items` | 1 to many | Each order item references one product; a product can appear in multiple order items. |
| `orders` | `payments` | 1 to 0..1 | Each payment belongs to one order; an order has at most one payment. |
| `orders` | `billing` | 1 to 0..1 | A completed order has one receipt. |
| `orders` | `deliveries` | 1 to 0..1 | Each order has at most one pickup record. |
| `users` | `admins` | 1 to 0..1 | A user may be an admin. |
| `users` | `notifications` | 1 to many | Each notification belongs to one user. |
| `products` | `promotions` | 1 to 0..1 | A product has at most one promotion. |
| `buyers` | `shopping_carts` | 1 to 0..1 | A buyer has at most one saved cart. |
| `shopping_carts` | `shopping_cart_items` | 1 to many | A cart contains many products. |
| `buyers` | `shopping_cart_items` | 1 to many | A buyer's cart has many products. |
| `products` | `shopping_cart_items` | 1 to many | A product can be in many carts. |
| `orders` | `reviews` | 1 to 0..1 | A completed order can have one review. |
| `users` | `reports` | 1 to many | A user can have many stored reports. |
| `reports` | `report_orders` | 1 to many | A report covers many orders. |
| `orders` | `report_orders` | 1 to many | An order can appear in many reports. |

`event_log` has no declared foreign keys to the other tables.

## 5. Primary Keys, Foreign Keys, and Other Constraints

### 5.1 Primary keys

| Table | Primary key |
|---|---|
| `users` | `id` |
| `addresses` | `id` |
| `buyers` | `user_id` |
| `sellers` | `user_id` |
| `stores` | `id` |
| `listings` | `id` |
| `products` | `id` |
| `inventory` | `id` |
| `item_requests` | `id` |
| `orders` | `id` |
| `order_items` | (`order_id`, `product_id`) |
| `payments` | `order_id` |
| `admins` | `id` |
| `shopping_cart_items` | (`buyer_user_id`, `product_id`) |
| `promotions` | `id` |
| `billing` | `order_id` |
| `deliveries` | `id` |
| `reviews` | `id` |
| `shopping_carts` | `id` |
| `reports` | `id` |
| `report_orders` | (`report_id`, `order_id`) |
| `notifications` | `id` |
| `event_log` | `event_id` |

### 5.2 Foreign keys

| Constraint | Referencing column | Referenced column |
|---|---|---|
| `fk_addresses_user` | `addresses.owner_user_id` | `users.id` |
| `fk_buyers_user` | `buyers.user_id` | `users.id` |
| `fk_buyers_address` | `buyers.address_id` | `addresses.id` |
| `fk_sellers_user` | `sellers.user_id` | `users.id` |
| `fk_sellers_address` | `sellers.address_id` | `addresses.id` |
| `fk_stores_seller` | `stores.seller_user_id` | `sellers.user_id` |
| `fk_stores_address` | `stores.address_id` | `addresses.id` |
| `fk_listings_store` | `listings.store_id` | `stores.id` |
| `fk_products_listing` | `products.listing_id` | `listings.id` |
| `fk_inventory_product` | `inventory.product_id` | `products.id` |
| `fk_item_requests_buyer` | `item_requests.buyer_user_id` | `buyers.user_id` |
| `fk_orders_buyer` | `orders.buyer_user_id` | `buyers.user_id` |
| `fk_orders_store` | `orders.store_id` | `stores.id` |
| `fk_order_items_order` | `order_items.order_id` | `orders.id` |
| `fk_order_items_product` | `order_items.product_id` | `products.id` |
| `fk_payments_order` | `payments.order_id` | `orders.id` |
| `fk_admins_user` | `admins.user_id` | `users.id` |
| `fk_cart_items_buyer` | `shopping_cart_items.buyer_user_id` | `buyers.user_id` |
| `fk_cart_items_product` | `shopping_cart_items.product_id` | `products.id` |
| `fk_promotions_product` | `promotions.product_id` | `products.id` |
| `fk_billing_order` | `billing.order_id` | `orders.id` |
| `fk_deliveries_order` | `deliveries.order_id` | `orders.id` |
| `fk_reviews_order` | `reviews.order_id` | `orders.id` |
| `fk_notifications_user` | `notifications.user_id` | `users.id` |
| `fk_shopping_carts_buyer` | `shopping_carts.buyer_user_id` | `buyers.user_id` |
| `fk_cart_items_cart` | `shopping_cart_items.buyer_user_id` | `shopping_carts.buyer_user_id` |
| `fk_reports_user` | `reports.generated_by_user_id` | `users.id` |
| `fk_report_orders_report` | `report_orders.report_id` | `reports.id` |
| `fk_report_orders_order` | `report_orders.order_id` | `orders.id` |

### 5.3 Check, unique, and enum constraints

| Table | Constraint / column | Rule |
|---|---|---|
| `users` | `chk_users_role` | Role must be `buyer`, `seller` or `admin`. |
| `users` | `username` | Must be unique. |
| `users` | `email` | Must be unique when a non-NULL value is supplied. |
| `stores` | `address_id` | Must be unique. |
| `products` | `chk_products_category` | Category must be `Vegetables`, `Fruit`, `Bakery`, or `Preserves`. |
| `products` | `chk_products_price` | Price must be greater than or equal to zero. |
| `inventory` | `product_id` | Must be unique; a product can have at most one inventory record. |
| `inventory` | `chk_inventory_available` | Available quantity must be greater than or equal to zero. |
| `inventory` | `chk_inventory_reserved` | Reserved quantity must be greater than or equal to zero. |
| `item_requests` | `chk_item_requests_status` | Status must be `open`, `fulfilled`, or `cancelled`. |
| `item_requests` | `chk_item_requests_quantity` | Quantity must be greater than zero. |
| `item_requests` | `chk_item_requests_price` | Maximum unit price must be NULL or greater than zero. |
| `orders` | `status` | Must be one of the six declared ENUM values. |
| `orders` | `chk_orders_total` | Total amount must be greater than or equal to zero. |
| `order_items` | Composite primary key | The same product cannot appear twice in one order. |
| `order_items` | `chk_order_items_quantity` | Quantity must be greater than zero. |
| `order_items` | `chk_order_items_price` | Unit price must be greater than or equal to zero. |
| `payments` | `chk_payments_card` | A card payment must have `card_last4` and `gateway_token`. |
| `payments` | `method`, `status` | Must be one of the declared ENUM values. |
| `notifications` | `severity` | Must be one of the four declared ENUM values. |
| `notifications` | `uq_notifications_event_user` | One notification per event per user. |
| `admins` | `user_id` | Must be unique. |
| `shopping_cart_items` | `chk_cart_items_quantity` | Quantity must be greater than zero. |
| `promotions` | `product_id` | Must be unique; one promotion per product. |
| `promotions` | `chk_promotions_discount` | Discount must be greater than 0 and less than 100. |
| `billing` | `chk_billing_total` | Total must be greater than or equal to zero. |
| `deliveries` | `order_id` | Must be unique; one pickup record per order. |
| `reviews` | `uq_reviews_order` | One review per order. |
| `reviews` | `chk_reviews_rating` | Rating must be between 1 and 5. |
| `shopping_carts` | `buyer_user_id` | Must be unique; one cart per buyer. |
| `report_orders` | Composite primary key | An order appears at most once in each report. |
| `event_log` | `event_id` | Must be unique because it is the primary key. |

## 6. Event-Driven Database Behaviour

The API saves the change a user asks for, then publishes an event; consumers in the worker process make the follow-up changes. The tables involved (see [event-flow.md](../architecture/event-flow.md)):

1. **Orders and inventory:** an order is saved as `placed`. The inventory consumer then moves the ordered quantities from available to reserved and sets the order to `reserved` (with `stock_reserved = TRUE` and a one-hour `reservation_expires_at`), or sets it to `cancelled` if there is not enough stock. Completing, cancelling or expiring the order removes or returns the reserved stock and sets `stock_reserved` back to `FALSE`.
2. **Payments:** for card orders, the payment consumer marks the payment `paid`, or `declined` (setting the order to `payment-failed`, after which the inventory consumer releases the stock). Paid payments are marked `refunded` if the order is cancelled or expires.
3. **Timed checks:** every 30 seconds the worker expires reserved orders past `reservation_expires_at`; every 5 minutes it warns sellers about products near `best_before` and records the date in `best_before_alert_for`.
4. **Notifications:** the notification consumer inserts one row per user an event concerns; the unique (`event_id`, `user_id`) key ignores duplicate deliveries.
5. **Event log:** the audit consumer records every event, once, keyed by `event_id`.

Consumers lock the order row (`SELECT … FOR UPDATE`) and check its status before changing anything, so an event delivered twice has no further effect.

## 7. Important Design Rules and Validation Considerations

The following points distinguish constraints enforced by the database from rules that may need to be validated in application code.

| Area | What the schema enforces | What should also be checked by the application |
|---|---|---|
| User profiles | Buyer and seller profiles must reference existing users. Each profile table allows one profile per user. | Ensure profile type matches `users.role`; prevent both profiles if that is not allowed by business rules. |
| Address ownership | Every address references an existing user. | Ensure buyer, seller, and store addresses are owned by the appropriate user. |
| Store ownership | Every store references an existing seller and address. | Verify the seller is active and authorized to create the store. |
| Listing ownership | Every listing references an existing store. | Verify the store is active when creating or displaying listings. |
| Product association | Every product references an existing listing. | Verify that the listing is active and that the product is valid for the listing. |
| Product price | Product price must be greater than or equal to zero. | Apply any business rule requiring a strictly positive price. |
| Inventory | Available and reserved quantities cannot be negative. Each product has at most one inventory record. | Ensure reservation and release operations are atomic and that reserved stock does not exceed the permitted stock level. |
| Item requests | Buyer must exist; quantity must be positive; status and optional maximum price are constrained. | Validate that the buyer is authorized and that status transitions are permitted. |
| Orders | Buyer and store must exist; total amount cannot be negative. | Verify buyer/store activity, calculate totals correctly, and enforce permitted status transitions. |
| Order items | Each order and product must exist; quantity must be positive and unit price cannot be negative. | Verify that each product belongs to the store receiving the order and that the order total matches its items. |
| Notifications | Each notification belongs to an existing user; one per event per user. | Choose the right recipients for each event. |
| Payments | One payment per order; card payments have a token and last four digits. | Never store the card number or CVC; only charge reserved orders once. |
| Promotions and reviews | One promotion per product (discount between 0 and 100); one review per order, rated 1–5. | Check that the seller owns the product; only the order's buyer may review it, and only once it is completed. |
| Event logging | Event ID is unique; event occurrence time is indexed. | Ensure consumers handle duplicate deliveries, retries, and failures appropriately. |

**Referential actions:** The foreign-key declarations do not specify explicit `ON DELETE` or `ON UPDATE` actions. Review the database's InnoDB behaviour and the application's deletion/update requirements before relying on a particular cascade behaviour.

## 8. Notes for Developers and Testers

The schema can be used to derive database, API, and integration tests. Useful checks include:

- Creating users with valid roles and rejecting invalid roles.
- Preventing duplicate usernames and duplicate non-NULL email addresses.
- Creating buyer and seller profiles only for existing users.
- Rejecting stores that reference non-existent sellers or addresses.
- Rejecting duplicate store address assignments.
- Rejecting listings that reference non-existent stores.
- Rejecting products that reference non-existent listings.
- Accepting only the declared product categories.
- Rejecting negative product prices.
- Preventing multiple inventory records for the same product.
- Rejecting negative available or reserved inventory quantities.
- Creating item requests only for existing buyers.
- Rejecting item requests with invalid quantities, prices, or statuses.
- Rejecting orders with non-existent buyers or stores.
- Rejecting negative order totals.
- Rejecting order items with non-existent orders or products.
- Rejecting order items with non-positive quantities or negative unit prices.
- Preventing duplicate products within the same order.
- Accepting only the declared order statuses and notification severities.
- Preventing duplicate `event_id` values in `event_log`.
- Verifying that event consumers update inventory and order statuses correctly.
- Verifying that order items retain the product name, unit, and price recorded at the time of ordering.

## 9. Keeping This Document Up to Date

Whenever `database/schema.sql` changes:

1. Update the ER diagram if tables, keys, or relationships change.
2. Update the relevant table's data dictionary.
3. Update the relationship and constraint tables.
4. Review the design considerations and test cases.
5. Confirm that the documentation matches the schema deployed to the development environment.

## 10. Related Project Files

| File / folder | Role |
|---|---|
| `database/schema.sql` | SQL definition of the database tables and constraints. |
| `database/migrations/` | Changes for databases created before a feature was added. |
| `database/seed.sql` | Demo data. |
| `backend/` | Backend API and application logic. |
| `frontend/` | Frontend application that interacts with the backend APIs to display and manage marketplace data. |
| Backend event handlers / consumers | Event-driven processing that updates orders, creates notifications, and records audit events. |

---
