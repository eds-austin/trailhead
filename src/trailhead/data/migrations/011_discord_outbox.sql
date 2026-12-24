-- Alerts waiting to reach Discord. A row is added when an alert is logged and removed once Discord has accepted it,
-- so an alert that couldn't be sent is tried again. `claimed_at` marks rows that are being sent right now.
CREATE TABLE discord_outbox (
  id INTEGER PRIMARY KEY,
  embed TEXT NOT NULL,     -- the alert as a Discord embed (JSON)
  queued_at TEXT NOT NULL, -- UTC
  claimed_at TEXT          -- UTC
);
