# Virtual Farmers Market --- Sustainability Reports

## 1. Purpose

This document defines the simplified reporting features for the Virtual
Farmers Market, aligned with **UN Sustainable Development Goal 12:
Responsible Consumption and Production**.

The reporting system will use the existing database schema. **No
database schema changes are planned for this implementation.**

Reports must be scoped by the authenticated user's role:

-   **Administrators:** marketplace-wide information and access to all
    sellers, stores and regions.
-   **Sellers:** information belonging only to their own store(s).
-   **Buyers:** information about their own completed purchases and
    contributions.
-   **Unauthenticated users:** no access to reports.

## 2. Report overview

### Administrator dashboard

  -----------------------------------------------------------------------
  Report                              Key information
  ----------------------------------- -----------------------------------
  Marketplace Activity                Total listings, active listings,
                                      total orders and completed orders

  Food Recovery                       Quantity of products sold through
                                      completed orders

  Inventory Utilization               Available, reserved and sold
                                      quantities

  Regional Impact                     Orders and product quantities
                                      grouped by store region
  -----------------------------------------------------------------------

Administrators may view aggregated marketplace-wide results and, where
appropriate, inspect results by seller, store or region.

### Seller dashboard

  -----------------------------------------------------------------------
  Report                              Key information
  ----------------------------------- -----------------------------------
  Sales Activity                      Orders received, completed orders
                                      and completed order value

  Food Recovery                       Quantity of products sold through
                                      completed orders

  Inventory Summary                   Product quantities available,
                                      reserved and sold

  Store Performance                   Orders and sales grouped by the
                                      seller's own store(s)
  -----------------------------------------------------------------------

A seller must only see data associated with stores they own. The API
must derive the seller identity from the authenticated session, not
trust a seller or store ID supplied by the client.

### Buyer dashboard

  -----------------------------------------------------------------------
  Report                              Key information
  ----------------------------------- -----------------------------------
  My Purchases                        Completed orders and total
                                      completed order value

  My Food Contribution                Quantity purchased through
                                      completed orders

  Local Shopping                      Number of distinct sellers
                                      supported through completed orders
  -----------------------------------------------------------------------

A buyer must only see their own purchasing information. Buyer reports
must not expose other buyers' information or private seller-level
business data.

## 3. Definitions and measurement rules

Use consistent definitions across the reports:

-   **Completed order:** an order whose status is `completed`. In the
    current application this represents seller completion/handover; it
    does not prove that payment was processed.
-   **Completed order value:** the sum of `orders.total_amount` for
    completed orders. Do not label this as verified payment revenue.
-   **Quantity sold/purchased:** the sum of `order_items.quantity` for
    completed orders.
-   **Active listing:** a listing with `listings.is_active = TRUE` whose
    associated store also has `stores.is_active = TRUE`.
-   **Seller supported:** a distinct seller account associated with a
    store in which the buyer has a completed order.
-   **Region:** use the store's address (`stores.address_id` →
    `addresses`) and group by the available geographic fields, such as
    province and city.

### Units

Product quantities may use different units (for example, kg, g, bunches
or individual items). Do not combine unlike units and label the result
as kilograms. Where quantities are aggregated across products, show the
recorded quantity with a clear unit limitation, or group the totals by
unit.

## 4. Existing database sources

The reports should be calculated from existing tables:

  -----------------------------------------------------------------------
  Table                               Reporting use
  ----------------------------------- -----------------------------------
  `users`                             Count buyers and sellers; identify
                                      authenticated users and roles

  `listings`                          Total and active listing counts

  `stores`                            Seller ownership, store status and
                                      regional grouping

  `addresses`                         Store city, province and country

  `products`                          Product names, categories and units

  `inventory`                         Current available and reserved
                                      inventory quantities

  `orders`                            Buyer, store, order status, order
                                      value and order dates

  `order_items`                       Product quantities and order-item
                                      snapshots
  -----------------------------------------------------------------------

No new sustainability or reporting tables are required for the initial
implementation.

## 5. Current limitations and honest reporting

The current schema supports marketplace activity and purchase reporting,
but it does not capture every sustainability outcome.

  ------------------------------------------------------------------------
  Metric or claim                     Supported now? Reporting guidance
  --------------------- ---------------------------- ---------------------
  Completed orders                               Yes Count orders with
                                                     status `completed`

  Completed order value                          Yes Report as order
                                                     value, not confirmed
                                                     payment revenue

  Quantity sold or                               Yes Retain or group by
  purchased                                          recorded unit

  Current available and                          Yes Read from `inventory`
  reserved inventory                                 

  Historical quantity                             No Do not claim a
  originally added to                                complete historical
  inventory                                          stock-added total

  Actual surplus food                      Partially Completed marketplace
  recovered                                          sales can be reported
                                                     as food sold through
                                                     the marketplace; do
                                                     not claim every item
                                                     was otherwise
                                                     destined for disposal

  Food actually                                   No No discard/waste
  discarded or wasted                                tracking is currently
                                                     stored

  Verified kilograms of                           No Do not present as a
  food waste prevented                               measured result

  Food consumed by a                              No A purchase does not
  buyer                                              prove consumption

  Store region               Yes, where address data Use the store's
                                              exists linked address
  ------------------------------------------------------------------------

