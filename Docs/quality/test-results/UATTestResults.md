# User Acceptance Test Results

**Virtual Farmers Market | November 27, 2026**

## Acceptance results

Acceptance criteria are limited to verified functional behavior, with new IDs UAT-19 through UAT-24 for additional integration-supported criteria.

| UAT ID | Feature | Business acceptance criteria | Integration evidence | E2E evidence | Status |
|---|---|---|---|---|---|
| UAT-USER-001 | Account usability | Register, log in and update profile; verify persistence. | `backend/tests/api/test_auth.py` | `frontend/cypress/e2e/account.cy.ts` | 🟢 Accepted |
| UAT-BUYER-001 | Buying experience | Find a product, purchase it and retrieve confirmation and order history. | `backend/tests/api/test_product_catalog.py`, `backend/tests/api/test_order_lifecycle.py` | `frontend/cypress/e2e/marketplace.cy.ts`, `frontend/cypress/e2e/orders.cy.ts` | 🟢 Accepted |
| UAT-SELLER-001 | Seller experience | Publish a listing, edit its price and verify buyer-facing availability. | `backend/tests/api/test_listing_validation.py`, `backend/tests/api/test_event_endpoints.py` | `frontend/cypress/e2e/listings.cy.ts` | 🟢 Accepted |
| UAT-01 | Product Discovery | Search for available products. | `backend/tests/api/test_product_catalog.py` | `frontend/cypress/e2e/marketplace.cy.ts` | 🟢 Accepted |
| UAT-02 | Order Management | Seller views and completes an order. | `backend/tests/api/test_order_lifecycle.py` | `frontend/cypress/e2e/orders.cy.ts` | 🟢 Accepted |
| UAT-04 | Product Listing | Publish a product with description, price and quantity. | `backend/tests/api/test_listing_validation.py`, `backend/tests/api/test_event_endpoints.py` | `frontend/cypress/e2e/listings.cy.ts` | 🟢 Accepted |
| UAT-05 | Product | Retrieve product details including name, description, price and availability. | `backend/tests/api/test_product_catalog.py` | `frontend/cypress/e2e/marketplace.cy.ts` | 🟢 Accepted |
| UAT-06 | Inventory | Reserve stock, enforce cart stock limits, cancel insufficient-stock orders and recover or remove reserved stock as appropriate. | `backend/tests/api/test_order_lifecycle.py`, `backend/tests/api/test_event_endpoints.py` | `frontend/cypress/e2e/orders.cy.ts`, `frontend/cypress/e2e/shopping-cart.cy.ts` | 🟢 Accepted |
| UAT-07 | Store | Retrieve products with their associated seller and store information. | `backend/tests/api/test_product_catalog.py` | — | 🟢 Accepted |
| UAT-08 | Promotion | Apply seller-published discounts automatically and calculate correct checkout prices. | `backend/tests/api/test_promotions.py`, `backend/tests/api/test_product_catalog.py` | `frontend/cypress/e2e/promotions.cy.ts` | 🟢 Accepted |
| UAT-09 | Promotion | Reject invalid discount values and remove discounts when promotions are deactivated. | `backend/tests/api/test_promotions.py`, `backend/tests/api/test_product_catalog.py` | `frontend/cypress/e2e/promotions.cy.ts` | 🟢 Accepted |
| UAT-10 | Order | Place an order and verify persisted items, quantities, total and status. | `backend/tests/api/test_order_lifecycle.py`, `backend/tests/api/test_event_endpoints.py` | `frontend/cypress/e2e/orders.cy.ts` | 🟢 Accepted |
| UAT-11 | Order privacy | Prevent buyers from retrieving or cancelling another buyer’s order. | `backend/tests/api/test_integration_permissions.py`, `backend/tests/api/test_order_lifecycle.py` | `frontend/cypress/e2e/order-privacy.cy.ts` | 🟢 Accepted |
| UAT-12 | Shopping Cart | Add, remove and change quantities; calculate totals and preserve buyer-specific carts. | `backend/tests/api/test_shopping_cart.py`, `backend/tests/api/test_product_catalog.py` | `frontend/cypress/e2e/shopping-cart.cy.ts` | 🟢 Accepted |
| UAT-13 | Billing and Payments | Support simulated card payments and payment at pickup, handle declined payments and simulated refunds, and retrieve receipts with accurate payment, total and product details. | `backend/tests/api/test_order_lifecycle.py`, `backend/tests/events/test_payments.py` | `frontend/cypress/e2e/orders.cy.ts` (payment-at-pickup receipt) | 🟢 Accepted |
| UAT-15 | Item Request | Submit and retrieve item requests; notify users of matching listings. | `backend/tests/api/test_item_request_events.py`, `backend/tests/api/test_notifications.py` | `frontend/cypress/e2e/interactions.cy.ts` | 🟢 Accepted |
| UAT-16 | Review | Submit and retrieve saved reviews; reject invalid ratings, duplicates and unauthorized changes. | `backend/tests/api/test_reviews.py` | `frontend/cypress/e2e/orders.cy.ts` | 🟢 Accepted |
| UAT-17 | Analytics Reporting | Access role-appropriate analytics reports and view report information successfully. | `backend/tests/api/test_reports.py` | `frontend/cypress/e2e/example.cy.ts` (seller report access and visibility) | 🟢 Accepted |
| UAT-18 | Notification | Generate and retrieve order notifications that persist after reload. | `backend/tests/api/test_notifications.py`, `backend/tests/api/test_event_endpoints.py` | `frontend/cypress/e2e/orders.cy.ts` | 🟢 Accepted |
| UAT-19 | Role permissions | Prevent buyers from creating seller-only listings and sellers from modifying another seller’s listings. | `backend/tests/api/test_integration_permissions.py` | — | 🟢 Accepted |
| UAT-20 | Administrative permissions | Deny non-admin access to administrative order endpoints. | `backend/tests/api/test_admin_orders.py` | — | 🟢 Accepted |
| UAT-21 | Marketplace Activity | Return tested marketplace activity analytics. | `backend/tests/api/test_reports.py` | — | 🟢 Accepted |
| UAT-22 | Food Recovery | Return tested food recovery analytics. | `backend/tests/api/test_reports.py` | — | 🟢 Accepted |
| UAT-23 | Inventory Utilization | Enforce tested role restrictions for inventory utilization analytics. | `backend/tests/api/test_reports.py` | — | 🟢 Accepted |
| UAT-24 | Regional Impact | Return tested regional impact analytics. | `backend/tests/api/test_reports.py` | — | 🟢 Accepted |

