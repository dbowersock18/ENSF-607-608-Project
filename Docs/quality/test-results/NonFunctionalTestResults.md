# Non-Functional Test Results

**Application:** Virtual Farmers Market

**Execution date:** November 27, 2026

**Branch:** `main`

## 1. Test Summary

| Test category | Passed | Failed | Result |
| --- | ---: | ---: | --- |
| Compatibility and portability | 6/6 | 0 | Pass |
| Load testing | 3/3 | 0 | Pass |
| Stress testing | 2/2 | 0 | Pass |
| **Total** | **11/11** | **0** | **Pass** |

Results represent final planned scenarios. Preliminary smoke tests are reported separately.

## 2. Compatibility and Portability Testing

### Browser compatibility

| Test scenario | Chrome (COMP-01) | Safari (COMP-02) | Firefox (COMP-03) |
| --- | --- | --- | --- |
| Marketplace display | Pass | Pass | Pass |
| Buyer login | Pass | Pass | Pass |
| Product search | Pass | Pass | Pass |
| Add to cart | Pass | Pass | Pass |
| Cart quantity and total | Pass | Pass | Pass |
| Buyer reports | Pass | Pass | Pass |
| Seller login | Pass | Pass | Pass |
| Seller reports | Pass | Pass | Pass |
| **Total** | **8/8** | **8/8** | **8/8** |

### Responsive layout testing

| Test scenario | Desktop (COMP-04) | Tablet (COMP-05) | Mobile (COMP-06) |
| --- | --- | --- | --- |
| Screen size | 1440 × 900 | 768 × 1024 | 390 × 844 |
| Marketplace layout | Pass | Pass | Pass |
| Navigation | Pass | Pass | Pass |
| Login form | Pass | Pass | Pass |
| Shopping cart | Pass | Pass | Pass |
| Reports layout | Pass | Pass | Pass |
| Overall layout | Pass | Pass | Pass |
| **Total** | **6/6** | **6/6** | **6/6** |

**Result:** All 42 manual checks passed (24 browser compatibility and 18 responsive layout checks).

## 3. Performance Testing

### Test environment

| Component | Configuration |
| --- | --- |
| Testing tool | Locust 2.47.0 |
| Backend | FastAPI, Python 3.13.9 |
| API host | `http://127.0.0.1:8001` |
| Database | Local MySQL 8.4.11 (`app_performance`) |
| RabbitMQ virtual host | `marketplace_performance` |
| Test data | Synthetic records from `database/seed.sql` |
| Dataset | 7 users, 3 stores, 5 listings, 12 products, 3 orders |
| User wait time | 1–3 seconds |
| Request timeout | 10 seconds |

### Test scenarios

Test script: [locustfile.py](../../../backend/tests/performance/locustfile.py).

| Test ID | Scenario | API endpoint | Weight |
| --- | --- | --- | ---: |
| PERF-01 | Browse catalog | GET `/api/products/catalog?pageSize=100` | 4 |
| PERF-02 | Browse listings | GET `/api/listings` | 2 |
| PERF-03 | Search products | GET `/api/products/catalog?q=carrots` | 3 |
| PERF-04 | View product details | GET `/api/products/{id}` | 1 |

### Acceptance criteria

Formal performance and concurrent user capacity requirements were unavailable. The following provisional criteria were selected:

| Metric | Acceptance criterion |
| --- | --- |
| Success rate | 100% |
| Average response time | ≤ 500 ms |
| P95 response time | ≤ 1,000 ms |
| Failed requests and timeouts | 0 |
| Scenario coverage | 4/4 |

A workload of 20 simulated concurrent users was selected as the normal-load benchmark.

### Preliminary smoke testing

| Test run | Users | Duration | Requests | Failures | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| Initial hosted smoke | 1 | 60s | 27 | 2 | Fail |
| Hosted smoke retest | 1 | 60s | 28 | 1 | Fail |
| Initial local smoke | 1 | 60s | 31 | 0 | Partial |
| Local smoke retest | 1 | 120s | 61 | 0 | Pass |

Hosted smoke tests encountered HTTP 500 and 404 responses. Backend logs identified a database table definition change during a transaction, indicating shared-environment interference. The exact source was not established.

