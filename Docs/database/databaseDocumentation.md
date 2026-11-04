# Virtual Farmers Market — Database Documentation

> **Purpose:** This document describes the Virtual Farmers Market relational database, including its tables, columns, relationships, constraints, and key design considerations.
>
> **Source of truth:** `database/schema.sql`. If the schema changes, update this document to keep it consistent.

## 1. Database Overview

The database uses **MySQL 8** with the **InnoDB** storage engine and `utf8mb4` character encoding.

The schema contains 10 tables:

| Table | Purpose |
|---|---|
| `users` | Stores account credentials, role, and account status. |
| `addresses` | Stores address details associated with user accounts. |
| `buyers` | Stores buyer-specific profile information. |
| `sellers` | Stores seller-specific profile information. |
| `stores` | Stores seller-owned storefronts. |
| `products` | Stores reusable products created by sellers. |
| `listings` | Stores products offered for sale, including price, unit, and available quantity. |
| `item_requests` | Stores buyer requests for products that may not yet have an existing product or listing. |
| `orders` | Stores orders placed against listings and their processing status. |
| `notifications` | Stores application notifications. |
| `event_log` | Stores event records for audit and event-processing traceability. |

### 1.1 Database conventions

- Primary keys are declared using `PRIMARY KEY`.
- Foreign keys define the relationships between related tables.
- `AUTO_INCREMENT` generates numeric identifiers for most entities.
- `DATETIME` columns record creation and update timestamps.
- `DECIMAL` is used for monetary values and fractional quantities.
- Tables use `ENGINE=InnoDB DEFAULT CHARSET=utf8mb4`.
- The `event_log` table uses `DATETIME(6)` for microsecond timestamp precision.

## 2. Entity Relationship Diagram (ERD)

The Mermaid ER diagram below can be rendered directly by GitHub in this Markdown file.

```mermaid
erDiagram
    USERS ||--o| BUYERS : "has buyer profile"
    USERS ||--o| SELLERS : "has seller profile"
    USERS ||--o{ ADDRESSES : "owns"
    ADDRESSES o|--o{ BUYERS : "profile address"
    ADDRESSES o|--o{ SELLERS : "profile address"
    SELLERS ||--o{ STORES : "owns"
    ADDRESSES ||--o| STORES : "store address"
    BUYERS ||--o{ ITEM_REQUESTS : "creates"
    SELLERS ||--o{ PRODUCTS : "creates"
    STORES o|--o{ LISTINGS : "contains"
    PRODUCTS o|--o{ LISTINGS : "is offered in"
    LISTINGS ||--o{ ORDERS : "receives"

    USERS {
        int id PK
        varchar username UK
        varchar password_hash
        varchar email UK
        varchar role
        boolean is_active
        datetime created_at
    }

    ADDRESSES {
        int id PK
        int owner_user_id FK
        varchar street
        varchar city
        varchar province
        varchar postal_code
        varchar country
    }

    BUYERS {
        int user_id PK, FK
        int address_id FK
    }

    SELLERS {
        int user_id PK, FK
        varchar display_name
        int address_id FK
    }

    STORES {
        int id PK
        int seller_user_id FK
        varchar name
        text description
        int address_id FK, UK
        boolean is_active
        datetime created_at
    }

    PRODUCTS {
        int id PK
        int seller_user_id FK
        varchar name
        text description
        varchar category
        boolean is_active
        datetime created_at
    }

    ITEM_REQUESTS {
        int id PK
        int buyer_user_id FK
        varchar item_name
        text description
        decimal quantity
        varchar unit
        decimal max_unit_price
        varchar status
    }

    LISTINGS {
        int id PK
        int store_id FK
        int product_id FK
        varchar product
        decimal price
        varchar unit
        decimal quantity
    }

    ORDERS {
        int id PK
        int listing_id FK
        varchar buyer_name
        decimal quantity
        enum status
        varchar status_reason
        datetime created_at
        datetime updated_at
    }

    NOTIFICATIONS {
        int id PK
        varchar type
        varchar message
        enum severity
        datetime created_at
    }

    EVENT_LOG {
        char event_id PK
        varchar name
        json payload
        datetime occurred_at
        datetime recorded_at
    }
```

**ERD notes**

