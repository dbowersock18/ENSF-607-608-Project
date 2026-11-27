# Logical Model

## 1. Notation

- Underlined attributes form the primary key.
- Multiple underlined attributes form one composite primary key.
- `#` identifies a foreign key.
- All attributes are NOT NULL unless marked nullable.


## 2. Relational Schema

### 2.1 USERS

USERS(<u>ID</u>, USERNAME, PASSWORD_HASH, EMAIL, ROLE, IS_ACTIVE, CREATED_AT)

- ID → INT, primary key.
- USERNAME → VARCHAR(32), UNIQUE.
- PASSWORD_HASH → VARCHAR(255), stores a password hash.
- EMAIL → VARCHAR(254), nullable, UNIQUE when provided.
- ROLE → VARCHAR(10), one of 'buyer', 'seller', 'admin'; default 'buyer'.
- IS_ACTIVE → BOOLEAN, default TRUE.
- CREATED_AT → DATETIME, default current timestamp.

### 2.2 ADDRESSES

ADDRESSES(<u>ID</u>, OWNER_USER_ID#, STREET, CITY, PROVINCE, POSTAL_CODE, COUNTRY)

- ID → INT, primary key.
- OWNER_USER_ID# → INT, refers to USERS.ID.
- STREET → VARCHAR(255).
- CITY → VARCHAR(100).
- PROVINCE → VARCHAR(20), default 'AB'.
- POSTAL_CODE → VARCHAR(10), nullable.
- COUNTRY → VARCHAR(20), default 'Canada'.

### 2.3 BUYERS

BUYERS(<u>USER_ID#</u>, ADDRESS_ID#)

- USER_ID# → INT, primary key; refers to USERS.ID.
- ADDRESS_ID# → INT, nullable; refers to ADDRESSES.ID.

### 2.4 SELLERS

SELLERS(<u>USER_ID#</u>, DISPLAY_NAME, ADDRESS_ID#)

- USER_ID# → INT, primary key; refers to USERS.ID.
- DISPLAY_NAME → VARCHAR(100), nullable.
- ADDRESS_ID# → INT, nullable; refers to ADDRESSES.ID.

### 2.5 ADMINS

ADMINS(<u>ID</u>, USER_ID#, CREATED_AT)

- ID → INT, primary key.
- USER_ID# → INT, UNIQUE; refers to USERS.ID.
- CREATED_AT → DATETIME, default current timestamp.

### 2.6 STORES

STORES(<u>ID</u>, SELLER_USER_ID#, NAME, DESCRIPTION, ADDRESS_ID#, IS_ACTIVE, CREATED_AT)

- ID → INT, primary key.
- SELLER_USER_ID# → INT, refers to SELLERS.USER_ID.
- NAME → VARCHAR(100).
- DESCRIPTION → TEXT, nullable.
- ADDRESS_ID# → INT, UNIQUE; refers to ADDRESSES.ID.
- IS_ACTIVE → BOOLEAN, default TRUE.
- CREATED_AT → DATETIME, default current timestamp.

### 2.7 LISTINGS

LISTINGS(<u>ID</u>, STORE_ID#, TITLE, DESCRIPTION, IS_ACTIVE, CREATED_AT)

- ID → INT, primary key.
- STORE_ID# → INT, refers to STORES.ID.
- TITLE → VARCHAR(200).
- DESCRIPTION → TEXT, nullable.
- IS_ACTIVE → BOOLEAN, default TRUE.
- CREATED_AT → DATETIME, default current timestamp.

### 2.8 PRODUCTS

PRODUCTS(<u>ID</u>, LISTING_ID#, NAME, DESCRIPTION, CATEGORY, PRICE, UNIT, BEST_BEFORE, BEST_BEFORE_ALERT_FOR, IS_ACTIVE, CREATED_AT)

- ID → INT, primary key.
- LISTING_ID# → INT, refers to LISTINGS.ID.
- NAME → VARCHAR(200).
- DESCRIPTION → TEXT, nullable.
- CATEGORY → VARCHAR(50), one of 'Vegetables', 'Fruit', 'Bakery', 'Preserves'.
- PRICE → DECIMAL(10,2), must be >= 0.
- UNIT → VARCHAR(20).
- BEST_BEFORE → DATE, nullable.
- BEST_BEFORE_ALERT_FOR → DATE, nullable; alert bookkeeping information.
- IS_ACTIVE → BOOLEAN, default TRUE.
- CREATED_AT → DATETIME, default current timestamp.

### 2.9 INVENTORY

INVENTORY(<u>ID</u>, PRODUCT_ID#, QUANTITY_AVAILABLE, QUANTITY_RESERVED, LAST_UPDATED)

- ID → INT, primary key.
- PRODUCT_ID# → INT, UNIQUE; refers to PRODUCTS.ID.
- QUANTITY_AVAILABLE → DECIMAL(10,3), must be >= 0; default 0.
- QUANTITY_RESERVED → DECIMAL(10,3), must be >= 0; default 0.
- LAST_UPDATED → DATETIME, defaults to and refreshes with the current timestamp.

### 2.10 SHOPPING_CARTS

SHOPPING_CARTS(<u>ID</u>, BUYER_USER_ID#, CREATED_AT)

- ID → INT, primary key.
- BUYER_USER_ID# → INT, UNIQUE; refers to BUYERS.USER_ID.
- CREATED_AT → DATETIME, default current timestamp.

### 2.11 SHOPPING_CART_ITEMS

SHOPPING_CART_ITEMS(<u>BUYER_USER_ID#</u>, <u>PRODUCT_ID#</u>, QUANTITY)

- BUYER_USER_ID# → INT, refers to BUYERS.USER_ID and SHOPPING_CARTS.BUYER_USER_ID.
- PRODUCT_ID# → INT, refers to PRODUCTS.ID.
- QUANTITY → DECIMAL(10,3), must be > 0.

### 2.12 PROMOTIONS

PROMOTIONS(<u>ID</u>, PRODUCT_ID#, DISCOUNT_PERCENT, IS_ACTIVE, CREATED_AT)

- ID → INT, primary key.
- PRODUCT_ID# → INT, UNIQUE; refers to PRODUCTS.ID.
- DISCOUNT_PERCENT → DECIMAL(5,2), must be > 0 and < 100.
- IS_ACTIVE → BOOLEAN, default TRUE.
- CREATED_AT → DATETIME, default current timestamp.

### 2.13 ITEM_REQUESTS

ITEM_REQUESTS(<u>ID</u>, BUYER_USER_ID#, ITEM_NAME, DESCRIPTION, QUANTITY, UNIT, MAX_UNIT_PRICE, STATUS, CREATED_AT, UPDATED_AT)

- ID → INT, primary key.
- BUYER_USER_ID# → INT, refers to BUYERS.USER_ID.
- ITEM_NAME → VARCHAR(200).
- DESCRIPTION → TEXT, nullable.
- QUANTITY → DECIMAL(10,3), must be > 0.
- UNIT → VARCHAR(20).
- MAX_UNIT_PRICE → DECIMAL(10,2), nullable; must be > 0 when supplied.
- STATUS → VARCHAR(10), one of 'open', 'fulfilled', 'cancelled'; default 'open'.
- CREATED_AT → DATETIME, default current timestamp.
- UPDATED_AT → DATETIME, defaults to and refreshes with the current timestamp.

### 2.14 ORDERS

ORDERS(<u>ID</u>, BUYER_USER_ID#, STORE_ID#, TOTAL_AMOUNT, BUYER_NAME, STATUS, STATUS_REASON, STOCK_RESERVED, CREATED_AT, UPDATED_AT, RESERVED_AT, RESERVATION_EXPIRES_AT)

- ID → INT, primary key.
- BUYER_USER_ID# → INT, refers to BUYERS.USER_ID.
- STORE_ID# → INT, refers to STORES.ID.
- TOTAL_AMOUNT → DECIMAL(20,2), must be >= 0.
- BUYER_NAME → VARCHAR(100), recorded when the Order is placed.
- STATUS → ENUM('placed', 'reserved', 'completed', 'cancelled', 'expired', 'payment-failed'); default 'placed'.
- STATUS_REASON → VARCHAR(255), nullable.
- STOCK_RESERVED → BOOLEAN, default FALSE.
- CREATED_AT → DATETIME, default current timestamp.
- UPDATED_AT → DATETIME, defaults to and refreshes with the current timestamp.
- RESERVED_AT → DATETIME, nullable.
- RESERVATION_EXPIRES_AT → DATETIME, nullable.

### 2.15 ORDER_ITEMS

ORDER_ITEMS(<u>ORDER_ID#</u>, <u>PRODUCT_ID#</u>, PRODUCT_NAME, QUANTITY, UNIT_PRICE, UNIT)

- ORDER_ID# → INT, refers to ORDERS.ID.
- PRODUCT_ID# → INT, refers to PRODUCTS.ID.
- PRODUCT_NAME → VARCHAR(200), name recorded when ordering.
- QUANTITY → DECIMAL(10,3), must be > 0.
- UNIT_PRICE → DECIMAL(10,2), must be >= 0; price recorded when ordering.
- UNIT → VARCHAR(20), unit recorded when ordering.

### 2.16 BILLING

BILLING(<u>ORDER_ID#</u>, TOTAL_AMOUNT, ISSUED_AT)

- ORDER_ID# → INT, primary key; refers to ORDERS.ID.
- TOTAL_AMOUNT → DECIMAL(20,2), must be >= 0.
- ISSUED_AT → DATETIME, default current timestamp.

### 2.17 DELIVERIES

DELIVERIES(<u>ID</u>, ORDER_ID#, METHOD, PICKUP_STORE_NAME, PICKUP_ADDRESS, PICKED_UP_AT)

- ID → INT, primary key.
- ORDER_ID# → INT, UNIQUE; refers to ORDERS.ID.
- METHOD → VARCHAR(10), default 'pickup'.
- PICKUP_STORE_NAME → VARCHAR(100), stored pickup-location snapshot.
- PICKUP_ADDRESS → VARCHAR(512), stored pickup-address snapshot.
- PICKED_UP_AT → DATETIME(6), nullable.

### 2.18 REVIEWS

REVIEWS(<u>ID</u>, ORDER_ID#, RATING, COMMENT, CREATED_AT, UPDATED_AT)

- ID → INT, primary key.
- ORDER_ID# → INT, UNIQUE; refers to ORDERS.ID. The reviewer and the reviewed store are the order's buyer and store.
- RATING → INT, must be between 1 and 5.
- COMMENT → TEXT, nullable.
- CREATED_AT → DATETIME, default current timestamp.
- UPDATED_AT → DATETIME, defaults to and refreshes with the current timestamp.

### 2.19 REPORTS

REPORTS(<u>ID</u>, REPORT_TYPE, GENERATED_BY_USER_ID#, GENERATED_AT, REPORT_DATA)

- ID → INT, primary key.
- REPORT_TYPE → VARCHAR(40).
- GENERATED_BY_USER_ID# → INT, refers to USERS.ID.
- GENERATED_AT → DATETIME, default current timestamp.
- REPORT_DATA → JSON, stores the generated result snapshot.

### 2.20 REPORT_ORDERS

REPORT_ORDERS(<u>REPORT_ID#</u>, <u>ORDER_ID#</u>)

- REPORT_ID# → INT, refers to REPORTS.ID.
- ORDER_ID# → INT, refers to ORDERS.ID.

### 2.21 NOTIFICATIONS

NOTIFICATIONS(<u>ID</u>, USER_ID#, EVENT_ID, TYPE, TITLE, MESSAGE, LINK, SEVERITY, IS_READ, CREATED_AT)

- ID → INT, primary key.
- USER_ID# → INT, refers to USERS.ID.
- EVENT_ID → CHAR(36), event correlation identifier.
- TYPE → VARCHAR(50).
- TITLE → VARCHAR(120), default empty string.
- MESSAGE → VARCHAR(500).
- LINK → VARCHAR(255), nullable.
- SEVERITY → ENUM('neutral', 'good', 'warning', 'critical'); default 'neutral'.
- IS_READ → BOOLEAN, default FALSE.
- CREATED_AT → DATETIME, default current timestamp.

### 2.22 EVENT_LOG

EVENT_LOG(<u>EVENT_ID</u>, NAME, PAYLOAD, OCCURRED_AT, RECORDED_AT)

- EVENT_ID → CHAR(36), primary key.
- NAME → VARCHAR(50).
- PAYLOAD → JSON.
- OCCURRED_AT → DATETIME(6).
- RECORDED_AT → DATETIME(6), default current timestamp.

### 2.23 PAYMENTS

PAYMENTS(<u>ORDER_ID#</u>, METHOD, STATUS, CARD_BRAND, CARD_LAST4, GATEWAY_TOKEN, FAILURE_REASON, CREATED_AT, UPDATED_AT)

- ORDER_ID# → INT, primary key; refers to ORDERS.ID.
- METHOD → ENUM('card', 'pickup').
- STATUS → ENUM('pending', 'paid', 'declined', 'refunded', 'cancelled', 'pay_at_pickup').
- CARD_BRAND → VARCHAR(20), nullable.
- CARD_LAST4 → CHAR(4), nullable.
- GATEWAY_TOKEN → VARCHAR(64), nullable.
- FAILURE_REASON → VARCHAR(255), nullable.
- CREATED_AT → DATETIME, default current timestamp.
- UPDATED_AT → DATETIME, defaults to and refreshes with the current timestamp.


## 3. Additional Business Constraints

- Each address record belongs to one User.
- Each Store references one address record.
- A new Listing contains at least one Product.
- A new Product receives an Inventory record.
- Available inventory quantity excludes reserved quantity.
- An Order contains at least one item, and all items belong to its Store.
- Order totals are calculated from saved sale prices and quantities.
- Inventory reservation, release, and completion must be transactional.
- Billing is created when an Order is completed.
- A Buyer has zero or one saved current Cart. Each saved Cart belongs to one Buyer.
- Reports are currently calculated on request; REPORTS and REPORT_ORDERS are defined for storing report snapshots but are not yet written by the application.
- Each Payment belongs to exactly one Order.
- A Review belongs to exactly one completed Order, and an Order has at most one Review; only the Order's Buyer may write it.

