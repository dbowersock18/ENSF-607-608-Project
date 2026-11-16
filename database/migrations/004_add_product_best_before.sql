-- Run once on existing databases before deploying the updated backend.
ALTER TABLE products ADD COLUMN best_before DATE NULL;
