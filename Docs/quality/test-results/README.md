# Test results

Saved results from the latest full run of the automated test suites, in JUnit XML format (readable by most CI tools and IDEs).

| Suite | Tool | Result | File |
| --- | --- | --- | --- |
| Backend (API, services, repositories, events, database) | pytest | **193 passed**, 0 failed | [backend-junit.xml](backend-junit.xml) |
| Frontend unit and component tests | Vitest (jsdom) | **54 passed**, 0 failed | [frontend-junit.xml](frontend-junit.xml) |

**Run on:** 2026-11-27, branch `docs/cleanup` (based on `main` at `03729d8`; documentation changes only), Python 3.13, Node 25.

The backend tests run against the hosted `app_test` MySQL database, which is rebuilt from `database/schema.sql`. Event tests use the in-memory event bus, plus the RabbitMQ bus where a broker URL is configured.

## How to reproduce

```bash
# Backend
cd backend
uv run pytest --junitxml=../Docs/quality/test-results/backend-junit.xml

# Frontend
cd frontend
npx vitest run --reporter=default --reporter=junit --outputFile=../Docs/quality/test-results/frontend-junit.xml
```

Manual and end-to-end results are recorded in this folder:

- [E2ETestResults.md](E2ETestResults.md): Cypress end-to-end tests
- [IntegrationTestResults.md](IntegrationTestResults.md): integration tests
- [UATTestResults.md](UATTestResults.md): user acceptance tests

The [test plan](../TestPlan.md) and [test strategy](../TestStrategy.md) describe the approach.
