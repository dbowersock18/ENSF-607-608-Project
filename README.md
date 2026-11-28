# ENSF 607/608 Term Project

Group 3's term project for ENSF 607 (Software Design and Architecture) and ENSF 608 (Database Systems) at the University of Calgary.

> **Virtual Farmers Market** is a web marketplace where local farms and bakeries sell surplus and near-best-before food, and buyers order it for pickup. Its event-driven backend reserves stock, expires unclaimed orders, warns sellers before food passes its best-before date and notifies everyone involved as things happen, so that more food is sold instead of wasted.

**Live demo:** https://market.tanwafx.com (see [Usage](#usage) for demo accounts)

## UN Sustainable Development Goal

**SDG 12: Responsible Consumption and Production**

SDG 12 target 12.3 is to halve food waste. The system works towards it at the point where food is most often wasted: surplus at local producers that does not sell in time.

| Feature | How it reduces food waste | Requirement |
| --- | --- | --- |
| **Best-before control** | Products are sellable until the end of their best-before day, then hidden from buyers and refused at checkout, so no one orders food past its date | FR-11 |
| **Best-before warnings** | The worker warns sellers the day before a product's date and recommends a promotion, so it can still sell | FR-11 |
| **Promotions** | Sellers discount surplus or near-date food; discounted products stand out in the marketplace and checkout charges the sale price | FR-10 |
| **Reservations that expire** | Food reserved for an order that is not picked up within an hour goes back on sale instead of sitting in a bag | FR-09 |
| **Item requests** | Buyers ask for food that is not listed; all sellers are told, and buyers are notified when a matching listing appears, so supply follows real demand | FR-12 |
| **Sustainability reports** | Buyers, sellers and admins see the food recovered, inventory use and regional impact of the marketplace | FR-15 |

See [Docs/requirements/](Docs/requirements/) for all requirements and [Docs/Sustainability_Reports.md](Docs/Sustainability_Reports.md) for how the reports are measured.

## Architecture overview

The system is a web application built on an **event-driven architecture**.

```
Vue frontend ──HTTP──▶ FastAPI (producer) ──event──▶ RabbitMQ (broker) ──▶ Worker (consumer) ──▶ action / DB update
                            │                                                     │
                            └─────────────────────── MySQL ───────────────-───────┘
```

| Role             | Component                                            |
| ---------------- | ---------------------------------------------------- |
| Event producers  | Backend services (`backend/app/services/`)           |
| Events           | Defined in `backend/app/events/definitions.py`       |
| Channel / broker | RabbitMQ (hosted on CloudAMQP)                       |
| Event consumers  | Worker process handlers (`backend/app/events/handlers/`) |
| Data store       | MySQL relational database                            |

Events include `OrderPlaced`, `OrderReserved`, `OrderCompleted`, `OrderExpired`, `ItemRequestMatched`, `ProductNearBestBefore` and `NotificationCreated`. See [Docs/architecture/event-flow.md](Docs/architecture/event-flow.md) for the flow diagrams (producer → event → broker → consumer → action) and [event-catalog.md](Docs/architecture/event-catalog.md) for every event.

## Tech stack

| Layer     | Technology                                           |
| --------- | ---------------------------------------------------- |
| Frontend  | Vue 3, TypeScript, Vite, Pinia, Vue Router           |
| Backend   | Python 3.13, FastAPI, SQLAlchemy 2                   |
| Database  | MySQL 8, hosted on Aiven                             |
| Broker    | RabbitMQ, hosted on CloudAMQP                        |
| Testing   | pytest (backend), Vitest and Cypress (frontend)      |
| Tooling   | uv, npm                                              |
| Hosting   | AWS Lightsail with Caddy (HTTPS); see [deploy/README.md](deploy/README.md) |

## Repository structure

```
.
├── backend/      # FastAPI API, event bus, and worker (see backend/README.md)
├── frontend/     # Vue 3 single-page app (see frontend/README.md)
├── database/     # schema.sql, seed.sql, and SQL queries (ENSF 608)
├── deploy/       # AWS Lightsail deployment scripts and configuration
└── Docs/         # requirements, architecture, database, and quality artifacts
```

## Getting started

### Environments

MySQL and RabbitMQ are hosted services, so you don't need to install either of them.

| Environment  | MySQL                    | RabbitMQ                 |
| ------------ | ------------------------ | ------------------------ |
| Development  | Hosted **dev** instance  | Hosted **dev** instance  |
| Live demo    | Same **dev** instance    | Same **dev** instance    |

