# E2E Test Results and Execution Guide

**Virtual Farmers Market | Cypress | November 26, 2026**

## Results

All 16 E2E test scenarios were successfully verified within the implemented scope using 12 automated Cypress test functions. Two consecutive full-suite executions passed all 14 tests across 9 specs, with no failures, pending or skipped tests. The second run passed after unsetting both Cypress password environment variables.

| Execution | Passed | Failed | Duration |
|---|---:|---:|---:|
| First successful full suite | 14/14 | 0 | 1m 39s |
| Repeat without password variables | 14/14 | 0 | 1m 40s |

The 12 project-specific tests cover 16 implemented scenarios (some with adapted scope); the two existing example tests also passed, including a mocked reports test. The 100% pass rate applies to the executed suite.

| Test ID | Verified outcome | Test file |
|---|---|---|
| E2E-USER-001 | Registration, login and profile persistence | `frontend/cypress/e2e/account.cy.ts` |
| E2E-BUYER-001, E2E-05, E2E-09 | Purchase, inventory reservation and order history | `frontend/cypress/e2e/orders.cy.ts` |
| E2E-SELLER-001, E2E-03 | Seller login, listing creation, editing and buyer cart addition | `frontend/cypress/e2e/listings.cy.ts` |
| E2E-01, E2E-11 | Cart stock limit and total calculations | `frontend/cypress/e2e/shopping-cart.cy.ts` |
| E2E-04 | Product search and product-card details | `frontend/cypress/e2e/marketplace.cy.ts` |
| E2E-07, E2E-08 | Promotion activation, discounted price and deactivation | `frontend/cypress/e2e/promotions.cy.ts` |
| E2E-10 | Order privacy: non-owner receives 403; owner receives 200 | `frontend/cypress/e2e/order-privacy.cy.ts` |
| E2E-12, E2E-15, E2E-17 | Order completion, receipt API, review and notification persistence | `frontend/cypress/e2e/orders.cy.ts` |
| E2E-14 | Item request creation and persistence | `frontend/cypress/e2e/interactions.cy.ts` |

## Final spec results

| Spec (under `frontend/cypress/e2e/`) | Passed | Duration |
|---|---:|---:|
| `account.cy.ts` | 1/1 | 8s |
| `example.cy.ts` | 2/2 | 1s |
| `interactions.cy.ts` | 1/1 | 5s |
| `listings.cy.ts` | 1/1 | 12s |
| `marketplace.cy.ts` | 1/1 | 3s |
| `order-privacy.cy.ts` | 1/1 | 12s |
| `orders.cy.ts` | 4/4 | 38s |
| `promotions.cy.ts` | 1/1 | 13s |
| `shopping-cart.cy.ts` | 2/2 | 5s |
| **Total** | **14/14** | **1m 40s** |

## Run the tests

Prerequisites: project dependencies installed, initialized MySQL `app_test` database configured through `TEST_DATABASE_URL`, and local RabbitMQ running with the `marketplace_e2e` virtual host and guest permissions. Use only the approved isolated test database and broker. Do not run pytest concurrently because it recreates test tables.

**Terminal 1 — Backend** (from repository root):

```bash
cd backend
export DATABASE_URL="$(uv run python -c 'from app.core.config import settings; print(settings.test_database_url)')"
export RABBITMQ_URL="amqp://guest:guest@127.0.0.1:5672/marketplace_e2e"
uv run python -c 'from sqlalchemy import make_url; from app.core.config import settings; assert make_url(settings.database_url).database == "app_test"'
```

Confirm the approved test host and successful assertion before starting:

```bash
uv run fastapi dev app/main.py --port 8001
```

**Terminal 2 — Worker:** Repeat the backend directory and environment setup above, then run:

```bash
uv run python -m worker.main
```

**Terminal 3 — Frontend:**

```bash
cd frontend
export VITE_API_URL="http://127.0.0.1:8001"
npm run dev -- --port 4173 --strictPort
```

**Terminal 4 — Cypress:** From the repository root:

```bash
cd frontend
npx cypress run --e2e
```

Confirm Cypress base URL is `http://localhost:4173` and API requests target port 8001. Expected result: 14 passing tests across 9 specs.

## Automatic test data

The tests create their own accounts, stores, products and orders as needed. Shared helpers in `frontend/cypress/support/commands.ts` use the real test API and wait for inventory reservation. No manual account passwords, product fixtures, order IDs or test execution order are required. Generated records accumulate in the isolated test database; no database reset is required between runs.

The existing mocked example is unchanged. Receipt verification checks the receipt API with payment status `unrecorded`; cart stock validation checks the UI quantity limit. The Electron deprecation warning did not prevent execution.

Save the Cypress output as evidence and stop local processes when finished.
