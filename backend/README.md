# VizinhoAlert Backend

Privacy-first community car alert system API for European communities.

## Features

- **Device-based Authentication**: Anonymous JWT tokens, no personal data required
- **Vehicle Registration**: The plate is optional and only kept scrambled
- **Short Codes**: Printed on the sticker for people who can't scan it
- **Sticker Admin**: `/admin`, one shared password
- **Verified Stickers**: Pre-printed stickers claimed with a one-time activation code
- **Shared Vehicles**: Several phones can get one vehicle's alerts
- **QR Code Generation**: Unique QR codes for each registered vehicle
- **Alert System**: Predefined alert types only (no free text)
- **Push Notifications**: Expo push, with an optional email when no push can be sent
- **Rate Limiting**: Per-device rate limits to prevent abuse
- **Privacy**: Policy at `/privacy`, automatic deletion, erasure on request

## Tech Stack

- FastAPI (Python 3.11+)
- PostgreSQL 15+
- SQLAlchemy (async)
- JWT Authentication
- QR Code generation
- Expo Push Notifications

## Project Structure

```
backend/
├── app/
│   ├── api/
│   │   ├── deps.py            # Loads the calling device; refuses deleted or banned ones
│   │   └── routes/
│   │       ├── auth.py        # Device registration/login
│   │       ├── vehicles.py    # Vehicle CRUD + QR codes
│   │       ├── alerts.py      # Alert creation/listing
│   │       ├── push.py        # Push token management
│   │       └── health.py      # Health checks
│   ├── core/
│   │   ├── config.py          # Settings + production safety check
│   │   ├── clock.py           # Timezone-aware utcnow()
│   │   ├── database.py        # DB connection
│   │   ├── security.py        # JWT + hashing
│   │   └── rate_limiter.py    # Rate limiting, trusted-proxy client IP
│   ├── models/
│   │   ├── device.py
│   │   ├── vehicle.py
│   │   ├── vehicle_member.py  # Other drivers of a vehicle
│   │   ├── sticker.py         # Pre-printed stickers
│   │   ├── alert.py
│   │   └── push_token.py
│   ├── schemas/               # Pydantic models
│   ├── services/
│   │   ├── qr_service.py
│   │   ├── push_service.py    # Expo push + per-ticket error handling
│   │   ├── email_service.py   # Backup email over SMTP
│   │   └── cleanup_service.py # Retention job (runs inside the API)
│   ├── tools/make_stickers.py # Batch of pre-printed stickers (PDF)
│   ├── web/                   # Scan page, landing page, privacy policy
│   └── main.py
├── migrations/
│   └── NNN_*.sql              # Applied in order at start-up
├── tests/
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## Quick Start

### Using Docker

```bash
# Copy environment file
cp .env.example .env

# Edit .env with your values (especially JWT_SECRET_KEY)
nano .env

# Start services
docker-compose up -d