- `users` is the parent account table. A user may have a buyer profile, a seller profile, or neither; the database does not enforce that the role and profile row always match.
- A seller can own multiple stores and create multiple products.
- A listing may optionally reference a store and a product. These columns are nullable to support older listings that have not yet been associated with a store or linked to a product record.
- An order references one listing.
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
| `address_id` | `INT` | No | FK → `addresses.id`, UNIQUE | Address record used by this store. |
| `is_active` | `BOOLEAN` | No | DEFAULT `TRUE` | Indicates whether the store is active. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the store was created. |

**Design considerations:**
- `address_id` is required (`NOT NULL`) and UNIQUE.
- Each store must reference an existing address in the `addresses` table.
- An address record can be assigned to only one store.
- Different address records may represent the same physical location, allowing different sellers to operate stores at the same location.

### 3.6 `products`

**Purpose:** Stores products created by sellers. A product can be reused in listings.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique product identifier. |
| `seller_user_id` | `INT` | No | FK → `sellers.user_id` | Seller who created the product. |
| `name` | `VARCHAR(200)` | No | — | Product name. |
| `description` | `TEXT` | Yes | — | Optional product description. |
| `category` | `VARCHAR(50)` | No | CHECK constraint | Product category. |
| `is_active` | `BOOLEAN` | No | DEFAULT `TRUE` | Indicates whether the product is active. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the product was created. |

**Constraint:** `chk_products_category` permits `Vegetables`, `Fruit`, `Bakery`, and `Preserves`.

### 3.7 `item_requests`

**Purpose:** Stores requests submitted by buyers for items that may not yet be available as products or listings.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique item request identifier. |
| `buyer_user_id` | `INT` | No | FK → `buyer.user_id` | Buyer who submitted the request. |
| `item_name` | `VARCHAR(200)` | No | - | Name of the requested item. |
| `description` | `TEXT` | Yes | — | Optional description of the requested item. |
| `quantity` | `DECIMAL(10,3)` | No | Check `> 0` | Requested quantity. |
| `unit` | `VARCHAR(20)` | No | — | Unit of measurement. |
| `max_unit_price` | `DECIMAL(10,2)` | Yes | Check `IS NULL OR > 0` | Optional maximum price per unit. |
| `status` | `VARCHAR(10)` | No | DEFAULT `'open'` | 	Request status: open, fulfilled, or cancelled. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the request was created. |
| `updated_at` | `DATETIME` | No | DEFAULT and ON UPDATE `CURRENT_TIMESTAMP` | Date and time the request was last updated. |

**Constraints:**
- `fk_item_requests_buyer`: Requires the buyer to exist in the `buyers` table.
- `chk_item_requests_status`: Restricts the status to `open`, `fulfilled`, or `cancelled`.
- `chk_item_requests_quantity`: Requires the requested quantity to be greater than zero.
- `chk_item_requests_price`: Allows `max_unit_price` to be `NULL` or a value greater than zero.

### 3.8 `listings`

**Purpose:** Stores offers for products, including price, unit, and available quantity. Nullable references support older records that have not yet been linked to a store or product.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique listing identifier. |
| `store_id` | `INT` | Yes | FK → `stores.id` | Optional store offering the listing. |
| `product_id` | `INT` | Yes | FK → `products.id` | Optional link to a product record. |
| `product` | `VARCHAR(200)` | No | — | Product name stored on the listing. |
| `price` | `DECIMAL(10,2)` | No | — | Listing price. |
| `unit` | `VARCHAR(20)` | No | — | Unit used to describe the quantity, such as kg or item. |
| `quantity` | `DECIMAL(10,3)` | No | DEFAULT `0` | Available listing quantity. |

**Design considerations:**
- `store_id` is nullable to support older listings that have not been assigned to a store.
- `product_id` is nullable to support older listings that have not been linked to a product record.
- The `product` text column is required (`NOT NULL`) and stores the product name.
- New listings created through the API must provide both `store_id` and `product_id`, even though the database permits NULL values for older records.

### 3.9 `orders`

