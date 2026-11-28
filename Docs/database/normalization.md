# Normalization

How the Virtual Farmers Market schema (`database/schema.sql`, 23 tables) satisfies First, Second and Third Normal Form. Following the project brief, this document covers the decisions where a normalization issue existed or could have existed, rather than repeating the same argument for every table. Tables with a single-column surrogate key and only attributes of that row (for example `listings`, `item_requests`, `notifications`) satisfy 3NF directly: every attribute depends on the key and nothing else.

Notation: `A → B` means A functionally determines B.

## First Normal Form (1NF)

Every column holds one atomic value and every table has a primary key. Repeating groups and multivalued attributes from the conceptual model became their own tables:

| Conceptual model | Problem if stored in one table | Relational design |
| --- | --- | --- |
| A user's **Address** (composite and multivalued: a user can own several addresses) | Several addresses per user, each with several parts, cannot fit in one atomic column | `addresses` table, one row per address, with separate `street`, `city`, `province`, `postal_code` and `country` columns; `owner_user_id` → `users` |
| An order **contains** many products | A list of products and quantities in one order row is a repeating group | `order_items`, one row per product in the order, key (`order_id`, `product_id`) |
| A shopping cart **contains** many products | Same repeating group | `shopping_cart_items`, key (`buyer_user_id`, `product_id`) |
| A report **summarizes** many orders | A list of order ids in one column | `report_orders`, key (`report_id`, `order_id`) |

Two columns store JSON: `event_log.payload` (the event exactly as it was published) and `reports.report_data` (a saved report result). Both are recorded as single, opaque values for auditing and history. They are never filtered, joined or updated by their contents, and every fact the application queries is stored in ordinary columns elsewhere.

## Second Normal Form (2NF)

2NF only concerns tables with a composite primary key, where a non-key attribute could depend on part of the key.

**`order_items` (`order_id`, `product_id`)**
- `order_id, product_id → quantity, unit_price, product_name, unit`
- `product_name`, `unit` and `unit_price` might look like partial dependencies on `product_id` alone. They are not: they record the product's name, unit and **sale price at the time of that order** (after any promotion). The product's current values are stored in `products`, and they can change after the order (a new price, a promotion ending), while the order line must not. So these attributes depend on the whole key, the product *in this order*, and the table is in 2NF. Storing them also keeps receipts correct after a product changes.

**`shopping_cart_items` (`buyer_user_id`, `product_id`)**
- `buyer_user_id, product_id → quantity`. The only non-key attribute depends on the whole key. Product details are not copied; they are read from `products`.

**`report_orders` (`report_id`, `order_id`)** has no non-key attributes, so no partial dependency is possible.

## Third Normal Form (3NF)

3NF removes transitive dependencies: non-key attributes that depend on another non-key attribute instead of the key.

### Reviews belong to an order, not to a buyer and a store

`reviews(id, order_id, rating, comment, created_at, updated_at)`

A review is written for one completed order. If `reviews` also stored the buyer and the store, there would be a transitive dependency: `id → order_id`, and `order_id → buyer_user_id, store_id` (from `orders`). The buyer and store could then disagree with the order. The table therefore stores only `order_id` (unique: one review per order), and the reviewer and the reviewed store are obtained by joining `orders`. A store's reviews and rating are the reviews of its orders (migration `008_reviews_by_order.sql` moved the earlier store-based reviews to this design).

### Addresses are not repeated in stores and profiles

Storing street, city and province in `stores` would create `stores.id → address fields`, a group of attributes that depends on the address rather than the store, and would be repeated for buyers and sellers too. All address attributes live in `addresses`. `stores.address_id` (unique: one store per address), `buyers.address_id` and `sellers.address_id` refer to it.

### Sale prices are calculated, not stored

A product's sale price depends on its price and its active promotion: `product_id → price`, `product_id → promotion → discount_percent`, so `sale_price = price × (1 − discount_percent / 100)`. Storing `sale_price` in `products` would be a transitive dependency on the promotion and would go stale when a promotion changes. It is calculated in queries instead (see operations 06, 07 and 19 in `database/sql_operations_queries.sql`); `promotions` holds `discount_percent` with `product_id` unique (one promotion per product).

### Role-specific attributes are in subtype tables

`users` holds only what every account has (username, password hash, email, role, active flag). Attributes that apply to one role are in the specialization tables: `sellers.display_name` and `address_id`, `buyers.address_id`, and `admins`. Otherwise these columns would be NULL for most rows, and depend on the role rather than only on the user.

### Stock and payments are separate one-to-one tables

`inventory` (one row per product, `product_id` unique) and `payments` (one row per order, keyed by `order_id`) depend only on their product or order. They are separate because they are updated by different parts of the system (the event consumers that reserve stock and charge cards), not because of a dependency problem. Card payments keep only the brand and last four digits; nothing that can be derived from another column is stored.

## Values stored deliberately (historical facts)

A few columns copy a value that also exists elsewhere. Each records a fact **at a point in time**, so it depends on its own key and is not a transitive dependency:

| Column | Why it is stored |
| --- | --- |
| `orders.buyer_name` | The buyer's name when the order was placed |
| `orders.total_amount` | The amount agreed at checkout. It equals the sum of the order's line totals at that time; the seed tests check this for every order (`test_order_totals_match_their_items`) |
| `billing.total_amount` | The amount on the receipt when it was issued |
| `deliveries.pickup_store_name`, `pickup_address` | Where the order was to be picked up, even if the store later changes its name or address |
| `order_items.product_name`, `unit`, `unit_price` | The product as sold (see 2NF above) |

If these were read live from `users`, `stores` or `products`, editing a store or product would silently change past orders and receipts.

## Result

All 23 tables are in 3NF. Every non-key attribute depends on the key, the whole key, and nothing but the key, apart from the documented historical values above, which are facts about the order or receipt they belong to. The database enforces the resulting structure with primary keys, foreign keys, unique keys and CHECK constraints, tested in [database-tests.md](database-tests.md).
