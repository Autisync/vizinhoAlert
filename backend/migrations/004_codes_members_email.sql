-- Verified stickers, shared vehicles, email backup, and less personal data.

-- Plates are no longer collected. This erases the plate hashes stored so far; they
-- can't be restored. The empty column stays so the previous API version still runs.
ALTER TABLE vehicles ALTER COLUMN vehicle_id_hash DROP NOT NULL;
UPDATE vehicles SET vehicle_id_hash = NULL;

-- Positions: alerts keep about 100 m of precision, phones keep none.
UPDATE alerts SET latitude = ROUND(latitude::numeric, 3), longitude = ROUND(longitude::numeric, 3)
    WHERE latitude IS NOT NULL OR longitude IS NOT NULL;
UPDATE devices SET last_latitude = NULL, last_longitude = NULL
    WHERE last_latitude IS NOT NULL OR last_longitude IS NOT NULL;

-- Pre-printed stickers. The QR is public; the activation code comes on a separate slip.
CREATE TABLE IF NOT EXISTS stickers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    qr_code_token VARCHAR(64) UNIQUE NOT NULL,
    activation_code_hash VARCHAR(64) UNIQUE NOT NULL,
    batch VARCHAR(50) NOT NULL,
    vehicle_id UUID REFERENCES vehicles(id) ON DELETE SET NULL,
    activated_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_stickers_vehicle ON stickers(vehicle_id);
ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS is_verified BOOLEAN NOT NULL DEFAULT FALSE;

-- Codes are looked up on their own now.
CREATE UNIQUE INDEX IF NOT EXISTS idx_vehicles_recovery_code ON vehicles(recovery_code_hash)
    WHERE recovery_code_hash IS NOT NULL;

-- Other drivers of a vehicle, and the one-time code that lets one in.
CREATE TABLE IF NOT EXISTS vehicle_members (
    vehicle_id UUID NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    device_id UUID NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (vehicle_id, device_id)
);
CREATE INDEX IF NOT EXISTS idx_vehicle_members_device ON vehicle_members(device_id);
ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS share_code_hash VARCHAR(64);
ALTER TABLE vehicles ADD COLUMN IF NOT EXISTS share_code_expires_at TIMESTAMP WITH TIME ZONE;
CREATE UNIQUE INDEX IF NOT EXISTS idx_vehicles_share_code ON vehicles(share_code_hash)
    WHERE share_code_hash IS NOT NULL;

-- Optional email, used only when no push can be sent.
ALTER TABLE devices ADD COLUMN IF NOT EXISTS email VARCHAR(254);
ALTER TABLE devices ADD COLUMN IF NOT EXISTS email_pending VARCHAR(254);
ALTER TABLE devices ADD COLUMN IF NOT EXISTS email_code_hash VARCHAR(64);
ALTER TABLE devices ADD COLUMN IF NOT EXISTS email_code_sent_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE devices ADD COLUMN IF NOT EXISTS email_code_attempts INTEGER NOT NULL DEFAULT 0;
-- 'push' or 'email': how the owner was reached.
ALTER TABLE alerts ADD COLUMN IF NOT EXISTS notification_channel VARCHAR(10);
