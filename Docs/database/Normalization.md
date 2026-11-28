# Normalization

## 1. Purpose

The database design applies the 1NF, 2NF and 3NF principles to reduce repeated data and avoid insertion, update and deletion anomalies.

`A → B` means that one value of A determines one value of B.

Relevant functional dependencies include:

- USERS: ID → USERNAME, PASSWORD_HASH, EMAIL, ROLE, IS_ACTIVE, CREATED_AT.
- LISTINGS: ID → STORE_ID, TITLE, DESCRIPTION, IS_ACTIVE, CREATED_AT.
- PRODUCTS: ID → LISTING_ID, NAME, DESCRIPTION, CATEGORY, PRICE, UNIT, BEST_BEFORE.
- ORDERS: ID → BUYER_USER_ID, STORE_ID, BUYER_NAME, TOTAL_AMOUNT, STATUS.
- ORDER_ITEMS: (ORDER_ID, PRODUCT_ID) → PRODUCT_NAME, QUANTITY, UNIT_PRICE, UNIT.
- SHOPPING_CART_ITEMS: (BUYER_USER_ID, PRODUCT_ID) → QUANTITY.
- ADDRESSES: ID → OWNER_USER_ID, STREET, CITY, PROVINCE, POSTAL_CODE, COUNTRY.

## 2. First Normal Form

The operational relations store one value per attribute and use primary keys to identify records.

An order does not store a product list such as "Carrots, Apples" in one column. Each product ordered is stored as a separate ORDER_ITEMS row.

Similarly:

- SHOPPING_CART_ITEMS stores one product per buyer/product pair.
- ADDRESSES separates street, city, province, postal code and country.

This avoids repeating groups such as PRODUCT_1, PRODUCT_2 and PRODUCT_3, and allows any number of related rows.

## 3. Second Normal Form

A relation must first satisfy 1NF. Each non-key attribute must depend on the whole candidate key, rather than only part of it.

ORDER_ITEMS uses the composite key (ORDER_ID, PRODUCT_ID).

- QUANTITY describes a particular product within a particular order.
- BUYER_USER_ID and order STATUS depend on ORDER_ID alone, so they are stored in ORDERS.
- Current product details, such as CATEGORY, depend on PRODUCT_ID, so they are stored in PRODUCTS.

SHOPPING_CART_ITEMS uses (BUYER_USER_ID, PRODUCT_ID).
Its QUANTITY depends on the complete pair. Buyer account information remains in USERS and product details remain in PRODUCTS.

These separations prevent account and catalog information from being repeated in every order or cart item.

## 4. Third Normal Form

A relation must first satisfy 1NF, 2NF. Non-key attributes should not depend on other non-key attributes.

For example:

PRODUCT_ID → LISTING_ID → STORE_ID

PRODUCTS stores LISTING_ID, while LISTINGS stores STORE_ID.
PRODUCTS does not also repeat STORE_ID or the current store name.

Similarly:

BUYER_USER_ID → ADDRESS_ID → address components

BUYERS stores ADDRESS_ID, while ADDRESSES stores the address components. Updating an address does not require updating every order or cart item.

## 5. Further normalization decisions

The decisions below cover the remaining places where a normalization issue existed or could have existed. Tables with a single-column key and only attributes of that row (for example LISTINGS, ITEM_REQUESTS and NOTIFICATIONS) satisfy 3NF directly.

### 5.1 Reviews belong to an order (3NF)

REVIEWS(ID, ORDER_ID, RATING, COMMENT, CREATED_AT, UPDATED_AT)

A review is written for one completed order. If REVIEWS also stored the buyer and the store, there would be a transitive dependency: ID → ORDER_ID, and ORDER_ID → BUYER_USER_ID, STORE_ID (from ORDERS). The buyer and store could then disagree with the order. REVIEWS therefore stores only ORDER_ID (unique: one review per order), and the reviewer and the reviewed store are obtained by joining ORDERS. Migration `008_reviews_by_order.sql` moved the earlier store-based reviews to this design.

### 5.2 Sale prices are calculated, not stored (3NF)

PRODUCT_ID → PRICE and PRODUCT_ID → PROMOTION → DISCOUNT_PERCENT, so the sale price depends on the promotion as well as the product. Storing a SALE_PRICE column in PRODUCTS would be a transitive dependency and would go stale whenever a promotion changes. It is calculated in queries instead (operations 06, 07 and 19 in `database/sql_operations_queries.sql`). PROMOTIONS stores DISCOUNT_PERCENT, with PRODUCT_ID unique (one promotion per product).

### 5.3 Role-specific attributes are in subtype tables

USERS holds only what every account has. Attributes that apply to one role are in the specialization tables: SELLERS (DISPLAY_NAME, ADDRESS_ID), BUYERS (ADDRESS_ID) and ADMINS. Keeping them in USERS would leave them NULL for most rows and make them depend on the role rather than only on the user.

### 5.4 Report–order links and JSON columns (1NF)

The many-to-many link between reports and the orders they summarize is the REPORT_ORDERS table (REPORT_ID, ORDER_ID), not a list of order ids in one column. Two columns store JSON: EVENT_LOG.PAYLOAD (an event exactly as it was published) and REPORTS.REPORT_DATA (a saved report result). Both are recorded as single, opaque values for auditing and history; they are never filtered, joined or updated by their contents, and every fact the application queries is stored in ordinary columns.

### 5.5 Values stored deliberately (historical facts)

A few columns copy a value that also exists elsewhere. Each records a fact at a point in time, so it depends on its own key and is not a partial or transitive dependency:

| Column | Why it is stored |
| --- | --- |
| ORDER_ITEMS.PRODUCT_NAME, UNIT, UNIT_PRICE | The product as sold: its name, unit and sale price when the order was placed. They depend on the whole key (the product in this order), while PRODUCTS holds the current values, which can change later |
| ORDERS.BUYER_NAME | The buyer's name when the order was placed |
| ORDERS.TOTAL_AMOUNT | The amount agreed at checkout, equal to the sum of the order's line totals; the seed tests check this for every order |
| BILLING.TOTAL_AMOUNT | The amount on the receipt when it was issued |
| DELIVERIES.PICKUP_STORE_NAME, PICKUP_ADDRESS | Where the order was to be picked up, even if the store later changes |

If these were read live from USERS, STORES or PRODUCTS, editing a store or product would silently change past orders and receipts.

### 5.6 Result

All 23 tables are in 3NF: every non-key attribute depends on the key, the whole key and nothing but the key, apart from the historical values above, which are facts about the order or receipt they belong to. The database enforces this structure with primary keys, foreign keys, unique keys and CHECK constraints, tested in [database-tests.md](database-tests.md).

