# Test Strategy: Virtual Farmers Market

The test levels used in the project. The [test plan](TestPlan.md) covers scope, environment, entry and exit criteria, and defect management.

## Unit testing

**Tools:** pytest, Vitest

Test individual functions, services, Vue components, Pinia stores, and business rules in isolation. Examples include rejecting a negative listing price or calculating an order total correctly.

## Integration testing

**Tools:** pytest, test MySQL, test RabbitMQ, Vitest where appropriate

Verify that components work together: FastAPI with SQLAlchemy and MySQL, API authorization with user roles, and RabbitMQ producers with consumers. Check that database changes and event processing behave as intended.

## End-to-end (E2E) testing

**Tool:** Cypress

Verify complete workflows through the browser, backend, and database. For example, a buyer logs in, browses a listing, adds it to a cart, submits an order, and sees confirmation.

## User acceptance testing (UAT)

**Tools:** browser, prepared scenarios, test evidence

Buyers, sellers, and admins—or team members acting in those roles—verify that the application meets agreed requirements and is usable for real tasks.
