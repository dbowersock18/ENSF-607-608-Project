# Integration Test Results

**Virtual Farmers Market | November 26, 2026**

## Completed scenarios

The following 21 scenarios are marked Passed in the integration test matrix. Evidence is limited to the tested behavior listed below.

| Test ID | Verified functionality | Existing test evidence | Status |
|---|---|---|---|
| INT-USER-001 | Buyer registration; related registration checks | `backend/tests/api/test_auth.py::test_register_buyer_successfully` | 🟢 Passed |
| INT-01 | Authentication, tokens, invalid credentials and inactive accounts; 17 tests reported | `backend/tests/api/test_auth.py` | 🟢 Passed |
| INT-BUYER-001 | Buyer cannot create seller listing | `backend/tests/api/test_integration_permissions.py::test_buyer_cannot_create_listing` | 🟢 Passed |
| INT-SELLER-001 | Listing ownership and cross-seller modification protection | `backend/tests/api/test_integration_permissions.py::test_another_seller_cannot_update_listing` | 🟢 Passed |
| INT-02 | Listing creation and validation | `backend/tests/api/test_event_endpoints.py`, `backend/tests/api/test_listing_validation.py` | 🟢 Passed |
| INT-03 | Cart persistence, invalid products, duplicates and buyer isolation | `backend/tests/api/test_shopping_cart.py`: `test_buyer_can_save_products_to_cart`, `test_buyer_can_retrieve_saved_cart`, `test_buyer_cannot_save_nonexistent_product_to_cart`, `test_cart_rejects_duplicate_products`, `test_buyers_have_separate_carts` | 🟢 Passed |
| INT-04 | Order accepted and reserved | `backend/tests/api/test_event_endpoints.py::test_place_order_is_accepted_then_reserved` | 🟢 Passed |
| INT-05 | Seller registration and profile creation | `backend/tests/api/test_auth.py::test_register_seller_creates_seller_profile` | 🟢 Passed |
| INT-06 | Non-admin access rejected | `backend/tests/api/test_admin_orders.py::test_non_admins_get_403` | 🟢 Passed |
| INT-07 | Product API retrieval and details | `backend/tests/api/test_product_catalog.py` | 🟢 Passed |
| INT-08 | Inventory reservation, insufficient stock, cancellation and completion | `backend/tests/api/test_order_lifecycle.py`, `backend/tests/api/test_event_endpoints.py` | 🟢 Passed |
| INT-09 | Store and seller associations | `backend/tests/api/test_product_catalog.py` | 🟢 Passed |
| INT-10 | Sale price and discounted checkout | `backend/tests/api/test_product_catalog.py::test_promotion_sets_sale_price_and_on_sale`, `backend/tests/api/test_product_catalog.py::test_checkout_charges_the_promotion_price` | 🟢 Passed |
| INT-11 | Invalid discounts, duplicate promotions, deactivation and ownership; six cases reported passed | `backend/tests/api/test_promotions.py` | 🟢 Passed |
| INT-12 | Order and item persistence and retrieval | `backend/tests/api/test_order_lifecycle.py::test_order_and_items_are_persisted_and_retrievable`, `backend/tests/api/test_order_lifecycle.py::test_completing_an_order_creates_its_receipt` | 🟢 Passed |
| INT-13 | Order privacy and cancellation authorization | `backend/tests/api/test_integration_permissions.py::test_buyer_cannot_retrieve_another_buyers_order`, `backend/tests/api/test_order_lifecycle.py::test_other_buyer_cannot_cancel_order` | 🟢 Passed |
| INT-14 | Discounted checkout total | `backend/tests/api/test_product_catalog.py::test_checkout_charges_the_promotion_price` | 🟢 Passed |
| INT-15 | Receipt availability after completion, correct total and product details | `backend/tests/api/test_order_lifecycle.py::test_completing_an_order_creates_its_receipt` | 🟢 Passed |
| INT-17 | Item request events, matching, price filtering and duplicate notification prevention | `backend/tests/api/test_item_request_events.py`: `test_new_request_publishes_event_and_notifies_sellers`, `test_matching_listing_notifies_the_buyer`, `test_listing_above_buyers_maximum_price_is_not_matched`, `test_unrelated_listing_is_not_matched`, `test_listing_created_delivered_twice_notifies_buyer_once`; `backend/tests/api/test_notifications.py::test_item_request_notifies_every_active_seller` | 🟢 Passed |
| INT-18 | Review creation, duplicate prevention, rating validation and ownership; five cases reported passed | `backend/tests/api/test_reviews.py`: `test_buyer_can_submit_review`, `test_buyer_cannot_submit_duplicate_store_review`, `test_review_rejects_invalid_rating[0]`, `test_review_rejects_invalid_rating[6]`, `test_buyer_cannot_update_or_delete_another_buyers_review` | 🟢 Passed |
| INT-20 | Notification and messaging behavior | `backend/tests/api/test_notifications.py`, `backend/tests/api/test_event_endpoints.py`, `backend/tests/integration/test_rabbitmq_bus.py::test_event_travels_through_rabbitmq_to_consumer` | 🟢 Passed |

## Test execution

From the `backend` directory, with dependencies installed and `TEST_DATABASE_URL` configured for the approved `app_test` database:

```bash
uv run pytest tests/api tests/integration -v
```

For the RabbitMQ integration test, ensure an isolated broker is running and its URL is configured. No separate frontend, API server or worker is required. Test data is prepared automatically by pytest fixtures.

**Safety:** Stop the Cypress backend and worker and confirm exclusive access to `app_test` before running pytest, because the fixtures recreate test tables. Keep `DATABASE_URL` distinct from `TEST_DATABASE_URL`.

The scenario statuses are from the existing test matrix; a fresh integration-only execution summary has not been recorded here.
