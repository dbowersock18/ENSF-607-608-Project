# Test Plan: Virtual Farmers Market

## 1. Purpose

The purpose of this test plan is to verify that the Virtual Farmers Market application meets its functional and quality requirements. Testing will cover the Vue frontend, FastAPI backend, MySQL database, RabbitMQ messaging, and integration between these components.

## 2. Scope

**In scope**

- User registration, login, and role-based access for buyers, sellers, and admins.
- Product listings, listing management, and inventory.
- Shopping cart and order creation.
- Billing or payment-status handling, according to the implemented requirements.
- Delivery or pickup status.
- Notifications and RabbitMQ event processing.
- Database integrity and API error handling.
- Integration, E2E, regression, and UAT testing.

**Out of scope**

- Real-money payment processing.
- Third-party services not included in the agreed requirements.
- Production-scale load testing beyond the team's available infrastructure.

## 3. Test objectives

- Confirm that implemented features meet their acceptance criteria
- Verify correct storage and retrieval of data in MySQL.
- Verify that only authorized users can perform permitted actions.
- Verify that RabbitMQ events are processed correctly, including failures and retries.
- Detect and document defects before release.
- Provide evidence that critical user workflows are working.

## 4. Test levels and tools

- Unit testing: pytest for Python logic; Vitest for Vue components and Pinia stores.
- Integration testing: pytest with a test database and controlled RabbitMQ instance; API and database integration tests.
- E2E testing: Cypress for browser-based user workflows.
- UAT: agreed business scenarios executed by representative users or team members acting in user roles.
- Regression testing: rerun relevant automated tests after code or configuration changes.

## 5. Test environment

- Frontend: Vue 3, TypeScript, Vite, Pinia, Vue Router.
- Backend: Python 3.13, FastAPI, SQLAlchemy 2.
- Database: isolated development/test MySQL instance.
- Message broker: isolated test RabbitMQ instance or test virtual host.
- Test tools: pytest, Vitest, Cypress, uv, npm.

Tests must not create, modify, or delete production data. Credentials and connection strings must come from environment configuration and must not be committed to source control.

## 6. Test data

Use synthetic test users, listings, inventory quantities, orders, and event messages. Prepare valid, invalid, boundary, duplicate, and unauthorized test scenarios. Reset or isolate data between tests to avoid order-dependent results.

## 7. Entry criteria

- Requirements and initial acceptance criteria are available.
- The relevant code and test environment are accessible.
- Database schema and API contracts are sufficiently stable for the feature being tested.
- Required test accounts and test data are prepared.

## 8. Exit criteria

- All critical test cases have been executed.
- Critical buyer and seller workflows pass.
- No unresolved critical defects remain; any accepted high-severity defects are documented with approval.
- Automated test results, defect records, and UAT outcomes are documented.
- The team agrees that remaining known issues do not prevent the planned demonstration or release.

## 9. Defect management

Each defect should include an ID, title, environment, build or commit, reproduction steps, expected result, actual result, severity, priority, evidence, owner, and status. Retest fixes and run relevant regression tests.

## 10. Deliverables

- Approved test plan.
- Test case register.
- Test data specification.
- Automated test scripts.
- Execution results and defect log.
- Integration and E2E test evidence.
- UAT results and final test summary.

## 11. Test priority

Use these priorities to decide what to test first.

| Priority | Meaning | Examples |
| --- | --- | --- |
| P0 — Critical | Blocks core use or risks data integrity/security | Order creation corrupts inventory; unauthorized user accesses protected data |
| P1 — High | Major workflow fails | Buyer cannot submit an order; seller cannot publish a listing |
| P2 — Medium | Important feature partially fails | Notification is delayed; filter returns incorrect results |
| P3 — Low | Minor issue with a workaround | Cosmetic alignment problem |
