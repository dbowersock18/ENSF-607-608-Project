# Requirements: Virtual Farmers Market

A web marketplace where local farms and bakeries (sellers) list surplus and near-expiry food and buyers order it for pickup. It puts **UN SDG 12 (Responsible Consumption and Production)** into practice by helping food get sold before it goes to waste:

- **best-before control:** products are hidden once past their date, and sellers are warned in time to discount them
- **promotions:** discounts on surplus or near-date food
- **demand-led supply:** buyer item requests are matched to new listings
- **reservations that expire:** food held for an order that is not picked up goes back on sale
- **sustainability reports:** food recovered, inventory use, regional impact

Related documents: [user stories](user-stories.md), [use case diagram](use-case-diagram.md), [event flows](../architecture/event-flow.md), [event catalogue](../architecture/event-catalog.md), [API reference](../API_Docs.md), [test plan](../quality/TestPlan.md).

**Actors:** Buyer, Seller and Admin. The Worker is the system's internal background process that consumes events and runs timed checks.

## Functional requirements

| ID | Requirement | Implemented by | Events | Verification references |
| --- | --- | --- | --- | --- |
| FR-01 | Users can register as a buyer or seller and log in. A seller can register and create their first store in one step. | `POST /api/auth/register`, `/api/auth/register/seller`, `/api/auth/login` | | `test_auth.py`, `test_register_seller.py`, `auth.spec.ts` |
| FR-02 | Sellers can create, update and deactivate their stores, each with a pickup address. | `/api/stores` | | `test_integration_permissions.py` |
| FR-03 | Sellers can create listings containing one or more products, each with a price, unit, stock quantity and optional best-before date, and can edit or deactivate them. | `/api/listings`, `/api/products` | `ListingCreated` | `test_listing_validation.py`, `test_product_catalog.py` |
| FR-04 | Buyers can browse a catalog of products available now through the catalog API, with search, category / store / city / price / on-sale filters, sorting and pagination. The frontend currently provides simpler filters. | `GET /api/products/catalog` | | `test_product_catalog.py` |
| FR-05 | Buyers can add products to a cart. Adding checks the current stock and explains when no more can be added. Each buyer's cart can be saved on the server. | `GET/PUT /api/cart`, cart store | | `test_shopping_cart.py`, `cart.spec.ts` |
| FR-06 | Buyers can place an order for products from one store. The order is accepted immediately with status `placed`, and its price uses any active promotion. | `POST /api/orders` | `OrderPlaced` | `test_order_store.py`, `test_event_endpoints.py` |
| FR-07 | After an order is placed, the system reserves the stock for every item, or rejects the order if any item does not have enough stock. | inventory consumer | `OrderReserved`, `OrderRejected` | `test_order_flow.py` |
| FR-08 | The owning seller can mark a reserved order as picked up (completed), and the buyer, owning seller or an admin can cancel a placed or reserved order. Reserved stock is removed or returned accordingly, and a receipt is created for completed orders. | `POST /api/orders/{id}/complete`, `POST /api/orders/{id}/cancel`, `GET /api/orders/{id}/receipt` | `OrderCompleted`, `OrderCancelled` | `test_order_lifecycle.py` |
| FR-09 | A reserved order that is not picked up within one hour expires, and its stock goes back on sale. | worker reservation check | `OrderExpired` | `test_order_flow.py` |
| FR-10 | Sellers can create percentage promotions on their products. The catalog shows the sale price and saving, and checkout charges the sale price. | `/api/promotions` | | `test_promotions.py`, `test_product_catalog.py`, `listingCard.spec.ts` |
| FR-11 | Products past their best-before date are hidden from buyers and cannot be ordered. Sellers are warned when an in-stock product is within one day of its date, with a recommendation to create a promotion. | catalog filters, `place_order`, worker best-before check | `ProductNearBestBefore` | `test_best_before.py` |
| FR-12 | Buyers can request items that are not listed. Active sellers other than the requester are notified, and the buyer is notified when a new listing may match the request. | `/api/item-requests` | `ItemRequestCreated`, `ItemRequestMatched` | `test_item_request_events.py` |
| FR-13 | Users receive personalised notifications about their orders, listings, requests and products. New notifications appear live without reloading, and can be marked read. | `/api/notifications`, `/api/notifications/stream` | `NotificationCreated` (all of the above trigger notifications) | `test_notifications.py`, `notifications.spec.ts` |
| FR-14 | Buyers can review each of their completed orders (one review per order; the review counts towards the order's store) and edit or delete their review. | `/api/reviews` | | `test_reviews.py`, `reviews.spec.ts` |
| FR-15 | Users can view sustainability reports for their role: marketplace activity, food recovery, inventory utilisation and regional impact. | `/api/reports/*` | | `test_reports.py`, `test_reports_repository.py`, `Reports.spec.ts` |
| FR-16 | Admins can manage users, listings, reviews and orders (including cancelling any order) and view the log of every event. | `/api/admin/*`, `GET /api/events` | `OrderCancelled` | `test_admin_orders.py`, `admin.spec.ts` |
| FR-17 | Every event that passes through the broker is recorded in an audit log, once, even if delivered more than once. | audit consumer | all | `test_order_flow.py`, `test_event_endpoints.py` |
| FR-18 | Buyers can pay by card or at pickup. Card details are checked when the order is placed, and the card is charged only after the stock is reserved; a declined card cancels the order (`payment-failed`) and releases the stock. Paid card orders are refunded if cancelled or expired, and cannot be handed over until paid. Payments are simulated with test cards; no real card is charged. | `POST /api/orders` (`payment`), payment consumer | `PaymentSucceeded`, `PaymentFailed` | `test_payments.py`, `payments.spec.ts` |
| FR-19 | Users can update their account details: any user can change their email address, buyers can update their profile and address, and sellers can update their profile. A new email must not already be in use. | `PATCH /api/users/me`, `PUT /api/buyers/me`, `PUT /api/sellers/me` | | `account.cy.ts` (E2E-USER-001) |

## Non-functional requirements

| ID | Category | Requirement | How it is met | Verification references |
| --- | --- | --- | --- | --- |
| NFR-01 | Security | Passwords are never stored in plain text and full card numbers are never stored; protected API requests require authentication; role and ownership checks restrict access to protected data; login sessions expire. | Argon2 password hashes, mock payment tokens with card brand and last four digits, JWT bearer tokens that default to a 30-minute lifetime, role checks on protected endpoints, ownership checks in services, automatic logout with a "Session expired" message | `test_auth.py`, `test_integration_permissions.py`, `session.spec.ts` |
| NFR-02 | Reliability and data consistency | Stock reservations cannot exceed available stock, and duplicate event delivery is guarded against repeating inventory, payment, notification and audit effects. | Database transactions with row locks, conditional stock updates, idempotent consumers (status checks, `stock_reserved` flag, unique notification and event ids) | `test_order_flow.py` (duplicate delivery tests), `test_order_lifecycle.py` |
| NFR-03 | Availability and fault tolerance | Broker-accepted events in declared durable queues remain queued while the worker is stopped and can be processed when it resumes. | Durable queues and persistent messages, acknowledgements after successful processing, deployed services that restart automatically, live notifications that reconnect; failed handlers log errors and reject messages without requeue | `test_rabbitmq_bus.py`, `deploy/` service files |
| NFR-04 | Performance | Catalog pages return at most 100 products per request; the running worker checks expired reservations every 30 seconds and near-date products every 5 minutes. These are polling intervals, not guaranteed processing deadlines. | Server-side pagination and filtering, indexed queries, worker checks every 30 s and 5 min | `test_product_catalog.py`, `test_best_before.py` |
| NFR-05 | Usability and accessibility | Users get feedback for key actions, with screen-reader labels and reduced-motion support for animated feedback. | Toasts for problems, button states and cart counts, screen-reader text and live regions, `prefers-reduced-motion` support | `cart.spec.ts`, `listingCard.spec.ts` |
| NFR-06 | Maintainability and testability | The code is layered so parts can be changed and tested independently, and the main functionality, database operations and event processing are covered by automated tests. | Routes → services → repositories layers, an event bus interface with an in-memory version for tests, backend and frontend test suites | [test results](../quality/test-results/) |
| NFR-07 | Data integrity | The database enforces its declared relationships, uniqueness rules and numeric constraints independently of application validation. | Normalised schema with foreign keys, `CHECK` constraints and unique constraints | `database/schema.sql`, database tests |
| NFR-08 | Portability and deployability | The system runs locally and online with the same code; deployment-specific connections and secrets come from environment variables. | `.env` settings, pinned Python version and locked dependencies, HTTPS deployment scripts | `deploy/README.md` |

## Traceability

Each functional requirement maps to user stories in [user-stories.md](user-stories.md), to use cases in the [use case diagram](use-case-diagram.md), and, for event-driven behaviour, to the flows in [event-flow.md](../architecture/event-flow.md).