# API available at http://localhost:8000
```

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up PostgreSQL and run migrations
psql -U postgres -c "CREATE DATABASE vizinhoalert;"
psql -U postgres -d vizinhoalert -f migrations/001_initial_schema.sql

# Copy and configure environment
cp .env.example .env

# Run server
uvicorn app.main:app --reload
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register device (anonymous)
- `GET /api/v1/auth/me` - Get device info
- `PATCH /api/v1/auth/me` - Update language/radius
- `PUT /api/v1/auth/me/email` - `{"email": "..."}` sends a six-digit code (15 minutes; ten wrong tries block new codes for a day); `POST .../verify` `{"code": "123456"}` confirms it; `DELETE` removes the address
- `DELETE /api/v1/auth/me` - Delete device (GDPR erasure)

### Vehicles
- `POST /api/v1/vehicles` - Register vehicle
- `GET /api/v1/vehicles` - List the vehicles this phone owns or shares (`role`)
- `GET /api/v1/vehicles/{id}` - Get vehicle
- `GET /api/v1/vehicles/{id}/qr` - Generate QR code
- `DELETE /api/v1/vehicles/{id}` - Delete the vehicle; for a driver it was shared with, leave it
- `POST /api/v1/vehicles/{id}/recovery-code` - Make a recovery code (shown once, replaces the earlier one; only a hash is stored)
- `POST /api/v1/vehicles/{id}/share-code` - Make a code that lets one more phone in (once, within 24 hours)
- `DELETE /api/v1/vehicles/{id}/members` - Owner: stop sharing
- `POST /api/v1/vehicles/redeem` - `{"code": "XXXX-XXXX-XXXX"}` uses any code; `kind` says what it did: `activated` (pre-printed sticker), `recovered` (vehicle, sticker and alerts moved to this phone) or `joined` (shared vehicle)

### Alerts
- `POST /api/v1/alerts` - Create alert (scan QR). `delivery` is `sent` (the push service accepted it), `emailed` (no push could be sent, so the owner got an email), `failed` (neither worked) or `pending` (no answer within 4 s; `/alerts/sent` has the later result)
- `GET /api/v1/alerts` - List alerts for my vehicles
- `GET /api/v1/alerts/{id}` - Get alert details
- `POST /api/v1/alerts/{id}/acknowledge` - Owner: "On my way"
- `POST /api/v1/alerts/{id}/resolve` - Owner: "Sorted"
- `POST /api/v1/alerts/{id}/report` - Owner: report a false or abusive alert (`{"reason": "false_alert" | "harassment" | "spam"}`)

### Alerts sent by this phone
- `GET /api/v1/alerts/sent` - Alerts this phone sent, with the owner's answer (On my way / Sorted)

### Vehicles: note for people who scan
- `PATCH /api/v1/vehicles/{id}` - `{"nickname": "...", "driver_note": "Back in 10 min"}` (empty string clears)

### When the QR can't be scanned
- `POST /api/v1/alerts/find-code` - `{"code": "K7M4QX"}` returns the sticker's `qr_code_token`
- `POST /api/v1/alerts/by-plate` - `{"plate": "AA-00-AA", "alert_type": "lights_on"}` always answers 202, so nobody can test which plates are registered. No position, delivery or answer is shared
- `PUT` / `DELETE /api/v1/vehicles/{id}/plate` - Owner of a verified sticker: add or remove the plate
- `GET /vehicle/find`, `POST /vehicle/find/alert` - The same on the website

### Web scan page (no app needed)
- `GET /vehicle/{qr_token}` - The page a phone camera opens from the sticker, in Portuguese or English (`?lang=pt|en`, else the browser's language)
- `POST /vehicle/{qr_token}/alert` - `{"alert_type": "lights_on", "latitude"?: 38.7, "longitude"?: -9.1}`; the browser gets an anonymous cookie device, so cooldowns, hourly limits and bans apply; 6 per hour per IP
- `GET /vehicle/status/{status_key}` - Whether a push could be sent (`delivery`) and what the owner answered, for the sender's page only
- `GET /privacy` - Privacy policy
- `GET /` - Home page for browsers, `app/web/landing.py` (JSON for API clients)
- `GET /app/` - The owner app in the browser, from `webapp/` (built by `npm run build:web` in the repository root)

### Push Notifications
- `POST /api/v1/push/token` - Register push token
- `GET /api/v1/push/web-key`, `POST /api/v1/push/web` - Browser notifications. The signing key comes from `JWT_SECRET_KEY`, so there is nothing to set up; if that key changes, browsers link again on their next visit
- `DELETE /api/v1/push/token` - Remove push token (token in the JSON body)

### Health
- `GET /api/v1/health` - API health check
- `GET /api/v1/health/db` - Database health check

## Push Notifications Setup (Expo)

VizinhoAlert uses the **Expo Push API** for notifications. No Firebase configuration is required.

### Registering Push Tokens from the Expo App

1. **Get the Expo Push Token** in your app:

```typescript
import * as Notifications from 'expo-notifications';
import Constants from 'expo-constants';

async function registerForPushNotifications() {
  const { status } = await Notifications.requestPermissionsAsync();
  if (status !== 'granted') {
    return null;
  }
  
  const token = await Notifications.getExpoPushTokenAsync({
    projectId: Constants.expoConfig?.extra?.eas?.projectId,
  });
  
  return token.data; // e.g., "ExponentPushToken[xxxxxx]"
}
```

2. **Send the token to the backend** after device registration:

```typescript
const pushToken = await registerForPushNotifications();

if (pushToken) {
  await fetch('https://your-api.com/api/v1/push/token', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${jwtToken}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      token: pushToken,
      platform: Platform.OS, // 'ios' or 'android'
    }),
  });
}
```

3. **Request payload format**:

```json
{
  "token": "ExponentPushToken[xxxxxxxxxxxxxxxxxxxxxx]",
  "platform": "ios"
}
```

### How Notifications Work

1. User A scans the QR code on User B's vehicle
2. User A selects an alert type and submits
3. Backend creates alert and calls `send_push_notification()`
4. Backend sends notification via `https://exp.host/--/api/v2/push/send`
5. User B receives push notification on their device

## Pre-printed stickers

