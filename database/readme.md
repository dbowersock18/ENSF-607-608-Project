# Database

SQL for the MySQL 8 database (ENSF 608). The backend connects to it with SQLAlchemy using `DATABASE_URL` in `backend/.env`; see [backend/README.md](../backend/README.md).

| File | Purpose |
| --- | --- |
| [schema.sql](schema.sql) | Creates every table. The source of truth for the database design; the backend tests rebuild the `app_test` database from it on every run |
| [seed.sql](seed.sql) | Demo data: the accounts listed in the root README, 8 Alberta farms and bakeries with about 50 products, 40 orders from the last six weeks (with receipts, payments and pickups), promotions, reviews and item requests. Dates are relative to the day it is loaded. Checked by `backend/tests/integration/test_seed.py` |
| [drop_all.sql](drop_all.sql) | Drops every table, to reset a development database. **Deletes all data** |
| [migrations/](migrations/) | Changes for databases created before a feature was added, run once each in number order (see [backend/README.md](../backend/README.md#migrations)) |
| [queries/](queries/) | SQL queries |

The tables, columns, relationships and constraints are documented in [Docs/database/databaseDocumentation.md](../Docs/database/databaseDocumentation.md), with the ER diagram in [Docs/database/](../Docs/database/).

## Resetting a development database

Run these in MySQL Workbench against the development database only, never against a shared database without agreeing it with the team:

1. `drop_all.sql`
2. `schema.sql`
3. `seed.sql`

## Changing the schema

1. Change `schema.sql` (and `seed.sql` and `drop_all.sql` if needed) in a pull request.
2. If existing databases need the change, add a numbered file to `migrations/`.
3. Update the [database documentation](../Docs/database/databaseDocumentation.md).