Testing was moved to a dedicated local database and RabbitMQ virtual host. The initial local smoke test covered three of four scenarios. Increasing the duration to 120 seconds allowed all four scenarios to execute successfully.

### Load and stress test results

Each test ran for 120 seconds. Load tests used a spawn rate of two users per second, while stress tests used five users per second.

| Test ID | Users | Requests | Failures | Avg. (ms) | P95 (ms) | Requests/s | Result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| LOAD-01 | 5 | 296 | 0 | 15 | 25 | 2.49 | Pass |
| LOAD-02 | 10 | 594 | 0 | 12 | 19 | 4.97 | Pass |
| LOAD-03 | 20 | 1,149 | 0 | 11 | 18 | 9.61 | Pass |
| STRESS-01 | 40 | 2,335 | 0 | 11 | 25 | 19.51 | Pass |
| STRESS-02 | 80 | 4,502 | 0 | 11 | 22 | 37.59 | Pass |
| **Total** | | **8,876** | **0** | | | | **Pass** |

All five tests executed all four performance scenarios and satisfied the provisional acceptance criteria.

Throughput increased from 9.61 requests/s at 20 users to 37.59 requests/s at 80 users, while average response time remained at 11 ms.

Including the successful local smoke retest, 8,937 requests were processed across successful runs without failures.

## 4. Execution Evidence

| Test run | Execution log | Statistics |
| --- | --- | --- |
| Hosted smoke retest | [Log](performance-smoke.log) | [CSV](performance-smoke_stats.csv) |
| Initial local smoke | [Log](performance-smoke-local.log) | [CSV](performance-smoke-local_stats.csv) |
| Local smoke retest | [Log](performance-smoke-local-retest.log) | [CSV](performance-smoke-local-retest_stats.csv) |
| LOAD-01 | [Log](performance-load-05.log) | [CSV](performance-load-05_stats.csv) |
| LOAD-02 | [Log](performance-load-10.log) | [CSV](performance-load-10_stats.csv) |
| LOAD-03 | [Log](performance-load-20.log) | [CSV](performance-load-20_stats.csv) |
| STRESS-01 | [Log](performance-stress-40.log) | [CSV](performance-stress-40_stats.csv) |
| STRESS-02 | [Log](performance-stress-80.log) | [CSV](performance-stress-80_stats.csv) |

Additional statistics history, failure and exception CSV files are retained for each saved run. The initial hosted smoke test was captured in terminal output only.

Final metrics are taken from execution logs. Minor differences in CSV request counts are consistent with periodic recording before shutdown.

## 5. Test Reproduction

Configure and verify `DATABASE_URL` and `RABBITMQ_URL` for the dedicated local performance environment. Initialize the database using `database/schema.sql` and `database/seed.sql` if required. Do not use production or shared test databases.

Start the API from `backend`:

```bash
uv run fastapi run app/main.py --host 127.0.0.1 --port 8001
```

From a separate terminal in `backend`, execute:

```bash
set -o pipefail
uv run locust -f tests/performance/locustfile.py \
  --headless \
  --host http://127.0.0.1:8001 \
  --users 20 \
  --spawn-rate 2 \
  --run-time 120s \
  --csv ../Docs/quality/test-results/performance-load-20-retest \
  2>&1 | tee ../Docs/quality/test-results/performance-load-20-retest.log
```

Adjust the user count and spawn rate according to the workload. Use unique output filenames to preserve existing evidence. Stop testing if persistent failures, timeouts or resource exhaustion occur.

## 6. Testing Limitations

- Performance benchmarks are provisional and results are limited to the local environment and synthetic dataset.
- Maximum system capacity and production performance were not established.
- Performance testing covered read-only API operations, excluding concurrent checkout, payments, inventory updates and asynchronous event processing.
- CPU and memory utilization were not quantified.
- The dataset was insufficient to exercise the 100-product pagination boundary.
- Responsive testing used browser emulation rather than physical devices. Cross-platform deployment portability was not evaluated.
- Endurance and disaster recovery testing were not performed.

Refer to the [Test Plan](../TestPlan.md) and [Test Strategy](../TestStrategy.md) for the overall testing approach.