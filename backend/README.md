# VizinhoAlert Backend

Privacy-first community car alert system API for European communities.

## Features

- **Device-based Authentication**: Anonymous JWT tokens, no personal data required
- **Vehicle Registration**: Hashed vehicle identifiers (license plates never stored)
- **QR Code Generation**: Unique QR codes for each registered vehicle
- **Alert System**: Predefined alert types only (no free text)
- **Push Notifications**: Expo/Firebase push notification support
- **Rate Limiting**: Per-device rate limits to prevent abuse
- **GDPR Compliant**: Auto-deletion, data minimization, right to erasure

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
│   │   ├── plate_validation.py # Plate rules (GB, IE, EU)
│   │   └── rate_limiter.py    # Rate limiting, trusted-proxy client IP
│   ├── models/
│   │   ├── device.py
│   │   ├── vehicle.py
│   │   ├── alert.py
│   │   └── push_token.py
│   ├── schemas/               # Pydantic models
│   ├── services/
│   │   ├── qr_service.py
│   │   ├── push_service.py    # Expo push + per-ticket error handling
│   │   └── cleanup_service.py # Retention job (runs inside the API)
│   └── main.py
├── migrations/
│   └── 001_initial_schema.sql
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
- `PATCH /api/v1/auth/me` - Update location/radius
- `DELETE /api/v1/auth/me` - Delete device (GDPR erasure)

### Vehicles
- `POST /api/v1/vehicles` - Register vehicle
- `GET /api/v1/vehicles` - List my vehicles
- `GET /api/v1/vehicles/{id}` - Get vehicle
- `GET /api/v1/vehicles/{id}/qr` - Generate QR code
- `DELETE /api/v1/vehicles/{id}` - Delete vehicle

- `POST /api/v1/vehicles/{id}/recovery-code` - Make a recovery code (shown once, replaces the earlier one; only a hash is stored)
- `POST /api/v1/vehicles/recover` - `{"vehicle_id": "<plate>", "recovery_code": "XXXX-XXXX-XXXX"}` moves the vehicle, its sticker and its alerts to the calling phone

### Alerts
- `POST /api/v1/alerts` - Create alert (scan QR). `delivery` is `sent` (the push service accepted it), `failed` (no push could be sent) or `pending` (no answer within 4 s; `/alerts/sent` has the later result)
- `GET /api/v1/alerts` - List alerts for my vehicles
- `GET /api/v1/alerts/{id}` - Get alert details
- `POST /api/v1/alerts/{id}/acknowledge` - Owner: "On my way"
- `POST /api/v1/alerts/{id}/resolve` - Owner: "Sorted"
- `POST /api/v1/alerts/{id}/report` - Owner: report a false or abusive alert (`{"reason": "false_alert" | "harassment" | "spam"}`)

### Alerts sent by this phone
- `GET /api/v1/alerts/sent` - Alerts this phone sent, with the owner's answer (On my way / Sorted)

### Vehicles: note for people who scan
- `PATCH /api/v1/vehicles/{id}` - `{"nickname": "...", "driver_note": "Back in 10 min"}` (empty string clears)

