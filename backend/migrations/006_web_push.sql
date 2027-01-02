-- Browser notifications: a subscription is an address (longer than an app token) and two keys.
ALTER TABLE push_tokens ALTER COLUMN token TYPE TEXT;
ALTER TABLE push_tokens ADD COLUMN IF NOT EXISTS p256dh VARCHAR(100);
ALTER TABLE push_tokens ADD COLUMN IF NOT EXISTS auth VARCHAR(40);
ALTER TABLE push_tokens DROP CONSTRAINT IF EXISTS push_tokens_platform_check;
ALTER TABLE push_tokens ADD CONSTRAINT push_tokens_platform_check CHECK (platform IN ('ios', 'android', 'web'));
