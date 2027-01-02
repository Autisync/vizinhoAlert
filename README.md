# VizinhoAlert — Privacy-First Neighborhood Alert System 🚨

VizinhoAlert lets neighbours warn a car owner about their vehicle (lights left on, window open, alarm going off, towing risk...) by scanning the QR sticker on the car. The owner gets a push notification; nobody shares a name or phone number, and the plate is optional.

How it works:

1. The owner adds the car in the app and prints the QR sticker from **My Vehicles → QR → Share or print sticker**, or activates a pre-printed sticker with the code that came with it (**Have a code?**). The same box takes a recovery code (new phone) or a code from another driver who shares the car.
2. A neighbour scans the sticker with **Scan QR** and picks one of the predefined alerts (no free text, so it can't be used to harass).
3. The owner is notified, and can mark the alert **On my way**, **Sorted**, or **Report** it if it was false or abusive. Senders who keep getting reported are blocked for a week.
4. The sender sees the answer: in the app's **Sent** tab (plus a notification), or live on the web page.

Can't scan it? Type the six-character code printed on the sticker, in the app or at vizinhoalert.eu. Owners with a verified sticker can also add their plate, so people who only see the plate can report the car; the sender is never told whether a plate is registered.

Anyone can scan the sticker with the normal phone camera: it opens a web page (`/vehicle/<token>`) that sends the same alert, no app needed. The app and the web page speak Portuguese (Portugal) and English, following the phone's language (Settings can override it), and push messages go out in the owner's language. Owners can add a short note shown to people who scan ("Back in 10 min").

Built with **Expo (SDK 54)**, **React Native**, and **FastAPI**.

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
npm install
```

### 2. Configure environment variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Edit `.env` and set the API base URL (default is production):

```bash
EXPO_PUBLIC_API_BASE_URL=https://api.vizinhoalert.eu/api/v1
```

### 3. Start the development server

```bash
npx expo start
```

---

## 📱 Platform Support

### Web app
Owners use the whole app in the browser at [vizinhoalert.eu/app](https://vizinhoalert.eu/app), with browser notifications. On iPhone and iPad it must be added to the home screen first (iOS 16.4 or later).

The API serves it from `backend/webapp`, which is committed because the server doesn't build it. After changing the app, run:

```bash
npm run build:web
```

and commit `backend/webapp`. A backend test fails if you forget. Files ending in `.web.ts(x)` are the browser versions of the phone code.

### Expo Go (Limited)
- ✅ Works for basic UI testing
- ❌ Push notifications disabled (Expo Go limitation in SDK 53+)
- ❌ Some native features may be restricted

### Development Build (Recommended)
For full functionality including push notifications, create a development build:

```bash
# iOS
npx eas build --profile development --platform ios

# Android
npx eas build --profile development --platform android
```

Then install the built app on your device and run:

```bash
npx expo start --dev-client
```

[Learn more about development builds](https://docs.expo.dev/develop/development-builds/introduction/)

---

## 🔐 Privacy & Security

- **Little personal data**: no name or phone number. A plate is optional and only kept scrambled. Phones get a random ID, generated with `expo-crypto`. An email is optional and only used when a notification can't be sent
- **Privacy policy**: [vizinhoalert.eu/privacy](https://vizinhoalert.eu/privacy), kept in `backend/app/web/privacy.py`. Update it whenever the data we keep changes
- **Location used only for alerts**: the sender's position, rounded to about 100 m, is kept with the alert and deleted with it after 30 days
- **Delete my data**: Settings → Delete all my data removes the phone's ID, vehicles and alerts from the server
- **HTTPS required**: All API calls use secure connections

---

## 🛠️ Key Technologies

- **Expo SDK 54** — React Native framework
- **TypeScript** — Type-safe development
- **NativeWind** — Tailwind CSS for React Native
- **expo-camera** — QR code scanning
- **expo-location** — Geolocation with permission handling
- **expo-crypto** — Secure random ID generation
- **expo-notifications** — Push notifications (dev builds only)

---

## 📂 Project Structure

```
app/              # File-based routing (Expo Router)
  index.tsx       # Home screen (Alert Feed)
  scan.tsx        # QR Scanner
  vehicles.tsx    # My Vehicles
  settings.tsx    # Settings
components/       # Reusable UI components
lib/              # API client & utilities
types/            # TypeScript type definitions
backend/          # FastAPI backend (separate service)
```

---

## 🔧 Runtime Issue Fixes

### ✅ UUID Generation
- **Fixed**: Replaced `uuid` package with `expo-crypto` (works in RN runtime)
- Device IDs are 64-char alphanumeric strings stored in AsyncStorage

### ✅ Location Permissions
- **Fixed**: Added permission request before `getCurrentPositionAsync`
- User-friendly error if location denied
- iOS/Android permissions configured in `app.json`

### ✅ Camera Overlay
- **Fixed**: Removed children from `<CameraView>` (not supported)
- Overlay now uses absolute positioning outside CameraView

### ✅ Push Notifications
- **Fixed**: Detects Expo Go and skips remote push registration
- Works in development builds and production

### ✅ Web Mixed Content
- **Fixed**: the phone app's API address defaults to HTTPS; the web app calls the site it is served from

---

## 🎨 Design System

**Swiss International + HUD Overlay**

- **Colors**: Deep charcoal (#1a1d23), warm off-white (#f4f1ea)
- **Typography**: Space Grotesk (bold), IBM Plex Mono (data)
- **Layout**: Strict 8px grid, generous spacing
- **Motion**: Functional animations only (no decorative effects)

---

## 📦 Backend Setup

The FastAPI backend is in the `backend/` directory. See `backend/README.md` for setup instructions.

API documentation: [https://api.vizinhoalert.eu/docs](https://api.vizinhoalert.eu/docs)

---

## 📄 License

This project is private and proprietary.

---

## 🆘 Troubleshooting

### "Failed to fetch" error on web
- **Solution**: Ensure `EXPO_PUBLIC_API_BASE_URL` uses HTTPS

### Push notifications not working
- **Solution**: Create a development build (push disabled in Expo Go)

### Location permission denied
- **Solution**: Check device settings and grant location access

### Camera not working
- **Solution**: Check app.json permissions and rebuild app

---

## 📚 Learn More

- [Expo Documentation](https://docs.expo.dev/)
- [React Native](https://reactnative.dev/)
- [FastAPI](https://fastapi.tiangolo.com/)

---

**Built with ❤️ for privacy-conscious communities**
