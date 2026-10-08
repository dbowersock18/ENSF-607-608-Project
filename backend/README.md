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
| Development  | Hosted **dev** instance, database `app`      | Hosted **dev** instance          |
| Tests        | Hosted **dev** instance, database `app_test` | Not needed (in-memory event bus) |
| Production   | Hosted **prod** instance               | Hosted **prod** instance         |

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
| `DATABASE_URL`      | `mysql+pymysql://<user>:<password>@<host>:<port>/app`      | Hosted dev MySQL, `app` database |
| `TEST_DATABASE_URL` | `mysql+pymysql://<user>:<password>@<host>:<port>/app_test` | Database used by the test suite |
| `RABBITMQ_URL`      | `amqps://<user>:<password>@<host>/<vhost>`          | Hosted dev RabbitMQ instance    |

If a password contains special characters such as `@`, `:`, `/` or `#`, they must be URL-encoded (e.g. `@` becomes `%40`). Hosted MySQL providers usually require SSL; use the connection details from the provider's console.

Never commit `.env`. Add new variables to `.env.example` so the rest of the team knows about them.

### 3. Run the API

```bash
uv run fastapi dev app/main.py
```

- API: http://localhost:8000
- Interactive docs (Swagger UI): http://localhost:8000/docs
- Health check: http://localhost:8000/api/health

### 4. Run the event worker

In a second terminal:

```bash
uv run python -m worker.main
```

The worker subscribes the handlers in `app/events/handlers/` to RabbitMQ and processes events as they arrive. You can watch events arrive in the RabbitMQ management UI, linked from the CloudAMQP console.

## Database schema changes

The dev database is shared by the whole team, so changes to it affect everyone immediately.

1. Change `database/schema.sql` (and `database/seed.sql` if needed) in a branch and open a pull request.
2. After the pull request is merged to `main`, **one designated team member** applies the change to the dev database, both `app` and `app_test`, using MySQL Workbench.
3. Production is updated the same way, separately, once the change has been tested on dev.

Do not create, alter, or drop tables on the hosted databases by hand outside this process.

`schema.sql` must use MySQL syntax, e.g. `INT AUTO_INCREMENT PRIMARY KEY` and `DATETIME`. Tables use the InnoDB engine (the default) so foreign keys are enforced.

## Production

Production uses the **prod** MySQL and RabbitMQ instances. Their connection details are held by the team members responsible for deployment and are never committed. Never point a local `.env` at production, and never run the test suite against it.

## Project structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app, middleware, router registration
│   ├── core/                # config, database session, security
│   ├── models/              # SQLAlchemy ORM models (map to database/schema.sql)
│   ├── schemas/             # Pydantic request/response models
│   ├── repositories/        # database access only, no business logic
│   ├── services/            # business logic; publishes events      ← PRODUCERS
│   ├── api/routes/          # HTTP endpoints; thin, delegate to services
│   └── events/
│       ├── definitions.py   # event names and payload schemas        ← EVENTS
│       ├── bus.py           # publish/subscribe interface            ← CHANNEL
│       └── handlers/        # event consumers, one module per concern ← CONSUMERS
├── worker/
│   └── main.py              # entry point for the consumer process
├── tests/
│   ├── unit/                # services in isolation, bus mocked
│   ├── integration/         # repositories against a real database
│   ├── events/              # publish an event → handler runs → state changes
│   └── api/                 # endpoint tests with FastAPI TestClient
├── pyproject.toml
└── uv.lock
```

### Request flow

`api/routes` → `services` → `repositories` → database

After a service changes state, it publishes an event through `events/bus.py`. Routes never talk to the database or the broker directly.

### Adding a new event

1. Define the event name and payload in `app/events/definitions.py`. Name events in the past tense (`item.created`, not `create_item`).
2. Publish it from the relevant service after the database change is committed.
3. Add a handler in `app/events/handlers/` and register it in the worker.
4. Document it in `docs/architecture/event-catalog.md` and update the event flow diagram.
5. Add a test in `tests/events/`.

## Testing

```bash
uv run pytest                    # all tests
uv run pytest tests/unit         # one category
uv run pytest -v --junitxml=../docs/quality/test-results/backend.xml   # save results for the quality artifact
```

Integration, event, and API tests use the `app_test` database from `TEST_DATABASE_URL`. Tests insert and delete data, so never point `TEST_DATABASE_URL` at the `app` database or at production. Event tests use the in-memory event bus, so they do not need RabbitMQ.

Because `app_test` is shared, two people running the database tests at the same moment can interfere with each other's results. If tests fail unexpectedly, check with the team and run them again.

## Managing dependencies

```bash
uv add <package>          # runtime dependency
uv add --dev <package>    # test/dev-only dependency
```

Always commit both `pyproject.toml` and `uv.lock` so everyone runs the same versions.

## Troubleshooting

| Problem | Fix |
| ------- | --- |
| `Can't connect to MySQL server` | Check the host and port in `DATABASE_URL`, and that you are connected to the internet |
| `Access denied for user` | Wrong username or password in `DATABASE_URL`, or the password contains special characters that need URL-encoding |
| SSL or `secure transport required` errors | The hosted MySQL requires SSL; use the connection settings from the provider's console |
| `Table '...' doesn't exist` | A schema change has not been applied to the dev database yet; ask the team member who manages the schema |
| `Too many connections` | The hosted free tier limits connections. Stop any API, worker, or Workbench sessions you are not using |
| `cryptography package is required for sha256_password or caching_sha2_password auth` | Run `uv sync`; `cryptography` is a listed dependency |
| Worker cannot connect to RabbitMQ | Check `RABBITMQ_URL` matches the dev instance URL and starts with `amqps://` |
| Frontend requests blocked by CORS | Make sure the Vite dev server runs on `http://localhost:5173`, or add its origin in `app/main.py` |
| Port 8000 already in use | `uv run fastapi dev app/main.py --port 8001` |