**Purpose:** Stores an order placed against one listing. Order status can be updated by event consumers as stock is checked and the order is processed.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique order identifier. |
| `listing_id` | `INT` | No | FK → `listings.id` | Listing being ordered. |
| `buyer_name` | `VARCHAR(100)` | No | — | Buyer name stored with the order. |
| `quantity` | `DECIMAL(10,3)` | No | CHECK `> 0` | Quantity requested. |
| `status` | `ENUM` | No | DEFAULT `'placed'` | Order status: `placed`, `reserved`, `completed`, `cancelled`, or `payment-failed`. |
| `status_reason` | `VARCHAR(255)` | Yes | — | Optional explanation for the current status. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the order was created. |
| `updated_at` | `DATETIME` | No | DEFAULT and ON UPDATE `CURRENT_TIMESTAMP` | Date and time the order was last updated. |

**Order processing notes:**
- An order is for one listing.
- The documented event-processing flow can move an order from `placed` to `reserved` when stock is available, or to `cancelled` when stock is insufficient.
- The schema permits the other listed statuses, but it does not define or enforce a complete status-transition workflow.
- `chk_orders_quantity` requires the requested quantity to be greater than zero.
- `buyer_name` is stored as text; there is no buyer foreign key in this table.

### 3.10 `notifications`

**Purpose:** Stores notifications created by the notification event consumer.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `id` | `INT` | No | PK, AUTO_INCREMENT | Unique notification identifier. |
| `type` | `VARCHAR(50)` | No | — | Notification type. |
| `message` | `VARCHAR(500)` | No | — | Notification message. |
| `severity` | `ENUM` | No | DEFAULT `'neutral'` | Severity: `neutral`, `good`, `warning`, or `critical`. |
| `created_at` | `DATETIME` | No | DEFAULT `CURRENT_TIMESTAMP` | Date and time the notification was created. |

**Design note:** The application design describes one notification per relevant event. However, the table has no event identifier or uniqueness constraint, so the database does not enforce that rule.

### 3.11 `event_log`

**Purpose:** Records events that pass through the broker for audit and traceability. The audit consumer records the event details.

| Column | Data type | Null? | Key / default | Description |
|---|---|---:|---|---|
| `event_id` | `CHAR(36)` | No | PK | Unique event identifier. |
| `name` | `VARCHAR(50)` | No | — | Event name. |
| `payload` | `JSON` | No | — | Event data stored as JSON. |
| `occurred_at` | `DATETIME(6)` | No | INDEX `idx_event_log_occurred_at` | Time the event occurred, with microsecond precision. |
| `recorded_at` | `DATETIME(6)` | No | DEFAULT `CURRENT_TIMESTAMP(6)` | Time the event was recorded, with microsecond precision. |

**Design note:** `event_id` is the primary key. If the same event identifier is inserted again, the database will reject the duplicate primary key. This supports duplicate-record prevention in the log; it does not mean that the message broker delivers every event only once.

## 4. Relationships and Cardinality

| Parent table | Child table | Relationship | Explanation |
|---|---|---|---|
| `users` | `buyers` | 1 to 0..1 | A user may have at most one buyer profile. |
| `users` | `sellers` | 1 to 0..1 | A user may have at most one seller profile. |
| `users` | `addresses` | 1 to many | Each address belongs to one user; a user can own multiple addresses. |
| `addresses` | `buyers` | 1 to 0..many | A buyer may reference zero or one address; an address may be referenced by multiple buyer profiles. |
| `addresses` | `sellers` | 1 to 0..many | A seller may reference zero or one address; an address may be referenced by multiple seller profiles. |
| `buyers` | `item_requests` | 1 to many (1:M) | Each item request belongs to one buyer; a buyer can submit multiple requests. |
| `sellers` | `stores` | 1 to many | Each store belongs to one seller; a seller can own multiple stores. |
| `addresses` | `stores` | 1 to 0..1 | Each store must reference one address; an address record can be used by at most one store. |
| `sellers` | `products` | 1 to many | Each product belongs to one seller; a seller can create multiple products. |
| `stores` | `listings` | 1 to 0..many | A listing may have no store or one store; a store can have multiple listings. |
| `products` | `listings` | 1 to 0..many | A listing may have no product link or one product; a product can appear in multiple listings. |
| `listings` | `orders` | 1 to many | Each order references one listing; a listing can be referenced by multiple orders. |

`notifications` and `event_log` have no declared foreign keys to the other tables.

