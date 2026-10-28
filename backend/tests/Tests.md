
## Backend unit test script

It adds tests for multiple subscribers, events with empty payloads, and preserving event order. These tests use the in-memory event bus and do not require MySQL or RabbitMQ.

From the backend directory:
```bash
    uv run pytest tests/unit/test_event_bus_extra.py -v
```
In case the Database URL hasn't been fixed, use a workaround:
```bash
    TEST_DATABASE_URL='' uv run pytest tests/unit/test_event_bus_extra.py -v
```

Then run all backend unit tests:
```bash
    uv run pytest tests/unit -v
```
In case the Database URL hasn't been fixed, use a workaround:
```bash
    TEST_DATABASE_URL='' uv run pytest tests/unit -v
```

## API integration test script

API tests use your client fixture, which depends on the database fixture

Note: Do not run until TEST_DATABASE_URL is valid and points to the dedicated test database.

Once configured, run from the backend directory:

```bash
    uv run pytest tests/api/test_listing_validation.py -v #Run one specific test file

    uv run pytest tests/api -v #Run all API tests
```
In case the Database URL hasn't been fixed, use a workaround:
```bash
    TEST_DATABASE_URL='' uv run pytest tests/unit -v
```