Set `ADMIN_PASSWORD` in `.env` (16+ characters, random: `openssl rand -base64 24`) and open `https://vizinhoalert.eu/admin`
to make batches, see which stickers are in use, replace a lost activation code or cancel a
sticker. Changing the password signs everyone out. The page never shows who owns a car.
Sign-ins, wrong passwords and every change are written to the API's log.
The overview refreshes itself every 30 seconds; its days follow Lisbon time.

Larger batches can be made on the server:

```bash
docker exec backend-api-1 python -m app.tools.make_stickers --count 40 --batch garage-1 --out /tmp/stickers.pdf
docker cp backend-api-1:/tmp/stickers.pdf .
docker exec backend-api-1 rm /tmp/stickers.pdf
```

The PDF has four stickers per A4 page, each above a slip with its activation code. Give
the slip to the owner; never stick it on the car. Activating proves someone holds the
slip, not that they legally own the car. The database only keeps hashes of the codes, so a
lost code can't be looked up, only replaced.

## Privacy

The data we keep makes this a service that processes personal data (random phone IDs count
as personal data under the GDPR). `/privacy` is the policy. Autisync's company details
are the defaults of `PRIVACY_CONTROLLER` and `PRIVACY_EMAIL`. Autisync is registered in Angola,
so it also needs a representative in the EU (GDPR article 27), named on that page.

1. **Not collected**: Names, phone numbers. A plate is optional
2. **Hashed**: Phone identifiers, plates and every code (peppered SHA-256)
3. **Auto-Deletion** (runs inside the API every `CLEANUP_INTERVAL_MINUTES`): alerts after 30 days; phones with no vehicles 90 days after they were last seen; phones that own a vehicle after 365 days without opening the app (the app checks in on every launch)
4. **Right to Erasure**: DELETE /auth/me removes all data
5. **Data Minimization**: Only essential data collected
6. **EU Hosting**: Designed for EU-hosted PostgreSQL

## Rate Limits and Anti-Abuse

| What | Limit |
|------|-------|
| POST /auth/register | 20/minute per IP |
| POST /vehicles | 10/minute per IP, 5 vehicles per phone (owned and shared) |
| POST /vehicles/redeem | 5/minute and 20/hour per IP |
| Looking up a short code | 10/minute and 60/hour per IP |
| Alerts by plate | 10/hour (app) or 5/hour (web) per IP |
| /admin sign-in | 5/minute and 20/hour per IP |
| Phones sharing one vehicle | 5, plus the owner |
| POST /alerts | 30/minute per IP |
| Alerts from one phone | `RATE_LIMIT_ALERTS_PER_HOUR` (10) per hour |
| Same phone, same vehicle | one alert per `ALERT_COOLDOWN_MINUTES` (15) |
| Reported alerts | each report costs the sender 25 trust points; at 25 or below the phone is blocked from sending for 7 days |

Limits return HTTP 429 with a `detail` message. The client IP comes from
`CF-Connecting-IP` / `X-Forwarded-For` only when the request arrives from
`TRUSTED_PROXIES` (the local tunnel or reverse proxy), so a direct caller can't fake it.

## Environment Variables

See `.env.example` for the full list. The important ones:

| Variable | Description | Default |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL connection string | - |
| JWT_SECRET_KEY | Secret for JWT signing. **Required in production** (32+ chars); the API refuses to start without it | - |
| DEVICE_HASH_PEPPER / VEHICLE_HASH_PEPPER | Hash peppers. Set once, never change: changing them orphans every phone and vehicle | example values |
| APP_ENV | `production` turns on the startup safety check | development |
| DEBUG | Shows /docs and error details. Keep `false` in production | false |
| RATE_LIMIT_ALERTS_PER_HOUR | Alerts one phone may send per hour | 10 |
| ALERT_COOLDOWN_MINUTES | Gap between alerts from one phone to one vehicle | 15 |
| TRUSTED_PROXIES | Networks whose proxy headers are believed | loopback + private ranges |
| EXPO_ACCESS_TOKEN | Only with Expo "enhanced push security" | empty |
| CLEANUP_INTERVAL_MINUTES | Retention job interval, 0 = off | 60 |
| PRIVACY_CONTROLLER / PRIVACY_EMAIL | Who is legally responsible and where to write; shown on /privacy | Autisync |
| ADMIN_PASSWORD | Turns on /admin; 16+ characters | empty (off) |
| SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM | Backup email; off while host or sender is empty | empty, 587 |
| QR_CODE_BASE_URL | Base URL printed in the QR stickers | https://vizinhoalert.eu/vehicle |

## Database migrations