**Store and address relationship:** The relationship between `stores` and `addresses` is one-to-zero-or-one (1:0..1) because `stores.address_id` is both a foreign key and UNIQUE. Each store must have one address, while an address can be associated with at most one store.

## 5. Primary Keys, Foreign Keys, and Other Constraints

### 5.1 Primary keys

| Table | Primary key |
|---|---|
| `users` | `id` |
| `addresses` | `id` |
| `buyers` | `user_id` |
| `sellers` | `user_id` |
| `stores` | `id` |
| `products` | `id` |
| `item_requests` | `id` |
| `listings` | `id` |
| `orders` | `id` |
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
| `fk_item_requests_buyer` | `item_requests.buyer_user_id` | `buyers.user_id` |
| `fk_stores_address` | `stores.address_id` | `addresses.id` |
| `fk_products_seller` | `products.seller_user_id` | `sellers.user_id` |
| `fk_listings_store` | `listings.store_id` | `stores.id` |
| `fk_listings_product` | `listings.product_id` | `products.id` |
| `fk_orders_listing` | `orders.listing_id` | `listings.id` |

### 5.3 Check, unique, and enum constraints

| Table | Constraint / column | Rule |
|---|---|---|
| `users` | `chk_users_role` | Role must be `buyer` or `seller`. |
| `users` | `username` | Must be unique. |
| `users` | `email` | Must be unique when a non-NULL value is supplied. |
| `products` | `chk_products_category` | Category must be `Vegetables`, `Fruit`, `Bakery`, or `Preserves`. |
| `stores` | `address_id` | Must be unique. |
| `orders` | `status` | Must be one of the five declared ENUM values. |
| `orders` | `chk_orders_quantity` | Quantity must be greater than zero. |
| `notifications` | `severity` | Must be one of the four declared ENUM values. |
| `item_requests` | `chk_item_requests_status` | Status must be `open`, `fulfilled`, or `cancelled`. |
| `item_requests` | `chk_item_requests_quantity` | Quantity must be greater than zero. |
| `item_requests` | `chk_item_requests_price` | Maximum unit price must be NULL or greater than zero. |
| `stores` | `address_id` | Foreign key referencing `addresses.id`; must be NOT NULL and UNIQUE. |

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
| User profiles | Buyer and seller profiles must reference an existing user. Each profile table allows one profile per user. | Ensure the profile type matches `users.role`; prevent a user from having both profiles if that is not allowed by the business rules. |
| Address ownership | Every address references an existing user. | Ensure a buyer, seller, or store only references an address owned by the appropriate user/seller. |
| Store and product ownership | A store references a seller; a product references a seller. | When a listing references both a store and product, ensure they belong to the same seller. |
| Listing price | `price` is required. | Validate that price is greater than zero if required by the business rules. |
| Listing quantity | `quantity` is required and defaults to zero. | Validate that quantity is not negative and that stock changes are handled safely. |
| Order quantity | Quantity must be greater than zero. | Validate stock availability and permitted order status transitions. |
| Buyer on an order | A buyer name is required. | The schema does not link an order to a buyer record. Add or validate buyer identity in application logic if required. |
| Notifications | Required type, message, and severity are stored. | The schema does not enforce one notification per event or link a notification to a user/event. |
| Event logging | Event ID is unique; event occurrence time is indexed. | Ensure consumers handle duplicate deliveries and failures appropriately. |

**Referential actions:** The foreign-key declarations do not specify explicit `ON DELETE` or `ON UPDATE` actions. Review the database's InnoDB behaviour and the application's deletion/update requirements before relying on a particular cascade behaviour.

## 8. Notes for Developers and Testers

The schema can be used to derive database and integration tests. Useful checks include:

- Creating a user with a valid role and rejecting an invalid role.
- Preventing duplicate usernames and duplicate non-NULL email addresses.
- Creating buyer and seller profiles only for existing users.
- Rejecting a store whose seller does not exist.
- Rejecting a product whose seller does not exist.
- Allowing a listing to have a nullable `store_id` or `product_id`.
- Rejecting a listing that references a non-existent store or product.
- Rejecting an order with a non-existent listing or a quantity less than or equal to zero.
- Accepting only the declared order statuses and notification severities.
- Preventing duplicate `event_id` values in `event_log`.
- Verifying that event consumers update order and notification records as expected.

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
