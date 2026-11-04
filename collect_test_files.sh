
#!/usr/bin/env bash

# Run from the project root.
# This collects selected source files for test planning.
# It deliberately excludes .env files and credentials.

OUTPUT="test_review_bundle.txt"

FILES=(
  "Docs/API_Docs.md"
  "Docs/TestPlan.md"
  "Docs/TestStrategy.md"
  "backend/pyproject.toml"
  "backend/app/main.py"
  "backend/app/core/db.py"
  "backend/app/core/config.py"
  "backend/app/core/security.py"
  "backend/app/api/deps.py"
  "backend/app/api/routes/users.py"
  "backend/app/api/routes/listings.py"
  "backend/app/api/routes/orders.py"
  "backend/app/api/routes/notifications.py"
  "backend/app/services/listings.py"
  "backend/app/services/orders.py"
  "backend/app/repositories/listings.py"
  "backend/app/repositories/orders.py"
  "backend/tests/conftest.py"
  "backend/tests/integration/conftest.py"
  "backend/tests/api/test_event_endpoints.py"
  "backend/tests/events/test_order_flow.py"
  "backend/tests/integration/test_db_connection.py"
  "backend/tests/integration/test_rabbitmq_bus.py"
  "backend/tests/unit/test_event_bus.py"
  "frontend/package.json"
  "frontend/cypress.config.ts"
  "frontend/vitest.config.ts"
  "frontend/src/api/client.ts"
  "frontend/src/router/index.ts"
  "frontend/src/stores/auth.ts"
  "frontend/src/stores/market.ts"
  "frontend/src/views/MarketplaceView.vue"
  "frontend/src/views/NewListing.vue"
  "frontend/src/views/LoginView.vue"
  "frontend/src/views/RegisterView.vue"
  "frontend/cypress/e2e/example.cy.ts"
  "frontend/cypress/support/commands.ts"
  "frontend/cypress/support/e2e.ts"
)

: > "$OUTPUT"

for FILE in "${FILES[@]}"; do
  if [ -f "$FILE" ]; then
    {
      echo
      echo "=================================================="
      echo "FILE: $FILE"
      echo "=================================================="
      cat "$FILE"
    } >> "$OUTPUT"
  else
    echo "SKIPPED (not found): $FILE" >> "$OUTPUT"
  fi
done

echo "Created $OUTPUT"
echo "Review the file for secrets before sharing it."