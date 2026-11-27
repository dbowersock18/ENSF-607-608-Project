# Virtual Farmers Market — Database Documentation

> **Purpose:** This document describes the Virtual Farmers Market relational database, including its tables, columns, relationships, constraints, and key design considerations.
>
> **Source of truth:** `database/schema.sql`. If the schema changes, update this document to keep it consistent.

## 1. Database Overview

The database uses **MySQL 8** with the **InnoDB** storage engine and `utf8mb4` character encoding.

The schema contains 13 tables:

| Table | Purpose |
|---|---|
| `users` | Stores account credentials, role, and account status. |
| `addresses` | Stores address details associated with user accounts. |
| `buyers` | Stores buyer-specific profile information. |
| `sellers` | Stores seller-specific profile information. |
| `stores` | Stores seller-owned storefronts. |
| `listings` | Stores storefront listings with a title and description. |
| `products` | Stores products associated with individual listings, including price and unit. |
| `inventory` | Tracks available and reserved quantities for products. |
| `item_requests` | Stores buyer requests for items that may not yet be available. |
| `orders` | Stores buyer orders associated with a store. |
| `order_items` | Stores the individual products and quantities included in each order. |
| `notifications` | Stores application notifications. |
| `event_log` | Stores event records for audit and event-processing traceability. |

### 1.1 Database conventions

- Primary keys are declared using `PRIMARY KEY`.
- Foreign keys define relationships between related tables.
- `AUTO_INCREMENT` generates numeric identifiers for most entities.
- `DATETIME` columns record creation and update timestamps.
- `DECIMAL` is used for monetary values and fractional quantities.
- `order_items` uses a composite primary key consisting of `order_id` and `product_id`.
- Tables use `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`.
- The `event_log` table uses `DATETIME(6)` for microsecond timestamp precision.

## 2. Entity Relationship Diagram (ERD)

The Mermaid ER diagram below can be rendered directly by GitHub in this Markdown file.

```mermaid
erDiagram
    USERS ||--o| BUYERS : "has profile"
    USERS ||--o| SELLERS : "has profile"
    USERS ||--o{ ADDRESSES : "owns"

    ADDRESSES o|--o{ BUYERS : "buyer address"
    ADDRESSES o|--o{ SELLERS : "seller address"

    SELLERS ||--o{ STORES : "owns"
    ADDRESSES ||--o| STORES : "store address"

    STORES ||--o{ LISTINGS : "has"
    LISTINGS ||--o{ PRODUCTS : "contains"
    PRODUCTS ||--o| INVENTORY : "has"

    BUYERS ||--o{ ITEM_REQUESTS : "creates"
    BUYERS ||--o{ ORDERS : "places"
    STORES ||--o{ ORDERS : "receives"

    ORDERS ||--|{ ORDER_ITEMS : "contains"
    ORDERS ||--o| PAYMENTS : "paid by"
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
        DATETIME created_at
        DATETIME updated_at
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
        VARCHAR type
        VARCHAR message
        ENUM severity
        DATETIME created_at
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

- `users` is the parent account table. A user may have a buyer profile, a seller profile, or neither; the database does not enforce that the role and profile row always match.
- A seller can own multiple stores.
- Each listing belongs to one store and can contain multiple products.
- Each product belongs to one listing and stores its name, category, price, and unit.
- Each product can have at most one inventory record. Inventory tracks available and reserved quantities separately.
- A buyer can create multiple item requests and place multiple orders.
- Each order belongs to one buyer and one store.
- An order contains one or more order items. Each order item references a product.
- `order_items` uses a composite primary key (`order_id`, `product_id`), preventing the same product from appearing more than once in an order.
- `notifications` and `event_log` do not have declared foreign-key relationships to the other tables.

## 3. Table Definitions and Data Dictionary

This section describes the columns in each table. `PK` means primary key, `FK` means foreign key, and `UK` means unique key.

### 3.1 `users`

**Purpose:** Stores the common account information for buyers and sellers.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique user identifier. |
| `username` | `VARCHAR(32)` | No | UNIQUE | User's username. |
| `password_hash` | `VARCHAR(255)` | No | — | Hashed password; the plaintext password should not be stored. |
| `email` | `VARCHAR(254)` | Yes | UNIQUE | User's email address. |
| `role` | `VARCHAR(10)` | No | DEFAULT `'buyer'` | Account role; permitted values are `buyer` and `seller`. |
| `is_active` | `BOOLEAN` | No | DEFAULT `TRUE` | Indicates whether the account is active. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the account was created. |

**Constraint:** `chk_users_role` restricts `role` to `buyer` or `seller`.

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
| `status` | `ENUM` | No | DEFAULT `'placed'` | Order status: `placed`, `reserved`, `completed`, `cancelled`, or `payment-failed`. |
| `status_reason` | `VARCHAR(255)` | Yes | — | Optional explanation for the current status. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the order was created. |
| `updated_at` | `DATETIME` | No | DEFAULT and ON UPDATE `CURRENT_TIMESTAMP` | Date and time the order was last updated. |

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

**Purpose:** Stores notifications created by the notification event consumer.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique notification identifier. |
| `type` | `VARCHAR(50)` | No | — | Notification type. |
| `message` | `VARCHAR(500)` | No | — | Notification message. |
| `severity` | `ENUM` | No | DEFAULT `'neutral'` | Severity: `neutral`, `good`, `warning`, or `critical`. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the notification was created. |

**Design note:** The application may create notifications for relevant events. However, the table has no event identifier or uniqueness constraint, so the database does not enforce one notification per event.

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

`notifications` and `event_log` have no declared foreign keys to the other tables.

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

### 5.3 Check, unique, and enum constraints

| Table | Constraint / column | Rule |
|---|---|---|
| `users` | `chk_users_role` | Role must be `buyer` or `seller`. |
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
| `orders` | `status` | Must be one of the five declared ENUM values. |
| `orders` | `chk_orders_total` | Total amount must be greater than or equal to zero. |
| `order_items` | Composite primary key | The same product cannot appear twice in one order. |
| `order_items` | `chk_order_items_quantity` | Quantity must be greater than zero. |
| `order_items` | `chk_order_items_price` | Unit price must be greater than or equal to zero. |
| `payments` | `chk_payments_card` | A card payment must have `card_last4` and `gateway_token`. |
| `payments` | `method`, `status` | Must be one of the declared ENUM values. |
| `notifications` | `severity` | Must be one of the four declared ENUM values. |
| `event_log` | `event_id` | Must be unique because it is the primary key. |

## 6. Event-Driven Database Behaviour

The application uses RabbitMQ and event consumers to process certain business actions. The database tables involved in the described flows are:

1. **Orders:** An order is created with a status such as `placed`. An order-processing consumer checks listing stock and updates the order status. The documented outcomes include `reserved` when stock is available and `cancelled` when stock is insufficient.
2. **Notifications:** The notification consumer creates notification records for relevant events.
3. **Event log:** The audit consumer records events that passed through the broker, including the event identifier, name, JSON payload, occurrence time, and recording time.

The database schema defines the storage structure. The actual event routing, retry behaviour, transaction handling, and status-transition logic are implemented in application code and should be documented alongside the relevant backend event handlers.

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
| Notifications | Required type, message, and severity are stored. | Handle duplicate event processing and notification delivery appropriately. |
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
| `backend/` | Backend API and application logic. |
| `frontend/` | Frontend application that interacts with the backend APIs to display and manage marketplace data. |
| Backend event handlers / consumers | Event-driven processing that updates orders, creates notifications, and records audit events. |

---
