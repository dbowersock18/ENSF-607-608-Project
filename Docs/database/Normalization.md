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