### Web scan page (no app needed)
- `GET /vehicle/{qr_token}` - The page a phone camera opens from the sticker, in Portuguese or English (`?lang=pt|en`, else the browser's language)
- `POST /vehicle/{qr_token}/alert` - `{"alert_type": "lights_on", "latitude"?: 38.7, "longitude"?: -9.1}`; the browser gets an anonymous cookie device, so cooldowns, hourly limits and bans apply; 6 per hour per IP
- `GET /vehicle/status/{status_key}` - Whether a push could be sent (`delivery`) and what the owner answered, for the sender's page only
- `GET /` - Landing page for browsers (JSON for API clients)

### Push Notifications
- `POST /api/v1/push/token` - Register push token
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

## Privacy & GDPR Compliance

1. **No Personal Data**: Only device UUIDs and hashed vehicle IDs stored
2. **One-Way Hashing**: Vehicle identifiers cannot be reversed
3. **Auto-Deletion** (runs inside the API every `CLEANUP_INTERVAL_MINUTES`): alerts after 30 days; phones with no vehicles 90 days after they were last seen; phones that own a vehicle after 365 days without opening the app (the app checks in on every launch)
4. **Right to Erasure**: DELETE /auth/me removes all data
5. **Data Minimization**: Only essential data collected
6. **EU Hosting**: Designed for EU-hosted PostgreSQL

## Rate Limits and Anti-Abuse

| What | Limit |
|------|-------|
| POST /auth/register | 20/minute per IP |
| POST /vehicles | 10/minute per IP, 5 vehicles per phone |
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

## License Plate Validation

VizinhoAlert validates license plates for GB, Ireland, and major EU countries before registration.

### Supported Formats

| Country | Code | Format | Example | Input with separators |
|---------|------|--------|---------|----------------------|
| 🇬🇧 Great Britain | GB | AA12AAA | AB12CDE | `AB 12 CDE` or `AB-12-CDE` |
| 🇮🇪 Ireland | IE | 12D12345 | 12D12345 | `12-D-12345` |
| 🇵🇹 Portugal | PT | 12AA34 | 12AA34 | `12-AA-34` |
| 🇪🇸 Spain | ES | 1234ABC | 1234ABC | `1234 ABC` |
| 🇫🇷 France | FR | AA123AA | AA123AA | `AA-123-AA` |
| 🇩🇪 Germany | DE | BAB1234 | BAB1234 | `B-AB 1234` |
| 🇮🇹 Italy | IT | AB123CD | AB123CD | `AB 123 CD` |
| 🇳🇱 Netherlands | NL | AB12CD | AB12CD | `AB-12-CD` |
| 🇧🇪 Belgium | BE | 1ABC123 | 1ABC123 | `1-ABC-123` |
| 🇨🇭 Switzerland | CH | ZH123456 | ZH123456 | `ZH 123456` |
| 🇦🇹 Austria | AT | W12345A | W12345A | `W 12345 A` |
| 🇸🇪 Sweden | SE | ABC12D | ABC12D | `ABC 12D` |
| 🇳🇴 Norway | NO | AB12345 | AB12345 | `AB 12345` |
| 🇩🇰 Denmark | DK | AB12345 | AB12345 | `AB 12345` |
| 🇵🇱 Poland | PL | WA12345 | WA12345 | `WA 12345` |

### Normalization

All plates are automatically normalized before validation:
- Converted to **UPPERCASE**
- Whitespace **trimmed**
- Spaces, dashes, dots, underscores **removed**

Example: `"ab-12 cde"` → `"AB12CDE"`

### Privacy

**Raw license plates are NEVER stored.** Only a SHA-256 hash is saved:
- Consistent hashing regardless of input format
- One-way hash (cannot be reversed)
- Privacy-first design

## Developer Testing

### Quick Test with curl

**1. Register a device:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"device_id": "test-device-abc123def456", "latitude": null, "longitude": null}'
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
  -d '{"vehicle_id": "AB 12-CDE", "nickname": "My Car"}'
```

Response (note: plate normalized, country auto-detected):
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "qr_code_token": "abc123...",
  "nickname": "My Car",
  "is_active": true,
  "created_at": "2024-01-15T10:30:00Z",
  "country_code": "GB",
  "country_name": "Great Britain (DVLA)"
}
```

**3. Test invalid plate (should return 422):**
```bash
curl -X POST http://localhost:8000/api/v1/vehicles \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"vehicle_id": "INVALID123456", "nickname": "Test"}'
```

Response:
```json
{
  "detail": [{"msg": "Value error, Invalid license plate format: too long", ...}]
}
```

**4. List vehicles:**
```bash
curl http://localhost:8000/api/v1/vehicles \
  -H "Authorization: Bearer $TOKEN"
```

**5. Health check:**
```bash
curl http://localhost:8000/api/v1/health
```

**6. Create alert (test uppercase alert_type normalization):**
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
  "latitude": 51.5074,
  "longitude": -0.1278,
  "created_at": "...",
  "expires_at": "..."
}
```

**7. Test rate limiting (should return 429 after limit):**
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

### 2. License Plate Validation
```bash
# Valid GB plate (with separators)
curl -X POST https://api.vizinhoalert.eu/api/v1/vehicles \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"vehicle_id": "AB 12 CDE"}'
# Response: country_code: "GB"

# Valid Portugal plate
curl -X POST https://api.vizinhoalert.eu/api/v1/vehicles \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"vehicle_id": "12-AA-34"}'
# Response: country_code: "PT"

# Invalid plate (should return 422)
curl -X POST https://api.vizinhoalert.eu/api/v1/vehicles \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"vehicle_id": "INVALID"}'
# Response: 422 with validation error
```

### 3. Web HTTPS Enforcement
Open browser console on web and check:
- No "Mixed content" warnings
- API_BASE_URL uses `https://`

### 4. Rate Limiting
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

### 5. Run Backend Tests
```bash
cd backend
pip install -r requirements-dev.txt
pytest -v
```

## License

MIT
