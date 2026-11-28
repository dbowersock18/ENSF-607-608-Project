# Database Tests and Results

Database test cases for ENSF 608. They run SQL directly against the MySQL test database loaded with `database/schema.sql` and `database/seed.sql`, so they test the database itself rather than the application's input checks. Each invalid case asserts the exact MySQL error code, which proves the intended rule rejected the data.

- Constraint and operation tests: [`backend/tests/integration/test_database.py`](../../backend/tests/integration/test_database.py)
- Seed data consistency tests: [`backend/tests/integration/test_seed.py`](../../backend/tests/integration/test_seed.py)
- Run them with: `cd backend && uv run pytest tests/integration/test_database.py tests/integration/test_seed.py -v`

**Result:** 40 passed, 0 failed (run on November 27, 2026).

## Constraints and operations (`test_database.py`)

| ID | Rule | Test case | Expected | Result |
|---|---|---|---|---|
| DB-01 | Valid data | Valid product and review rows are accepted | Accepted | ✅ Passed |
| DB-02 | Foreign key | Product for a listing that does not exist | Rejected (1452) | ✅ Passed |
| DB-03 | Foreign key | Order item for an order that does not exist | Rejected (1452) | ✅ Passed |
| DB-04 | Foreign key | Review of an order that does not exist | Rejected (1452) | ✅ Passed |
| DB-05 | Foreign key | Store owned by a buyer (not a seller) | Rejected (1452) | ✅ Passed |
| DB-06 | Foreign key | Delete a store that has listings and orders | Rejected (1451) | ✅ Passed |
| DB-07 | Foreign key | Delete a product that appears in orders | Rejected (1451) | ✅ Passed |
| DB-08 | Foreign key | Delete an order with items, a receipt, a payment and a review | Rejected (1451) | ✅ Passed |
| DB-09 | Unique / primary key | Second account with username demo_alex | Rejected (1062) | ✅ Passed |
| DB-10 | Unique / primary key | Second review of the same order | Rejected (1062) | ✅ Passed |
| DB-11 | Unique / primary key | Second promotion for the same product | Rejected (1062) | ✅ Passed |
| DB-12 | Unique / primary key | Second inventory row for the same product | Rejected (1062) | ✅ Passed |
| DB-13 | Unique / primary key | Second pickup record for the same order | Rejected (1062) | ✅ Passed |
| DB-14 | Unique / primary key | Same product twice in one order | Rejected (1062) | ✅ Passed |
| DB-15 | Unique / primary key | Two carts for the same buyer | Rejected (1062) | ✅ Passed |
| DB-16 | CHECK constraint | Product price of -1 | Rejected (3819) | ✅ Passed |
| DB-17 | CHECK constraint | Product category 'Household' | Rejected (3819) | ✅ Passed |
| DB-18 | CHECK constraint | Available stock of -1 | Rejected (3819) | ✅ Passed |
| DB-19 | CHECK constraint | Review rating of 6 | Rejected (3819) | ✅ Passed |
| DB-20 | CHECK constraint | Promotion discount of 100% | Rejected (3819) | ✅ Passed |
| DB-21 | CHECK constraint | Order item quantity of 0 | Rejected (3819) | ✅ Passed |
| DB-22 | CHECK constraint | User role 'superuser' | Rejected (3819) | ✅ Passed |
| DB-23 | CHECK constraint | Item request status 'lost' | Rejected (3819) | ✅ Passed |
| DB-24 | CHECK constraint | Card payment without its last 4 digits | Rejected (3819) | ✅ Passed |
| DB-25 | ENUM | Order status 'shipped' (not a declared value) | Rejected (1265) | ✅ Passed |
| DB-26 | NOT NULL | Order without a buyer name | Rejected (1048) | ✅ Passed |
| DB-27 | SQL operations | All 27 operations and both stored procedures run; the rolled-back changes leave the data unchanged | Pass | ✅ Passed |

## Seed data consistency (`test_seed.py`)

| ID | Test case | Result |
|---|---|---|
| SEED-01 | Enough rows in every main table (20+ users, 8+ stores, 50+ products, 40+ orders) | ✅ Passed |
| SEED-02 | Every category, order/payment/request status and 6+ cities; six weeks of history | ✅ Passed |
| SEED-03 | No order left 'placed' | ✅ Passed |
| SEED-04 | Each order total equals the sum of its line totals | ✅ Passed |
| SEED-05 | Every order item belongs to the order's store | ✅ Passed |
| SEED-06 | Reserved stock equals the quantities of the reserved orders | ✅ Passed |
| SEED-07 | Each completed order has one receipt at the order total, and a pickup time | ✅ Passed |
| SEED-08 | Each payment's status matches its order; only the last 4 card digits are stored | ✅ Passed |
| SEED-09 | Every review is for a completed order and written after it | ✅ Passed |
| SEED-10 | Best-before dates are relative to today; a few are near their date | ✅ Passed |
| SEED-11 | Every account uses the demo password; one account is deactivated | ✅ Passed |
| SEED-12 | Demo accounts log in and see their orders and receipts | ✅ Passed |
| SEED-13 | Marketplace hides past-date, inactive, closed-store and sold-out products | ✅ Passed |

Error codes: 1452 foreign key (the referenced row does not exist), 1451 foreign key (the row is still referenced), 1062 duplicate unique or primary key, 3819 CHECK constraint, 1265 value not in the ENUM, 1048 NOT NULL.
