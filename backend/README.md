# Backend

FastAPI service for the ENSF 607/608 project. It exposes the REST API used by the Vue frontend, persists data in MySQL, and publishes domain events to RabbitMQ. A separate worker process consumes those events and performs the follow-up processing (the event-driven part of the system).

```
Vue frontend ──HTTP──▶ FastAPI (producer) ──event──▶ RabbitMQ (broker) ──▶ Worker (consumer) ──▶ action / DB update
                            │                                                     │
                            └─────────────────────── MySQL ──────────────────────┘
```

## Tech stack

| Concern            | Tool                                   |
| ------------------ | -------------------------------------- |
| Language           | Python 3.13                            |
| Package manager    | [uv](https://docs.astral.sh/uv/)       |
| Web framework      | FastAPI                                |
| Database           | MySQL 8 (hosted) + SQLAlchemy 2 (PyMySQL) |
| Event broker       | RabbitMQ, hosted on CloudAMQP (via `aio-pika`) |
| Configuration      | `pydantic-settings` (reads `.env`)     |
| Testing            | pytest, pytest-asyncio, httpx          |

## Environments

MySQL and RabbitMQ are both hosted services, so nothing needs to be installed locally apart from uv. There are separate instances for development and production.

| Environment  | MySQL                                  | RabbitMQ                         |
| ------------ | -------------------------------------- | -------------------------------- |
| Development  | Hosted **dev** instance, database `defaultdb` | Hosted **dev** instance **TODO**          |
| Production   | Hosted **prod** instance/ **TODO**                | Hosted **prod** instance  **TODO**        |

The whole team shares the dev instances. The only difference between environments is the values in `.env`. The code is the same.

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- The dev connection URLs for MySQL and RabbitMQ (ask a teammate; they are shared privately, never committed)
- Optional: [MySQL Workbench](https://dev.mysql.com/downloads/workbench/) to browse the database and run SQL

uv installs the correct Python version automatically if it is not already present.

## Getting started

All commands below are run from the `backend/` directory unless noted otherwise.

### 1. Install dependencies

```bash
uv sync
```

This creates `.venv/` and installs the exact versions pinned in `uv.lock`.

### 2. Configure environment variables

```bash
cp .env.example .env
```

Then fill in `.env` with the dev values shared by your team:

| Variable            | Format                                              | Description                     |
| ------------------- | --------------------------------------------------- | ------------------------------- |
| `DATABASE_URL`      | `mysql+pymysql://<user>:<password>@<host>:<port>/defaultdb` | Hosted dev MySQL, `defaultdb` database |
| `RABBITMQ_URL`      | `amqps://<user>:<password>@<host>/<vhost>`          | Hosted dev RabbitMQ instance    |
| `JWT_SECRET_KEY` | A private random string of at least 32 characters | Signs and verifies login tokens |

You can paste the service URI from the Aiven console as it is:

- A `mysql://` URL is accepted; the app switches it to the PyMySQL driver automatically (see `app/core/config.py`).
- A `?ssl-mode=REQUIRED` option at the end is understood; the app turns on an encrypted connection (see `app/core/db.py`). As with MySQL's `REQUIRED` mode, the server certificate is not verified.

If a password contains special characters such as `@`, `:`, `/` or `#`, they must be URL-encoded (e.g. `@` becomes `%40`).

Never commit `.env`. Add new variables to `.env.example` so the rest of the team knows about them.

### 3. Run the API

```bash
uv run fastapi dev app/main.py
```

On startup, the API checks that it can reach the database and RabbitMQ. If it can, you will see:

```
INFO:     Connected to the database at mysql+pymysql://<user>:***@<host>:<port>/defaultdb
INFO:     Connected to RabbitMQ at <host>
```

If either check fails, the API logs the reason and exits with `Application startup failed. Exiting.` instead of starting. The password is always shown as `***`, so this output is safe to share with teammates. See [Troubleshooting](#troubleshooting) for common causes.

| URL | Description |
| --- | ----------- |
| http://localhost:8000/docs | Interactive API docs (Swagger UI) |
| http://localhost:8000/api/health | API is running |
| http://localhost:8000/api/health/db | API can reach the database (returns `503` if not) |

| Method | Endpoint | Description | Event published |
| ------ | -------- | ----------- | --------------- |
| GET | `/api/listings` | In-stock listings at active stores; optional `?storeId=1` filter | |
| POST | `/api/listings` | Seller JWT; create a listing for an owned active store and product; returns `201` | `ListingCreated` |
| GET | `/api/stores` | Active stores; optional `?sellerUserId=1` filter | |
| GET | `/api/stores/mine` | Seller JWT; own stores, including inactive ones | |
| GET | `/api/stores/{id}` | One active store | |
| POST | `/api/stores` | Seller JWT; create a store and pickup address; returns `201` | |
| POST | `/api/auth/register/seller` | No login; register a seller and their first store in one step; returns `201` with `user` and `store` | |
| PATCH | `/api/stores/{id}` | Owner JWT; update a store | |
| DELETE | `/api/stores/{id}` | Owner JWT; deactivate a store; returns `204` | |
| GET | `/api/products` | Active products; optional `?sellerUserId=1` filter | |
| GET | `/api/products/mine` | Seller JWT; own products, including inactive ones | |
| GET | `/api/products/{id}` | One active product | |
| POST | `/api/products` | Seller JWT; create a product; returns `201` | |
| PATCH | `/api/products/{id}` | Owner JWT; update a product | |
| DELETE | `/api/products/{id}` | Owner JWT; deactivate a product; returns `204` | |
| GET | `/api/promotions` | Seller JWT; own promotions, including inactive ones | |
| GET | `/api/promotions/{id}` | Owner JWT; get a promotion | |
| POST | `/api/promotions` | Seller JWT; create a promotion for an owned product; returns `201` | |
| PATCH | `/api/promotions/{id}` | Owner JWT; update the percentage or active status | |
| DELETE | `/api/promotions/{id}` | Owner JWT; deactivate a promotion; returns `204` | |
| GET | `/api/item-requests` | Seller JWT; browse open item requests | |
| GET | `/api/item-requests/mine` | Buyer JWT; own requests in all statuses | |
| GET | `/api/item-requests/{id}` | Owner buyer, or seller while the request is open | |
| POST | `/api/item-requests` | Buyer JWT; create a request; returns `201` | `ItemRequestCreated` |
| PATCH | `/api/item-requests/{id}` | Owner buyer; edit, fulfill, or reopen a request | |
| DELETE | `/api/item-requests/{id}` | Owner buyer; cancel a request; returns `204` | |
| POST | `/api/orders` | Place an order; returns `202` with status `placed` | `OrderPlaced` |
| GET | `/api/orders` | Recent orders, newest first | |
| GET | `/api/orders/{id}` | One order; poll this to see `placed` change to `reserved` or `cancelled` | |
| POST | `/api/orders/{id}/complete` | Seller of the store; hand over a `reserved` order (`409` otherwise) | `OrderCompleted` |
| POST | `/api/orders/{id}/cancel` | The order's buyer or the store's seller; cancel a `placed` or `reserved` order (`409` otherwise) | `OrderCancelled` |
| GET | `/api/notifications` | Any JWT; the signed-in user's notifications, newest first | |
| GET | `/api/events` | Admin JWT; every event recorded by the audit consumer | |

Consumers also publish events: the inventory consumer publishes `OrderReserved` / `OrderRejected`, and the item request matching consumer publishes `ItemRequestMatched` when a new listing may satisfy an open request.

JSON field names are camelCase (`buyerName`, `listingId`) to match the frontend's TypeScript types. Try them in the Swagger UI at `/docs`.

New sellers can register and create their first store in one request: POST `/api/auth/register/seller` with the usual account fields, an optional `display_name` (defaults to the store name), and a `store` object, e.g. `{"username": "green_acres", "password": "...", "store": {"name": "Green Acres Farm Stand", "address": {"street": "1 Farm Road", "city": "Calgary"}}}`. If any part fails (e.g. the username is taken), nothing is created.

Stores use a name, optional description, and a public pickup `address` with street and city (province/country default to AB/Canada). Deactivating a store hides its listings and blocks new listings and orders while existing orders continue processing.

Listings group products within a seller's store. Each Product belongs to one listing and holds its name, optional description, category (`Vegetables`, `Fruit`, `Bakery`, or `Preserves`), original unit price, and unit. Available/reserved quantities are stored in Inventory. Product management uses the same seller JWT/ownership checks as Store management.

New listings require `storeId`, `title`, and a `products` array. Listing responses contain nested products; additional products can be created with `listingId`. Deactivating a product hides it from public listing responses and blocks new orders for it; accepted orders continue processing. Use `PATCH {"isActive": true}` to reactivate it.

Item requests require a buyer token, `itemName`, positive `quantity`, and `unit`; `description` and positive `maxUnitPrice` are optional. Owners can edit requests, PATCH `status` to `fulfilled` or `open`, and DELETE to cancel. Sellers can browse open requests. Fulfillment is manual; no matching, notifications, or orders are triggered.

Reviews: public `GET /api/reviews?storeId=1` and `GET /api/reviews/{id}`; buyer-only POST, owner-only PATCH and DELETE at `/api/reviews`. Create with `storeId`, `rating` (1–5), and optional `comment`. One review per buyer per store; no purchase verification. Create the `reviews` table from `database/schema.sql` after `buyers` and `stores` exist; no existing tables need changes.
Promotions apply to one owned Product: POST `/api/promotions` with `{"productId": 1, "discountPercent": 20}`. Each product has at most one promotion; a second POST returns `400`, so update or reactivate the existing record instead. PATCH accepts `discountPercent` (greater than 0 and less than 100, up to two decimal places) and `isActive`. DELETE deactivates it; no schedules, coupons, or additional events are used.

Product responses, including products nested in listings, retain `price` as the original unit price and add `discountPercent` and `salePrice`. Without an active promotion, the discount is zero and sale price equals the original price. The backend rounds the sale unit price to cents, then calculates order line totals from that price and quantity. Orders save that sale price in `order_items.unit_price`, so later price or promotion changes do not affect existing orders. The frontend should display/use `salePrice`; checkout still sends only product IDs and quantities. Decimal values use the same JSON string format as existing prices.

### 4. Run the event worker

In a second terminal:

```bash
uv run python -m worker.main
```

The worker listens on one RabbitMQ queue per consumer (see `app/events/subscriptions.py`) and runs the matching handler for each event that arrives. Its output shows each event as it is received:

```
INFO app.events.rabbitmq_bus: marketplace.inventory.reserve_stock received OrderPlaced 3f2a...
```

You can also watch the exchange and queues in the RabbitMQ management UI, linked from the CloudAMQP console.

### 5. Try an event flow

With the API and worker running, open http://localhost:8000/docs and:

1. Log in as a seller and authorize in Swagger. Create a store, then `POST /api/listings` with `{"storeId": <store id>, "title": "Garden produce", "products": [{"name": "Tomatoes", "category": "Vegetables", "price": 6.5, "unit": "kg", "quantity": 10}]}`. Note the returned product `id`. Optionally create a promotion using that ID.
2. Log in as a buyer and authorize with the buyer token. `POST /api/orders` with `{"items": [{"productId": <product id>, "quantity": 4}]}`. The store is worked out from the products (all items must come from one store); `storeId` may be sent but must match. The response says `"status": "placed"` and includes saved prices and the total.
3. `GET /api/orders/{orderId}`. The worker has reserved the stock, so the status is now `reserved`. Order more than is in stock to see `cancelled` instead.
4. `GET /api/notifications` shows the buyer's notifications. Authorize as the seller to see theirs, or as an admin to see every event at `GET /api/events`.
5. As the seller, `POST /api/orders/{orderId}/complete`. The worker removes the reserved stock, and the buyer gets a "completed" notification. Or, as either party, `POST /api/orders/{orderId}/cancel` to see the reserved stock return to available.
6. As a buyer, `POST /api/item-requests` with `{"itemName": "Tomatoes", "quantity": 3, "unit": "kg"}`, then as a seller create a listing containing tomatoes. The buyer is notified that the new listing may match their request.

If the worker is stopped, step 3 stays `placed`: the event waits in its queue. Start the worker and the order is processed.

See [Docs/architecture/event-flow.md](../Docs/architecture/event-flow.md) for the flow diagrams and [event-catalog.md](../Docs/architecture/event-catalog.md) for every event.

## Database schema changes

The dev database is shared by the whole team, so changes to it affect everyone immediately.

1. Change `database/schema.sql` (and `database/seed.sql` if needed) in a branch and open a pull request.
2. After the pull request is merged to `main`, **one designated team member** applies the change to the dev database (`defaultdb`) using MySQL Workbench. The test database (`app_test`) is rebuilt from `schema.sql` automatically each time the tests run.
3. Production is updated the same way, separately, once the change has been tested on dev.

Do not create, alter, or drop tables on the hosted databases by hand outside this process.

`schema.sql` must use MySQL syntax, e.g. `INT AUTO_INCREMENT PRIMARY KEY` and `DATETIME`. Tables use the InnoDB engine (the default) so foreign keys are enforced.

Databases from before the merged multi-product Listing/Order changes need a coordinated migration or development reset to the current schema. Rerunning `CREATE TABLE IF NOT EXISTS` does not update existing tables. The Promotion change itself only adds the table described below.

For Item Requests, create the `item_requests` table from `schema.sql` after `buyers` exists; no existing tables need changes.

For Promotions, create only the new `promotions` table from `schema.sql` after `products` exists. Existing products and orders need no data or column changes. Apply this before running the updated Product queries, which join this table.

### Migrations

`database/migrations/` holds the changes for databases created before each feature. Each one runs once per database, in this order:

| File | Adds |
| --- | --- |
| `001_order_lifecycle_and_notification_recipients.sql` | `orders.stock_reserved`; notification recipients |
| `002_reservation_expiry.sql` | `expired` order status and reservation deadlines |
| `003_notification_title_link_read.sql` | notification `title`, `link` and read state |
| `add_product_best_before.sql` | `products.best_before` |
| `004_billing.sql` | `billing` table (receipts), with a receipt for every order already completed |
| `005_best_before_alerts.sql` | `products.best_before_alert_for` (which best-before date the seller was warned about) |

The code expects all of them: for example, every product query selects `best_before`. To check what a database already has, compare `SHOW COLUMNS FROM <table>` with `schema.sql`. Alternatively, reset a development database with `drop_all.sql`, `schema.sql` and `seed.sql` (this deletes all its data).

### Receipts

Completing an order (`POST /api/orders/{id}/complete`) creates its receipt in the `billing` table. Buyers and sellers can read their own completed order receipts at `GET /api/orders/{id}/receipt`. Receipts use saved order prices and report `paymentStatus: "unrecorded"`. Orders completed before `004_billing.sql` was run get their receipt from its backfill, dated when the migration ran.

## Production

Production uses the **prod** MySQL and RabbitMQ instances. Their connection details are held by the team members responsible for deployment and are never committed. Never point a local `.env` at production, and never run the test suite against it.

## Project structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app, middleware, router registration
│   ├── core/
│   │   ├── config.py        # settings loaded from backend/.env
│   │   └── db.py            # database engine and connection check
│   ├── models/              # SQLAlchemy ORM models (map to database/schema.sql)
│   ├── schemas/             # Pydantic request/response models
│   ├── repositories/        # database access only, no business logic
│   ├── services/            # business logic; publishes events       ← PRODUCERS
│   ├── api/
│   │   ├── deps.py          # gives routes the event bus
│   │   └── routes/          # HTTP endpoints; thin, delegate to services
│   └── events/
│       ├── definitions.py   # event names and the Event envelope      ← EVENTS
│       ├── bus.py           # EventBus interface + in-memory bus for tests
│       ├── rabbitmq_bus.py  # RabbitMQ implementation                 ← CHANNEL
│       ├── subscriptions.py # which consumer listens to which event
│       └── handlers/        # event consumers, one module per concern ← CONSUMERS
│           ├── inventory.py     # OrderPlaced → reserve stock
│           ├── notifications.py # events → notification messages
│           └── audit_log.py     # all events → event_log table
├── worker/
│   └── main.py              # entry point for the consumer process
├── tests/
│   ├── conftest.py          # test database setup and shared fixtures
│   ├── unit/                # event bus and messages; no database needed
│   ├── integration/         # database connection and the real RabbitMQ bus
│   ├── events/              # publish an event → consumers run → database changes
│   └── api/                 # endpoint → event → consumers, with FastAPI TestClient
├── pyproject.toml
└── uv.lock
```

### Request flow

`api/routes` → `services` → `repositories` → database

After a service commits a change, it publishes an event on the bus it was given. In the running system that is the RabbitMQ bus; in tests it is the in-memory bus. Routes never talk to the broker directly.

### Adding a new event

1. Add the event name to `EventName` in `app/events/definitions.py`. Name events in the past tense (`OrderPlaced`, not `PlaceOrder`).
2. Publish it from the relevant service, after the database change is committed.
3. Add a handler in `app/events/handlers/`. Handlers must be safe to run twice for the same event, because RabbitMQ can redeliver a message.
4. Add a `Subscription` line in `app/events/subscriptions.py`. The worker and the tests both use this list.
5. Document it in `Docs/architecture/event-catalog.md` and update `Docs/architecture/event-flow.md`.
6. Add tests in `tests/events/` and `tests/api/`.

## Testing

```bash
uv run pytest                    # all tests
uv run pytest tests/unit         # one category
uv run pytest tests/integration/test_db_connection.py -v   # check the database connection
uv run pytest -v --junitxml=../docs/quality/test-results/backend.xml   # save results for the quality artifact
```

Database tests use the `app_test` database from `TEST_DATABASE_URL`. At the start of each test run, every table in it is dropped and recreated from `database/schema.sql`, and every table is emptied before each test. As a safety check, the tests refuse to run if the database name does not contain `test`. If `TEST_DATABASE_URL` is not set, the database tests are skipped.

Event and API tests use the in-memory event bus, so consumers run immediately and RabbitMQ is not needed. `tests/integration/test_rabbitmq_bus.py` sends one event through the real broker, using a temporary exchange and queue that it deletes afterwards. It is skipped if `RABBITMQ_URL` is not set.

Because `app_test` is shared, two people running the database tests at the same moment can interfere with each other's results. If tests fail unexpectedly, check with the team and run them again.

Listing API tests need a seller login, an owned store/product, and a bearer token with `storeId` and `productId` in the request. The testing developer should update the older API test setup and cover Product ownership, validation, deactivation/reactivation, and reuse across stores.

## Managing dependencies

```bash
uv add <package>          # runtime dependency
uv add --dev <package>    # test/dev-only dependency
```

Always commit both `pyproject.toml` and `uv.lock` so everyone runs the same versions.

## Troubleshooting

| Problem | Fix |
| ------- | --- |
| `Application startup failed. Exiting.` | A startup check failed. Read the `ERROR: Could not connect to ...` line above it for the reason, then use the rows below |
| `database_url Field required` | `backend/.env` is missing or has no `DATABASE_URL`; see step 2 |
| `Can't connect to MySQL server` | Check the host and port in `DATABASE_URL`, and that you are connected to the internet |
| `Access denied for user` | Wrong username or password in `DATABASE_URL`, or the password contains special characters that need URL-encoding |
| `secure transport required` | The hosted MySQL requires SSL. Make sure `DATABASE_URL` ends with `?ssl-mode=REQUIRED` |
| `Table '...' doesn't exist` | A schema change has not been applied to the dev database yet; ask the team member who manages the schema |
| `Too many connections` | The hosted free tier limits connections. Stop any API, worker, or Workbench sessions you are not using |
| `cryptography package is required for sha256_password or caching_sha2_password auth` | Run `uv sync`; `cryptography` is a listed dependency |
| `RABBITMQ_URL is not set` or `Could not connect to RabbitMQ` | Copy the AMQP URL from the CloudAMQP console into `RABBITMQ_URL`; it starts with `amqps://` |
| Order stays `placed` | The worker is not running, or it stopped with an error. Start it with `uv run python -m worker.main` and check its output |
| Database tests are skipped | Add `TEST_DATABASE_URL` to `backend/.env` (see step 2) |
| Frontend requests blocked by CORS | Make sure the Vite dev server runs on `http://localhost:5173`, or add its origin in `app/main.py` |
| Port 8000 already in use | `uv run fastapi dev app/main.py --port 8001` |
