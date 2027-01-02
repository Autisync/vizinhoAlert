-- Move a vehicle to a new phone, and tell senders whether the owner was reached.
-- Safe to run on a live database: only adds nullable columns.

-- Peppered SHA-256 of the owner's recovery code; NULL until the owner asks for one.
ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS recovery_code_hash VARCHAR(64);

-- Set when no push could be sent to the owner (notification_sent_at is the success case).
ALTER TABLE alerts ADD COLUMN IF NOT EXISTS notification_failed_at TIMESTAMP WITH TIME ZONE;