The whole team and the live demo share the dev instances, so they all see the same data. Connection details are shared privately within the team and are never committed to the repository.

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

Use the live demo at https://market.tanwafx.com, or run it locally as above (http://localhost:5173).

### Demo accounts

From `database/seed.sql`. Every account uses the password `MarketDemo2026!`.

| Role | Usernames |
| --- | --- |
| Buyer | `demo_alex` (Calgary), `demo_jordan` (Calgary), `demo_sam` (Airdrie), `priya_s`, `marcus_l`, `aisha_k`, `liam_t`, `emily_c`, `noah_b`, `sofia_m`, `daniel_w`, `hannah_g` (no saved address) |
| Seller | `demo_garden` (Prairie Garden Stand, Cochrane), `demo_orchard` (Foothills Fruit and Preserves, Okotoks), `demo_bakery` (Neighbourhood Bread Basket, Calgary), `bow_valley_greens`, `red_deer_roots`, `strathcona_bakehouse`, `nose_creek_honey`, `three_sisters_berries` |
| Admin | `demo_admin` |

The seed has 8 farms and bakeries in 7 Alberta towns, about 50 products (some discounted or best before tomorrow), 40 orders from the last six weeks in every status, reviews and item requests. You can also register new buyer or seller accounts.

### Main workflows

- **Buyer:** browse and search the marketplace (filter by category, sort by expiry, price or discount, or show only products on sale), add products to the cart, check out, and follow orders on the buyer dashboard. Request items that are not listed, review completed orders, and read notifications in the account menu.
- **Seller:** create a store and listings with products, prices, stock and best-before dates; add promotions; complete or cancel orders; see open item requests; and view sustainability reports from the seller dashboard.
- **Admin:** manage users, listings, reviews and orders, and view every event in the event log.

### Seeing an event flow

1. As a seller, create a listing with a product in stock.
2. As a buyer, add it to the cart and check out. The order shows **placed**, then becomes **reserved** a moment later: the worker's inventory consumer handled `OrderPlaced` and published `OrderReserved`.
3. Both users get a notification pop-up, pushed live through `NotificationCreated`.
4. As the seller, complete the order: `OrderCompleted` removes the reserved stock and the buyer is notified.

Other flows to try:
- **Pay by card with a test card** (no real card is charged; use any future expiry date and any CVC):

  | Card number | Result |
  | --- | --- |
  | `4242 4242 4242 4242` | Approved: `PaymentSucceeded`, the order is paid and ready for pickup |
  | `4000 0000 0000 0002` | Declined: `PaymentFailed`, the order becomes **payment-failed** and the stock goes back on sale |
  | `4000 0000 0000 9995` | Declined for insufficient funds |

  Choose **Pay at pickup** to skip the card step.
- **Cancel an order** (`OrderCancelled` returns the stock, and refunds a paid card order).
- **Leave a reservation for an hour** (`OrderExpired`).
- **Set a product's best-before date to tomorrow** (`ProductNearBestBefore`, within 5 minutes).
- **Request an item, then list it** (`ItemRequestMatched`).

To watch events move: the worker's terminal logs each event it receives, the admin event log (`GET /api/events`) records every event, and the RabbitMQ management UI (linked from the CloudAMQP console) shows the exchange and queues. Stop the worker to see events wait in their queues until it starts again.

## Testing

```bash
# Backend (uses the hosted app_test database)
cd backend && uv run pytest

# Frontend unit tests
cd frontend && npm run test:unit

# Frontend end-to-end tests
cd frontend && npm run test:e2e
```

The [test plan](Docs/quality/TestPlan.md) and [test strategy](Docs/quality/TestStrategy.md) describe the approach. Saved results from the latest full run are in [Docs/quality/test-results/](Docs/quality/test-results/).

## Documentation

| Artifact                         | Location                                       |
| -------------------------------- | ---------------------------------------------- |
| Functional and non-functional requirements, user stories, use case diagram | [Docs/requirements/](Docs/requirements/) |
| Event flow diagrams and event catalogue | [Docs/architecture/](Docs/architecture/) |
| Database (ENSF 608): ER diagram, logical model, normalization, data dictionary, SQL operations and results, database tests | [Docs/database/](Docs/database/), [database/](database/) |
| Test plan, test strategy and test results | [Docs/quality/](Docs/quality/) (test plan, test strategy, test results) |
| API reference | [Docs/API_Docs.md](Docs/API_Docs.md) |
| Sustainability reports | [Docs/Sustainability_Reports.md](Docs/Sustainability_Reports.md) |
| Deployment | [deploy/README.md](deploy/README.md) |
| SQL schema, migrations, seed data, queries | [database/](database/) |

