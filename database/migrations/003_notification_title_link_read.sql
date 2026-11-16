-- Migration for databases created before personalised notifications (e.g. the shared dev database).
-- New databases get these columns from schema.sql and do not need this file.
-- Run ONCE against the dev database, then against prod, after the PR is merged.
-- Requires migrations 001 and 002 to have been run first.

-- Each notification now has a short title, an optional link to the page it concerns,
-- and a read/unread flag for the unread badge.
ALTER TABLE notifications
    ADD COLUMN title VARCHAR(120) NOT NULL DEFAULT '' AFTER type,
    ADD COLUMN link VARCHAR(255) NULL AFTER message,
    ADD COLUMN is_read BOOLEAN NOT NULL DEFAULT FALSE AFTER severity,
    ADD INDEX idx_notifications_unread (user_id, is_read);

-- Existing notifications are old news: mark them read so nobody starts with a large badge.
UPDATE notifications SET is_read = TRUE;
