# ENSF 607/608 Term Project

Group 3's term project for ENSF 607 (Software Design and Architecture) and ENSF 608 (Database Systems) at the University of Calgary.

> **Project summary:** _TODO: one or two sentences on what the system does and who uses it._

## UN Sustainable Development Goal

**SDG 12: Responsible Consumption and Production**

_TODO: explain how the system puts SDG 12 into practice, i.e. which features directly support responsible consumption or production and what impact the system measures._

## Architecture overview

The system is a web application built on an **event-driven architecture**.

```
Vue frontend ──HTTP──▶ FastAPI (producer) ──event──▶ RabbitMQ (broker) ──▶ Worker (consumer) ──▶ action / DB update
                            │                                                     │
                            └─────────────────────── MySQL ──────────────────────┘
```

| Role             | Component                                            |
| ---------------- | ---------------------------------------------------- |
| Event producers  | Backend services (`backend/app/services/`)           |
| Events           | Defined in `backend/app/events/definitions.py`       |
| Channel / broker | RabbitMQ (hosted on CloudAMQP)                       |
| Event consumers  | Worker process handlers (`backend/app/events/handlers/`) |
| Data store       | MySQL relational database                            |

See [docs/architecture/](docs/architecture/) for the event flow diagram and event catalogue.

## Tech stack

| Layer     | Technology                                           |
| --------- | ---------------------------------------------------- |
| Frontend  | Vue 3, TypeScript, Vite, Pinia, Vue Router           |
| Backend   | Python 3.13, FastAPI, SQLAlchemy 2                   |
| Database  | MySQL 8, hosted (separate dev and prod instances)    |
| Broker    | RabbitMQ, hosted on CloudAMQP (separate dev and prod instances) |
| Testing   | pytest (backend), Vitest and Cypress (frontend)      |
| Tooling   | uv, npm                                              |

## Repository structure

```
.
├── backend/      # FastAPI API, event bus, and worker (see backend/README.md)
├── frontend/     # Vue 3 single-page app (see frontend/README.md)
├── database/     # schema.sql, seed.sql, and SQL queries (ENSF 608)
└── docs/         # requirements, architecture, database, and quality artifacts
```

## Getting started

### Environments

MySQL and RabbitMQ are hosted services, so you don't need to install either of them.

| Environment  | MySQL                    | RabbitMQ                 |
| ------------ | ------------------------ | ------------------------ |
| Development  | Hosted **dev** instance  | Hosted **dev** instance  |
| Production   | Hosted **prod** instance | Hosted **prod** instance |

The whole team shares the dev instances. Connection details are shared privately within the team and are never committed to the repository.

### Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (Python package manager)
- Node.js 22.18+ or 24.12+ (the version in `.nvmrc` works: `nvm use`)
- The dev MySQL and RabbitMQ connection URLs (ask a teammate)
- Optional: [MySQL Workbench](https://dev.mysql.com/downloads/workbench/) to browse the database

### 1. Clone the repository

```bash
git clone <repo-url>
cd ENSF-607-608-Project
```

### 2. Run the backend

```bash
cd backend
cp .env.example .env                  # then fill in the dev connection URLs
uv sync
uv run fastapi dev app/main.py        # API on http://localhost:8000, docs at /docs
```

In a second terminal, start the event worker:

```bash
cd backend
uv run python -m worker.main
```

See [backend/README.md](backend/README.md) for configuration details, how database schema changes are applied, and troubleshooting.

### 3. Run the frontend

```bash
cd frontend
npm install
npm run dev                           # http://localhost:5173
```

## Usage

_TODO: describe the main user workflows once implemented, e.g. how to sign in, the main tasks a user can perform, and how to trigger and observe an event flow during the demo._

## Testing

```bash
# Backend (uses the hosted app_test database)
cd backend && uv run pytest -v

# Frontend unit tests
cd frontend && npm run test:unit

# Frontend end-to-end tests
cd frontend && npm run test:e2e
```

Test plans, Test strategy, and proposed tests cases are saved in [Docs/](docs/TestPlan.md), (docs/TestStrategy.md), and (docs/Proposed Test cases for Entity.xlsx)

## Documentation

| Artifact                         | Location                                       |
| -------------------------------- | ---------------------------------------------- |
| Functional and non-functional requirements, user stories, use case diagram | [docs/requirements/](docs/requirements/) |
| Event flow diagram and event catalogue | [docs/architecture/](docs/architecture/) |
| ER diagram, normalization, data dictionary | [docs/database/](docs/database/)     |
| Test plan and test results       | [docs/quality/](docs/quality/)                 |
| SQL schema, seed data, queries   | [database/](database/)                         |

## Team

| Member                | UCalgary ID | Primary responsibilities |
| --------------------- | ----------- | ------------------------ |
| Dylan Bowersock       | 10106164    | Project Manager          |
| Zainulabdeen Jelani   | 30090642    | Software Architect       |
| Xingxu Liu            | 30321312    | Xingxu Liu               |
| Moshood Awari-Yusuf   | 30305178    | Database & FrontEnd Engineer   |
| Oluwatosin Okuwobi    | 30324874    | Testing Engineer         |
| Zohara Kamal          | 30302367    | FrontEnd Designer        |

### Contribution workflow

1. Create a branch from `main` for each feature or fix: `feature/<short-name>` or `fix/<short-name>`.
2. Commit using your own Git account so contributions are attributed correctly.
3. Open a pull request and get at least one review from a teammate before merging.

## Use of generative AI

_TODO: list the AI tools used, what they were used for, and how the team reviewed and adapted the output, as required by the course's academic integrity policy._
