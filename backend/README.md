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
| PATCH | `/api/stores/{id}` | Owner JWT; update a store | |
| DELETE | `/api/stores/{id}` | Owner JWT; deactivate a store; returns `204` | |
| GET | `/api/products` | Active products; optional `?sellerUserId=1` filter | |
| GET | `/api/products/mine` | Seller JWT; own products, including inactive ones | |
| GET | `/api/products/{id}` | One active product | |
| POST | `/api/products` | Seller JWT; create a product; returns `201` | |
| PATCH | `/api/products/{id}` | Owner JWT; update a product | |
| DELETE | `/api/products/{id}` | Owner JWT; deactivate a product; returns `204` | |
| GET | `/api/item-requests` | Seller JWT; browse open item requests | |
| GET | `/api/item-requests/mine` | Buyer JWT; own requests in all statuses | |
| GET | `/api/item-requests/{id}` | Owner buyer, or seller while the request is open | |
| POST | `/api/item-requests` | Buyer JWT; create a request; returns `201` | |
| PATCH | `/api/item-requests/{id}` | Owner buyer; edit, fulfill, or reopen a request | |
| DELETE | `/api/item-requests/{id}` | Owner buyer; cancel a request; returns `204` | |
| POST | `/api/orders` | Place an order; returns `202` with status `placed` | `OrderPlaced` |
| GET | `/api/orders` | Recent orders, newest first | |
| GET | `/api/orders/{id}` | One order; poll this to see `placed` change to `reserved` or `cancelled` | |
| GET | `/api/notifications` | Notifications created by the notification consumer | |
| GET | `/api/events` | Every event recorded by the audit consumer | |

JSON field names are camelCase (`buyerName`, `listingId`) to match the frontend's TypeScript types. Try them in the Swagger UI at `/docs`.

Stores use a name, optional description, and a public pickup `address` with street and city (province/country default to AB/Canada). Deactivating a store hides its listings and blocks new listings and orders while existing orders continue processing.

Products belong to sellers and hold a name, optional description, and category (`Vegetables`, `Fruit`, `Bakery`, or `Preserves`, matching the frontend categories). A seller can reuse a product at several owned stores. Prices, units, and quantities belong to listings. Product management uses the same seller JWT/ownership checks as Store management.

New listings require `productId` instead of a text `product` input. Responses still include the product name as `product`, and now include `productId`; renaming a product updates the displayed name on its linked listings. Older listings retain their text names with `productId: null`. Deactivating a product hides its linked listings and blocks new listings and orders for it; accepted orders continue processing. Use `PATCH {"isActive": true}` to reactivate it. Product changes do not publish events; `ListingCreated` includes `product_id`.

Item requests require a buyer token, `itemName`, positive `quantity`, and `unit`; `description` and positive `maxUnitPrice` are optional. Owners can edit requests, PATCH `status` to `fulfilled` or `open`, and DELETE to cancel. Sellers can browse open requests. Fulfillment is manual; no matching, notifications, or orders are triggered.

Reviews: public `GET /api/reviews?storeId=1` and `GET /api/reviews/{id}`; buyer-only POST, owner-only PATCH and DELETE at `/api/reviews`. Create with `storeId`, `rating` (1–5), and optional `comment`. One review per buyer per store; no purchase verification. Create the `reviews` table from `database/schema.sql` after `buyers` and `stores` exist; no existing tables need changes.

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

1. Log in as a seller and authorize in Swagger. `POST /api/stores` with `{"name": "Market Garden", "address": {"street": "123 Market Road", "city": "Calgary"}}`. Create a product with `POST /api/products`: `{"name": "Tomatoes", "description": "Fresh garden tomatoes", "category": "Vegetables"}`. Then `POST /api/listings` with `{"storeId": <store id>, "productId": <product id>, "price": 6.5, "unit": "kg", "quantity": 10}`. Note the returned listing `id`.
2. `POST /api/orders` with `{"listingId": <id>, "buyerName": "Priya S.", "quantity": 4}`. The response says `"status": "placed"`.
3. `GET /api/orders/{orderId}`. The worker has reserved the stock, so the status is now `reserved`. Order more than is in stock to see `cancelled` instead.
4. `GET /api/notifications` and `GET /api/events` show what each consumer did.

If the worker is stopped, step 3 stays `placed`: the event waits in its queue. Start the worker and the order is processed.

See [docs/architecture/event-flow.md](../docs/architecture/event-flow.md) for the flow diagrams and [event-catalog.md](../docs/architecture/event-catalog.md) for every event.

## Database schema changes

The dev database is shared by the whole team, so changes to it affect everyone immediately.

1. Change `database/schema.sql` (and `database/seed.sql` if needed) in a branch and open a pull request.
2. After the pull request is merged to `main`, **one designated team member** applies the change to the dev database (`defaultdb`) using MySQL Workbench. The test database (`app_test`) is rebuilt from `schema.sql` automatically each time the tests run.
3. Production is updated the same way, separately, once the change has been tested on dev.

Do not create, alter, or drop tables on the hosted databases by hand outside this process.

`schema.sql` must use MySQL syntax, e.g. `INT AUTO_INCREMENT PRIMARY KEY` and `DATETIME`. Tables use the InnoDB engine (the default) so foreign keys are enforced.

For the Product update on a database that already has the Store changes, create `products` using its definition in `schema.sql`, then apply this once (check whether the column/constraint already exists first):

```sql
ALTER TABLE listings
    ADD COLUMN product_id INT NULL,
    ADD CONSTRAINT fk_listings_product
        FOREIGN KEY (product_id) REFERENCES products(id);
```

Existing listing names, quantities, and orders are preserved; do not drop or recreate `listings`. Older store-linked listings remain available using their text names and can be linked to a verified product owned by the same seller later. Fresh databases include the relationship in `schema.sql`; rerunning its `CREATE TABLE IF NOT EXISTS` statements does not alter existing tables.

For Item Requests, create the `item_requests` table from `schema.sql` after `buyers` exists; no existing tables need changes.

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
5. Document it in `docs/architecture/event-catalog.md` and update `docs/architecture/event-flow.md`.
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
