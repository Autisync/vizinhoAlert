-- Short code printed on stickers, optional plates, and cancelled stickers.

-- Typed when the QR can't be scanned. Cars registered before this get one the next
-- time their sticker is opened to print.
ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS short_code VARCHAR(6) UNIQUE;
ALTER TABLE stickers ADD COLUMN IF NOT EXISTS short_code VARCHAR(6) UNIQUE;
ALTER TABLE stickers ADD COLUMN IF NOT EXISTS cancelled_at TIMESTAMP WITH TIME ZONE;

-- Scrambled plate, only if the owner adds it. Not unique on purpose: nobody can lock
-- the real owner out by claiming their plate first.
ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS plate_hash VARCHAR(64);
CREATE INDEX IF NOT EXISTS idx_vehicles_plate ON vehicles(plate_hash) WHERE plate_hash IS NOT NULL;

-- The sender of a plate alert must not learn whether the plate is registered.
ALTER TABLE alerts ADD COLUMN IF NOT EXISTS via_plate BOOLEAN NOT NULL DEFAULT FALSE;
