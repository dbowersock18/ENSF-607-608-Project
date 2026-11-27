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
System testing
Tools: Cypress, pytest, MySQL, RabbitMQ

Verify the complete application against its functional and applicable quality requirements. Reuse E2E and integration test evidence to assess user workflows, component interoperability, access control, data integrity, inventory management, and event processing. Additional non-functional testing is performed where required and supported by the available infrastructure.

## User acceptance testing (UAT)

**Tools:** browser, prepared scenarios, test evidence

Buyers, sellers, and admins—or team members acting in those roles—verify agreed business scenarios. Automated integration and E2E evidence supports functional acceptance criteria. Independent end-user usability evaluation and formal acceptance sign-off are recorded separately where performed.

## Regression testing

**Tools:** pytest, Vitest, Cypress

Rerun relevant automated tests after application, configuration, or test changes to confirm that previously working functionality remains unaffected.

## Compatibility and portability testing

**Tools:** Chrome, Safari, Firefox, browser developer tools

Verify application functionality across browsers and responsive layouts using representative desktop, tablet, and mobile screen sizes.

## Load testing

**Tool:** Locust

Evaluate API response times, throughput, and request failure rates under controlled concurrent user workloads. Cover catalog browsing, listing retrieval, product search, and product details.

## Stress testing

**Tool:** Locust

Increase concurrent user workloads beyond the selected baseline to evaluate performance degradation, request failures, and system stability within safe infrastructure limits.

## Performance testing approach

- Use a dedicated local MySQL database and isolated RabbitMQ virtual host.
- Perform a smoke test before increasing concurrent users.
- Increase workloads incrementally and review results before proceeding.
- Measure average response time, P95 response time, throughput, and failure rate.
- Stop testing if persistent failures, timeouts, or resource exhaustion occur.
- Save execution logs and CSV statistics as test evidence.
- Use provisional performance benchmarks where formal capacity requirements are unavailable.
- Limit conclusions to the tested environment, dataset, and API operations.
