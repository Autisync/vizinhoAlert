-- 1.2.0: alerts from the web scan page, owner replies, languages, driver notes.
-- Safe to run on a live database: only adds columns and relaxes two NOT NULLs.

-- Which language this phone wants push messages in ("pt" or "en").
ALTER TABLE devices ADD COLUMN IF NOT EXISTS locale VARCHAR(8);
-- Senders who used the web scan page instead of the app.
ALTER TABLE devices ADD COLUMN IF NOT EXISTS is_web BOOLEAN DEFAULT FALSE;

-- Short note shown to anyone who scans the sticker ("Back in 10 min").
ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS driver_note VARCHAR(80);

-- The web sender keeps this key to see the owner's reply; never shown to the owner.
ALTER TABLE alerts ADD COLUMN IF NOT EXISTS status_key VARCHAR(64);
CREATE UNIQUE INDEX IF NOT EXISTS idx_alerts_status_key ON alerts(status_key) WHERE status_key IS NOT NULL;
-- When the sender was last told about a status change (push to the app sender).
ALTER TABLE alerts ADD COLUMN IF NOT EXISTS sender_notified_status VARCHAR(20);

-- A sender may refuse to share their location; the alert still goes through.
ALTER TABLE alerts ALTER COLUMN latitude DROP NOT NULL;
ALTER TABLE alerts ALTER COLUMN longitude DROP NOT NULL;

-- Speeds up the per-sender limits checked on every new alert.
CREATE INDEX IF NOT EXISTS idx_alerts_sender_created ON alerts(sender_device_id, created_at DESC);
