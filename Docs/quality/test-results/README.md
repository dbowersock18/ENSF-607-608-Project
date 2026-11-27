# Test results

Saved results from automated regression, manual exploratory testing and non-functional testing. Execution evidence is available in JUnit XML, Cypress logs, screenshots and performance logs and CSV files.

| Suite | Tool | Passed | Failed | Duration | Evidence |
| --- | --- | ---: | ---: | --- | --- |
| Backend (API, services, repositories, events, database) | pytest | 193/193 | 0 | 18m 03s | [backend-junit.xml](backend-junit.xml) |
| Frontend unit and component tests | Vitest (jsdom) | 54/54 | 0 | 5.23s | [frontend-junit.xml](frontend-junit.xml) |
| End-to-end tests | Cypress | 14/14 | 0 | 1m 53s | [cypress-results.log](cypress-results.log) |
| **Total** | | **261/261** | **0** | | |

**Overall automated test pass rate:** 100%.

**Run on:** November 27, 2026, branch `main`. Python 3.13.9; Node.js 24.17.0 for Cypress.

The backend tests run against the hosted `app_test` MySQL database, which is rebuilt from `database/schema.sql`. Event tests use the in-memory event bus, plus the RabbitMQ bus where a broker URL is configured.

Cypress tests use the hosted `app_test` database, a local RabbitMQ broker with the `marketplace_e2e` virtual host, a backend API at `http://127.0.0.1:8001` and a frontend at `http://localhost:4173`. Exclusive access to the test database is required during execution.

## Regression testing

Regression testing was performed following recent application changes, including simulated payments, promotions and analytics reporting.

The initial Cypress regression returned 10 passed and 4 failed tests. Outdated assertions, authentication setup and cart initialization handling were corrected in the affected tests.

The final Cypress regression passed all 14 tests across nine specification files. The complete backend and frontend suites also passed.

- [Initial Cypress regression results](cypress-regression-initial.log)
- [Final Cypress regression results](cypress-results.log)

The 261 passed tests represent executable automated tests, not unique business acceptance criteria or complete requirements coverage.

## Manual exploratory testing

Three manual exploratory charters were executed on November 27, 2026, to supplement automated E2E coverage.

| Charter | Test ID | Feature | Result |
| --- | --- | --- | --- |
| EXP-01 | E2E-02 | Admin access | Passed with Observation |
| EXP-02 | E2E-06 | Store discovery | Passed with Observation |
| EXP-03 | E2E-13 | Order fulfilment (Pickup) | Passed with Observation |

All three charters passed within their revised functional scope, with three observations recorded and eight screenshots retained as evidence.

The exploratory results supplement the automated E2E coverage and are not included in the 261 automated test results.

Refer to [E2ETestResults.md](E2ETestResults.md#manual-exploratory-testing) for detailed results, observations and screenshot evidence.

## Non-functional testing

| Test category | Passed | Failed | Pass rate |
| --- | ---: | ---: | ---: |
| Compatibility and portability | 6/6 | 0 | 100% |
| Load testing | 3/3 | 0 | 100% |
| Stress testing | 2/2 | 0 | 100% |
| **Total** | **11/11** | **0** | **100%** |

Compatibility and portability testing covered Chrome, Safari and Firefox, including desktop, tablet and mobile screen sizes. All 42 manual checks passed.

Load testing evaluated 5, 10 and 20 simulated concurrent users. Stress testing evaluated 40 and 80 simulated concurrent users.

The five final load and stress tests processed 8,876 requests with zero failures. All tests satisfied the provisional performance acceptance criteria.

At 80 simulated concurrent users, the average response time was 11 ms, the P95 response time was 22 ms, and throughput was 37.59 requests per second.

Refer to [NonFunctionalTestResults.md](NonFunctionalTestResults.md) for detailed results, preliminary smoke tests, execution evidence, reproduction instructions and limitations.

## How to reproduce

Run each command from the specified directory.

**Backend — from `backend`:**

```bash
uv run pytest -v --junitxml=../Docs/quality/test-results/backend-junit.xml
```

**Frontend — from `frontend`:**

```bash
npx vitest run --reporter=default --reporter=junit --outputFile=../Docs/quality/test-results/frontend-junit.xml
```

**End-to-end — from `frontend`, after starting the isolated backend, worker and frontend:**

```bash
set -o pipefail
npx cypress run --e2e 2>&1 | tee ../Docs/quality/test-results/cypress-results.log
```

Refer to [IntegrationTestResults.md](IntegrationTestResults.md) and [E2ETestResults.md](E2ETestResults.md) for environment setup.

**Safety:** Stop the Cypress backend and worker before executing pytest. Confirm exclusive access to `app_test`, as pytest fixtures recreate the test database tables. Use an isolated RabbitMQ broker.

## Detailed test results

- [IntegrationTestResults.md](IntegrationTestResults.md): 22 verified integration scenarios.
- [E2ETestResults.md](E2ETestResults.md): 20 end-to-end scenarios verified within the revised scope, comprising 17 automated scenarios and three manual exploratory scenarios passed with observations.
- [UATTestResults.md](UATTestResults.md): 25 functional acceptance criteria supported by automated test evidence.
- [NonFunctionalTestResults.md](NonFunctionalTestResults.md): 6 compatibility and portability scenarios, 3 load tests and 2 stress tests.

System testing evidence is captured in the integration and E2E test results, covering complete application workflows, access control, data integrity, inventory management, and event processing.

The [test plan](../TestPlan.md) and [test strategy](../TestStrategy.md) describe the approach.

## Testing limitations

- Card payments and refunds use a simulated payment gateway; no real financial transactions are processed.
- Simulated card payment workflows are verified through backend tests. Cypress verifies payment-at-pickup receipts.
- Functional acceptance is supported by automated test evidence. Independent end-user usability evaluation and formal acceptance sign-off have not been established.
- Manual exploratory testing verified supported user account management, marketplace-based store discovery and pickup fulfilment. Reported-listing moderation, dedicated store-page navigation and separate fulfilment option selection were not verified.
- Backend authorization prevented unauthorized access to administrative data, although the frontend permitted navigation to the admin dashboard.
- Performance testing used a dedicated local environment, a small synthetic dataset and provisional acceptance criteria. Production capacity and the maximum system breaking point were not established.
- Performance testing covered read-only API operations.
- Responsive layout testing used browser emulation rather than physical mobile devices.
- The final backend execution reported one dependency deprecation warning and no test failures.