If estimated food-waste avoidance is introduced in a future version,
document the methodology, assumptions and conversion factors clearly and
label the result as an estimate.

## 6. Backend implementation structure

Keep reporting logic in a dedicated module following the existing
application structure:

``` text
backend/
└── app/
    ├── api/
    │   └── routes/
    │       └── reports.py
    ├── repositories/
    │   └── reports.py
    ├── schemas/
    │   └── reports.py
    ├── services/
    │   └── reports.py
    └── main.py
```

Responsibilities:

-   `repositories/reports.py`: read-only SQL queries and aggregation.
-   `services/reports.py`: reporting service logic and calls to the
    repository.
-   `schemas/reports.py`: typed response schemas.
-   `api/routes/reports.py`: authenticated API endpoints and HTTP
    responses.
-   `main.py`: register the reports router.

Use the existing authentication dependency `get_current_market_user` for
report endpoints. It supports the `buyer`, `seller` and `admin` roles.
The authenticated user dictionary currently includes `id` and `role`.

## 7. Initial API endpoint

The first endpoint being implemented is:

``` http
GET /api/reports/marketplace-activity
```

It returns role-specific data:

-   Admin: marketplace-wide listing, order, order-value, quantity, buyer
    and seller statistics.
-   Seller: listing and order statistics for the seller's own stores.
-   Buyer: the buyer's own order, completed order value, quantity
    purchased and distinct sellers supported.

The client must not supply a role or user ID to select whose report is
returned. Those values must come from the authenticated user.

## 8. Implementation sequence

Implement and test one report at a time.

1.  **Marketplace Activity** --- implement the endpoint for
    administrators, sellers and buyers; verify role-based data
    isolation.
2.  **Food Recovery** --- report completed-order quantities, with units
    preserved and careful wording about what recovery means.
3.  **Inventory Utilization** --- report current available/reserved
    stock and completed-order quantities; avoid unsupported historical
    utilization percentages.
4.  **Regional Impact** --- group order activity and quantities using
    store address information.
5.  **Frontend dashboards** --- show only the report cards and figures
    permitted for the signed-in user's role.

## 9. Testing and security checklist

For each report:

-   [ ] Administrator can retrieve marketplace-wide results.
-   [ ] Seller can retrieve results for their own store(s) only.
-   [ ] Buyer can retrieve their own results only.
-   [ ] A seller cannot access another seller's data by changing request
    parameters.
-   [ ] A buyer cannot access another buyer's data.
-   [ ] Unauthenticated requests are rejected.
-   [ ] Unsupported roles are rejected.
-   [ ] Empty datasets return zero values rather than `NULL` where
    appropriate.
-   [ ] Decimal amounts and quantities retain appropriate precision.
-   [ ] Quantities with different units are not misleadingly combined.
-   [ ] Reports are read-only and do not modify the database.
-   [ ] Tests use the intended test database and do not modify the
    development or production database.

## 10. Current implementation status

  -----------------------------------------------------------------------
  Component                           Status
  ----------------------------------- -----------------------------------
  `app/repositories/reports.py`       Created

  `app/services/reports.py`           Created

  `app/schemas/reports.py`            Created

  `app/api/routes/reports.py`         Created

  Reports router registration in      Added and confirmed in OpenAPI
  `app/main.py`                       

  Authentication ID and role fields   Verified (`id`, `role`)

  API execution with admin account    Pending

  API execution with seller account   Pending

  API execution with buyer account    Pending

  Remaining three reports             Not started

  Frontend report dashboards          Not started
  -----------------------------------------------------------------------

### Current testing note

The reports endpoint appears in the application's OpenAPI paths. Actual
endpoint testing is still pending. A recent attempt to start the worker
failed because the machine could not resolve the configured Aiven MySQL
hostname. The worker is separate from the FastAPI API server; restore
database connectivity and start the API before testing the endpoint.

------------------------------------------------------------------------

**Scope principle:** Keep the reports simple, role-specific, read-only
and honest about what the existing data can measure. Do not modify the
database schema for this initial reporting implementation.