`init_db()` runs at start-up: an empty database gets `migrations/001_initial_schema.sql`,
then every later `NNN_*.sql` file is applied once, in order, and recorded in
`schema_migrations`. Add a new numbered file for each schema change; never edit an applied one.

## Deploying

Production runs as a Portainer stack built straight from GitHub: `portainer-stack.yml`
at the repository root (Stacks > Add stack > Repository, compose path
`portainer-stack.yml`, GitOps polling on). Every push to `main` is rebuilt and
redeployed automatically. Set `ENV_FILE` (path of the server's API `.env`) in the
stack's environment variables. The database is the external volume
`backend_postgres_data`; never remove it.

Running it by hand instead:

```bash
cd backend
cp .env.example .env      # first time only; fill in JWT_SECRET_KEY (and the peppers on a NEW install)
docker compose up -d --build
curl -s http://127.0.0.1:8000/api/v1/health
```

The schema is created automatically on an empty database (from `migrations/001_initial_schema.sql`).

## Tests

```bash
pip install -r requirements-dev.txt
pytest                                         # unit tests
TEST_DATABASE_URL=postgresql+asyncpg://postgres@localhost:5432/vizinhoalert_test pytest   # + API tests on a throwaway database
```

## Developer Testing

### Quick Test with curl

**1. Register a device:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"device_id": "test-device-abc123def456"}'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "device_uuid": "550e8400-e29b-41d4-a716-446655440000"
}
```

**2. Register a vehicle (requires JWT):**
```bash
export TOKEN="eyJhbGciOiJIUzI1NiIs..."  # from step 1

curl -X POST http://localhost:8000/api/v1/vehicles \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"nickname": "My Car"}'
```

Response:
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "qr_code_token": "abc123...",
  "nickname": "My Car",
  "is_active": true,
  "created_at": "2024-01-15T10:30:00Z",
  "is_verified": false,
  "role": "owner"
}
```

**3. List vehicles:**
```bash
curl http://localhost:8000/api/v1/vehicles \
  -H "Authorization: Bearer $TOKEN"
```

**4. Health check:**
```bash
curl http://localhost:8000/api/v1/health
```

**5. Create alert (test uppercase alert_type normalization):**
```bash
# Get QR token from a vehicle first
QR_TOKEN=$(curl -s http://localhost:8000/api/v1/vehicles \
  -H "Authorization: Bearer $TOKEN" | jq -r '.[0].qr_code_token')

# Create alert with UPPERCASE alert_type (should be normalized to lowercase)
curl -X POST http://localhost:8000/api/v1/alerts \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "vehicle_qr_token": "'$QR_TOKEN'",
    "alert_type": "LIGHTS_ON",
    "latitude": 51.5074,
    "longitude": -0.1278
  }'
```

Response (note: alert_type normalized to lowercase):
```json
{
  "id": "...",
  "alert_type": "lights_on",
  "latitude": 51.507,
  "longitude": -0.128,
  "created_at": "...",
  "expires_at": "..."
}
```

**6. Test rate limiting (should return 429 after limit):**
```bash
# Hit the endpoint repeatedly to trigger rate limit
for i in {1..25}; do
  curl -s -o /dev/null -w "%{http_code}\n" \
    -X POST http://localhost:8000/api/v1/auth/register \
    -H "Content-Type: application/json" \
    -d '{"device_id": "test-device-'$i'"}'
done
```

Last requests should return `429` with:
```json
{
  "detail": "Rate limit exceeded. Try again in X seconds.",
  "retry_after": X
}
```

## How to Verify Changes

### 1. Alert Type Normalization
```bash
# Backend accepts both uppercase and lowercase
curl -X POST https://api.vizinhoalert.eu/api/v1/alerts \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"vehicle_qr_token": "...", "alert_type": "LIGHTS_ON", "latitude": 51.5, "longitude": -0.1}'

# Should work and return alert_type: "lights_on"
```

### 2. Web HTTPS Enforcement
Open browser console on web and check:
- No "Mixed content" warnings
- API_BASE_URL uses `https://`

### 3. Rate Limiting
```bash
# Rapidly call endpoint to trigger limit
for i in {1..30}; do
  curl -s -o /dev/null -w "%{http_code} " \
    -X POST https://api.vizinhoalert.eu/api/v1/auth/register \
    -H "Content-Type: application/json" \
    -d '{"device_id": "rate-test-'$RANDOM'"}'
done
# Should see 429 responses after ~20 requests
```

### 4. Run Backend Tests
```bash
cd backend
pip install -r requirements-dev.txt
pytest -v
```

## License

MIT