## Team

| Member                | UCalgary ID | Primary responsibilities |
| --------------------- | ----------- | ------------------------ |
| Dylan Bowersock       | 10106164    | Project Manager          |
| Zainulabdeen Jelani   | 30090642    | Database & FrontEnd Developer |
| Xingxu Liu            | 30321312    | Backend & Database Developer |
| Moshood Awari-Yusuf   | 30305178    | Software Architect       |
| Oluwatosin Okuwobi    | 30324874    | Testing Engineer         |
| Zohara Kamal          | 30302367    | FrontEnd Designer        |

### Contribution workflow

1. Create a branch from `main` for each feature or fix: `feature/<short-name>` or `fix/<short-name>`.
2. Commit using your own Git account so contributions are attributed correctly.
3. Open a pull request and get at least one review from a teammate before merging.

## Use of generative AI

As required by the course's academic integrity policy, this section lists the generative AI tools used, what they were used for, and how the output was reviewed. Team members remain responsible for all submitted code and can explain it.

| Tool | Used by | Used for | How the output was reviewed and adapted |
| --- | --- | --- | --- |
| Claude Code (Anthropic) | Moshood Awari-Yusuf | Event-driven backend (event bus, RabbitMQ consumers, worker timers); notifications with live push; marketplace catalog and admin order endpoints; add-to-cart feedback and session expiry in the frontend; AWS Lightsail deployment; drafts of the requirements, use case diagram and architecture documents | Every change was reviewed, tested (automated tests added for each feature), discussed in pull requests and adapted before merging. Documentation drafts were reviewed and edited by the team |
| Microsoft Co Pilot| Dylan Bowersock | Understanding GUI implementation, Vue/TypeScript and FastAPI syntax, API integration, debugging, and identifying opportunities to refactor frontend code | I reviewed, tested, and adapted suggestions to the project's existing architecture and requirements. AI supported implementation and learning, while the team's core architecture, database design, event flow, business logic, integration, and testing remained team-developed |
| ChatGPT | Oluwatosin Okuwobi | Concept clarification, brainstorming test scenarios, reviewing test plans and strategies, suggesting test implementations, troubleshooting test failures, reviewing sustainability reporting logic, evaluating test results, and improving documentation structure and formatting. | AI-generated suggestions, code and documentation drafts were manually reviewed and adapted to project requirements. Test implementations were validated through execution, and documented results were checked against actual test evidence. |
| OpenAI Codex | Zain Jelani | Used to assist with implementing backend entities, integrating some frontend features, troubleshooting issues, and drafting documentation. I also used it to compare requirements and database documentation with the implementations to ensure we didn’t forget to include any important functionalities. | I remained responsible for the main design decisions and used AI to assist with boilerplate code, troubleshooting, and learning how to implement unfamiliar functionality. I reviewed suggestions against our proposal, existing code and implemented simpler approaches when they introduced unnecessary complexity. |
| ChatGPT, Copilot | Zohara Kamal | Exploratory testing of the order and review workflow (placing an order, posting and editing reviews, edge cases, GUI implementation and permission checks) and summarising the issues found | Findings were checked by the team in the app then confirmed issues were logged and fixed; test data created during testing was cleaned up |
| ChatGPT | Xingxu Liu | Concept clarification for Python, FastAPI, authentication, database transactions and event-driven architecture; reviewing backend logic and SQL queries; troubleshooting API and database errors; drafting API documentation. | Suggestions and drafts were manually reviewed and understood to our project’s requirements. Changes were revised and documentation was checked. |


Commits and pull requests made with AI assistance are marked with a `Co-Authored-By` line or an "AI use" note in the pull request description.

## Appendix
### Refactoring Example
We refactored the frontend continuously throughout development to improve organization and maintainability. Some examples:

- The front end was developed first, and constructed using dummy data at first, but throughout the project was continuously refactored to include event driven architecture as it became available.
- API calls and shared state were moved out of individual Vue components and centralized in the Pinia market store. 
- We also separated concerns within the seller dashboard by treating inventory, listings, promotions, item requests, reviews, and orders as distinct features rather than combining their logic. 
- Listing management was further refactored so that listing information and associated product information could be edited through their appropriate API endpoints while still being presented through a single interface. 

Overall, the refactoring reduced duplicated code and made the responsibilities of the store and Vue components clearer. 

A specific example, one of many, of API refactoring and Agile Development can be found within Issue #114, PR #68 Add Admin - Orders endpoint.  