**Summary:** 25 functional acceptance criteria marked Accepted: 19 original scenarios within verified scope and six additional integration-supported criteria.

The final automated regression was completed on November 27, 2026, with the following results:

| Test suite | Passed | Failed |
|---|---:|---:|
| Backend (pytest) | 193/193 | 0 |
| Frontend (Vitest) | 54/54 | 0 |
| End-to-end (Cypress) | 14/14 | 0 |
| **Total** | **261/261** | **0** |

These results provide functional evidence supporting the documented acceptance criteria. They do not represent 261 independent UAT scenarios or formal stakeholder acceptance.

## Execution

Follow `IntegrationTestResults.md` and `E2ETestResults.md` for the approved isolated environment setup.

**Backend regression — from `backend`:**

```bash
uv run pytest -v --junitxml=../Docs/quality/test-results/backend-junit.xml
```

**E2E — from `frontend`, after starting the isolated backend, worker and frontend:**

```bash
set -o pipefail
npx cypress run --e2e 2>&1 | tee ../Docs/quality/test-results/cypress-results.log
```

Do not run pytest concurrently with Cypress services using the same test database; pytest fixtures recreate test tables. Confirm exclusive access to the approved `app_test` database and use an isolated broker.

## Acceptance basis

Accepted status represents functional acceptance criteria supported by automated test evidence. Integration-only criteria establish backend behavior, not independent user-interface validation.

Analytics reporting evidence verifies report functionality, role-based access and seller-facing report visibility. Independent assessment of report usability and ease of understanding has not been performed.

Card payments and refunds are simulated. No real financial transactions are processed.

Independent end-user evaluation, usability assessment and formal stakeholder sign-off are not established by these results.

## Execution evidence

- `Docs/quality/test-results/backend-junit.xml`
- `Docs/quality/test-results/frontend-junit.xml`
- `Docs/quality/test-results/cypress-regression-initial.log`
- `Docs/quality/test-results/cypress-results.log`

Refer to `IntegrationTestResults.md` and `E2ETestResults.md` for detailed scenario coverage and execution results.