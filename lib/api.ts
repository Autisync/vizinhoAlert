import AsyncStorage from "@react-native-async-storage/async-storage";
import { Platform } from "react-native";
import * as Crypto from "expo-crypto";
import { Alert, AlertReportReason, BackupEmail, RedeemResult, SentAlert, Vehicle, VehicleQR } from "@/types/alerts";
import { getLocale } from "@/lib/i18n";
import { AlertType, normalizeAlertType } from "@/lib/constants/alertTypes";

// Centralized API base URL configuration
// IMPORTANT: Always use HTTPS in production via https://api.vizinhoalert.eu
const DEFAULT_API_URL = "https://api.vizinhoalert.eu/api/v1";

// Get API base URL with HTTPS enforcement for web
function getApiBaseUrl(): string {
  let url = process.env.EXPO_PUBLIC_API_BASE_URL ?? DEFAULT_API_URL;
  
  // Enforce HTTPS on web to prevent mixed content errors
  if (Platform.OS === "web" && url.startsWith("http://")) {
    console.warn(
      "[VizinhoAlert] Mixed content warning: API URL uses HTTP but web requires HTTPS. " +
      "Forcing HTTPS. Set EXPO_PUBLIC_API_BASE_URL to use https://api.vizinhoalert.eu/api/v1"
    );
    url = url.replace("http://", "https://");
  }
  
  return url;
}

export const API_BASE_URL = getApiBaseUrl();

// Development mode check
const IS_DEV = __DEV__ ?? process.env.NODE_ENV === "development";

const DEVICE_ID_KEY = "vizinhoalert_device_id";
const JWT_TOKEN_KEY = "@vizinhoalert:jwt_token";
const DEVICE_UUID_KEY = "@vizinhoalert:device_uuid";
const PUSH_TOKEN_REGISTERED_KEY = "@vizinhoalert:push_token_registered";

const REQUEST_TIMEOUT_MS = 15000;

/** fetch that gives up after 15 s instead of hanging on a bad connection. */
async function fetchWithTimeout(url: string, options: RequestInit = {}): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

/** Pull FastAPI's {"detail": ...} out of an error response. */
async function readError(response: Response, fallback: string): Promise<string> {
  const body = await response.json().catch(() => ({} as any));
  const detail = body?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) {
    // Pydantic validation error: "Value error, ..."
    return String(detail[0].msg).replace(/^Value error, /, "");
  }
  if (response.status === 429) return "Too many requests. Please wait a moment and try again.";
  return `${fallback} (${response.status})`;
}

// Check if we're in a mixed-content situation
function checkMixedContent(): void {
  if (Platform.OS === "web" && API_BASE_URL.startsWith("http://")) {
    console.warn(
      "[VizinhoAlert] API request may fail due to mixed content (HTTPS page calling HTTP API)"
    );
  }
}

// Device ID management - uses expo-crypto for RN compatibility
export async function getOrCreateDeviceId(): Promise<string> {
  let deviceId = await AsyncStorage.getItem(DEVICE_ID_KEY);
  if (!deviceId) {
    // Generate device ID using expo-crypto (works in RN runtime)
    const randomBytes = await Crypto.getRandomBytesAsync(16);
    // Convert to hex string and make alphanumeric (remove dashes, slice to <= 64 chars)
    deviceId = Array.from(randomBytes)
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("")
      .slice(0, 64);
    await AsyncStorage.setItem(DEVICE_ID_KEY, deviceId);
  }
  return deviceId;
}

export async function getJwtToken(): Promise<string | null> {
  return AsyncStorage.getItem(JWT_TOKEN_KEY);
}

export async function getDeviceUuid(): Promise<string | null> {
  return AsyncStorage.getItem(DEVICE_UUID_KEY);
}

// Auth: Register device and get JWT
export async function registerDevice(deviceId: string): Promise<{ access_token: string; device_uuid: string }> {
  checkMixedContent();
  
  try {
    const response = await fetchWithTimeout(`${API_BASE_URL}/auth/register`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        device_id: deviceId,
        locale: getLocale(),
      }),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || `Registration failed: ${response.status}`);
    }

    const data = await response.json();

    // Store JWT and device UUID
    await AsyncStorage.setItem(JWT_TOKEN_KEY, data.access_token);
    await AsyncStorage.setItem(DEVICE_UUID_KEY, data.device_uuid);

    return data;
  } catch (error) {
    // Provide helpful error message for network errors (common with mixed-content)
    if (Platform.OS === "web" && error instanceof TypeError && error.message.includes("Failed to fetch")) {
      throw new Error(
        "Device registration failed. This may be due to mixed content (HTTPS page calling HTTP API). " +
        "The API works on mobile devices. For web, the API needs to use HTTPS."
      );
    }
    throw error;
  }
}

// Signs in once per app launch: refreshes the token before it can expire and tells
// the server this phone is still in use (data retention counts from the last check-in).
let sessionRefreshed = false;
let inFlightRegistration: Promise<string> | null = null;

export async function ensureAuthenticated(): Promise<string> {
  const token = await getJwtToken();
  if (token && sessionRefreshed) return token;

  if (!inFlightRegistration) {
    inFlightRegistration = (async () => {
      try {
        const deviceId = await getOrCreateDeviceId();
        const result = await registerDevice(deviceId);
        sessionRefreshed = true;
        return result.access_token;
      } catch (error) {
        // Offline at launch: keep using the token we have, try again next time.
        if (token) return token;
        throw error;
      } finally {
        inFlightRegistration = null;
      }
    })();
  }
  return inFlightRegistration;
}

// Helper to make authenticated requests
async function authFetch(
  endpoint: string,
  options: RequestInit = {}
): Promise<Response> {
  checkMixedContent();
  
  const token = await ensureAuthenticated();

  try {
    const response = await fetchWithTimeout(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers: {
        ...options.headers,
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
    });

    // Token expired or the device record is gone: sign in again and retry once.
    if (response.status === 401) {
      await AsyncStorage.removeItem(JWT_TOKEN_KEY);
      sessionRefreshed = false;
      const newToken = await ensureAuthenticated();

      return fetchWithTimeout(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers: {
          ...options.headers,
          Authorization: `Bearer ${newToken}`,
          "Content-Type": "application/json",
        },
      });
    }

    return response;
  } catch (error) {
    // Provide helpful error message for network errors (common with mixed-content)
    if (Platform.OS === "web" && error instanceof TypeError && error.message.includes("Failed to fetch")) {
      throw new Error(
        "Network request failed. This may be due to mixed content (HTTPS page calling HTTP API). " +
        "The API works on mobile devices. For web, the API needs to use HTTPS."
      );
    }
    throw error;
  }
}

// Alerts API
export async function fetchMyAlerts(): Promise<Alert[]> {
  const response = await authFetch("/alerts");

  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't load alerts"));
  }

  const data = await response.json();
  return data.alerts || [];
}

export async function fetchSentAlerts(): Promise<SentAlert[]> {
  const response = await authFetch("/alerts/sent");
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't load sent alerts"));
  }
  const data = await response.json();
  return data.alerts || [];
}

/** About 100 m, so the exact spot never leaves the phone. */
function roundPosition(value?: number | null): number | null {
  return value == null ? null : Math.round(value * 1000) / 1000;
}

export async function createAlert(
  vehicleQrToken: string,
  alertType: AlertType | string,
  latitude?: number | null,
  longitude?: number | null
): Promise<Alert> {
  // CRITICAL: Normalize alert type to lowercase to match Postgres enum
  // This handles uppercase values like "LIGHTS_ON" -> "lights_on"
  const normalizedAlertType = normalizeAlertType(alertType);
  
  const payload = {
    vehicle_qr_token: vehicleQrToken,
    alert_type: normalizedAlertType,
    latitude: roundPosition(latitude),
    longitude: roundPosition(longitude),
  };
  
  // Log payload in dev mode (without sensitive data)
  if (IS_DEV) {
    console.log("[VizinhoAlert] Creating alert:", {
      ...payload,
      vehicle_qr_token: `${vehicleQrToken.slice(0, 8)}...`,
    });
  }

  const response = await authFetch("/alerts", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const detail = await readError(response, "Couldn't send the alert");
    if (IS_DEV) {
      console.error("[VizinhoAlert] Alert creation failed:", { status: response.status, detail });
    }
    throw new Error(detail);
  }

  return response.json();
}

/** The sticker behind the short code printed on it. Null: no car has that code. */
export async function findByCode(code: string): Promise<string | null> {
  const response = await authFetch("/alerts/find-code", { method: "POST", body: JSON.stringify({ code }) });
  if (response.status === 404) return null;
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't check the code"));
  }
  return (await response.json()).qr_code_token;
}

/** The API never says whether the plate is registered. */
export async function alertByPlate(plate: string, alertType: AlertType): Promise<void> {
  const response = await authFetch("/alerts/by-plate", {
    method: "POST",
    body: JSON.stringify({ plate, alert_type: alertType }),
  });
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't send the alert"));
  }
}

// Vehicles API
export async function fetchMyVehicles(): Promise<Vehicle[]> {
  const response = await authFetch("/vehicles");

  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't load your vehicles"));
  }

  return response.json();
}

export async function registerVehicle(nickname?: string, driverNote?: string): Promise<Vehicle> {
  const response = await authFetch("/vehicles", {
    method: "POST",
    body: JSON.stringify({ nickname, driver_note: driverNote }),
  });

  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't register the vehicle"));
  }

  return response.json();
}

/**
 * Make a new code for a vehicle (replaces any earlier one). The API only returns it here.
 * "recovery" moves the vehicle to another phone; "share" lets one more phone in, once, within 24 h.
 */
export async function createVehicleCode(vehicleId: string, kind: "recovery" | "share"): Promise<string> {
  const response = await authFetch(`/vehicles/${vehicleId}/${kind}-code`, { method: "POST" });
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't create a code"));
  }
  return (await response.json()).code;
}

/** Use an activation, recovery or share code. Null: no such code. */
export async function redeemCode(code: string): Promise<RedeemResult | null> {
  const response = await authFetch("/vehicles/redeem", { method: "POST", body: JSON.stringify({ code }) });
  if (response.status === 404) return null;
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't use the code"));
  }
  return response.json();
}

/** Owner of a verified sticker: let people report the car by plate. Null removes it. */
export async function setPlate(vehicleId: string, plate: string | null): Promise<Vehicle> {
  const response = await authFetch(`/vehicles/${vehicleId}/plate`, {
    method: plate ? "PUT" : "DELETE",
    body: plate ? JSON.stringify({ plate }) : undefined,
  });
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't save the plate"));
  }
  return response.json();
}

/** Owner: every other phone stops getting this vehicle's alerts. */
export async function stopSharing(vehicleId: string): Promise<void> {
  const response = await authFetch(`/vehicles/${vehicleId}/members`, { method: "DELETE" });
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't stop sharing"));
  }
}

// Backup email, used when no push can be sent
async function emailRequest(path: string, method: string, body?: object): Promise<BackupEmail> {
  const response = await authFetch(path, { method, body: body ? JSON.stringify(body) : undefined });
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't update the email"));
  }
  return response.json();
}

export const fetchBackupEmail = () => emailRequest("/auth/me", "GET");
/** Sends a six-digit code to the address; it isn't used until verifyBackupEmail. */
export const setBackupEmail = (email: string) => emailRequest("/auth/me/email", "PUT", { email });
export const verifyBackupEmail = (code: string) => emailRequest("/auth/me/email/verify", "POST", { code });
export const removeBackupEmail = () => emailRequest("/auth/me/email", "DELETE");

export async function updateVehicle(
  vehicleId: string,
  changes: { nickname?: string; driver_note?: string }
): Promise<Vehicle> {
  const response = await authFetch(`/vehicles/${vehicleId}`, {
    method: "PATCH",
    body: JSON.stringify(changes),
  });
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't save the changes"));
  }
  return response.json();
}

/** Tell the server which language to send push messages in. */
export async function updateDeviceLocale(locale: string): Promise<void> {
  const response = await authFetch("/auth/me", {
    method: "PATCH",
    body: JSON.stringify({ locale }),
  });
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't save the language"));
  }
}

export async function fetchVehicleQR(vehicleId: string): Promise<VehicleQR> {
  const response = await authFetch(`/vehicles/${vehicleId}/qr`);

  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't load the QR code"));
  }

  return response.json();
}

export async function deleteVehicle(vehicleId: string): Promise<void> {
  const response = await authFetch(`/vehicles/${vehicleId}`, {
    method: "DELETE",
  });

  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't delete the vehicle"));
  }
}

// Alert actions (owner side)
async function alertAction(alertId: string, action: string, body?: object): Promise<Alert> {
  const response = await authFetch(`/alerts/${alertId}/${action}`, {
    method: "POST",
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't update the alert"));
  }
  return response.json();
}

/** "On my way": tells the app the owner has seen it. */
export const acknowledgeAlert = (alertId: string) => alertAction(alertId, "acknowledge");

/** "Sorted": the problem has been dealt with. */
export const resolveAlert = (alertId: string) => alertAction(alertId, "resolve");

/** Report a false or abusive alert; repeat offenders are blocked from sending. */
export const reportAlert = (alertId: string, reason: AlertReportReason = "false_alert") =>
  alertAction(alertId, "report", { reason });

/**
 * GDPR erasure: deletes this phone's device record, vehicles, alerts and push tokens
 * on the server, then forgets the local identity so the next launch starts fresh.
 */
export async function deleteMyData(): Promise<void> {
  const response = await authFetch("/auth/me", { method: "DELETE" });
  if (!response.ok && response.status !== 404) {
    throw new Error(await readError(response, "Couldn't delete your data"));
  }
  sessionRefreshed = false;
  await AsyncStorage.multiRemove([
    DEVICE_ID_KEY,
    JWT_TOKEN_KEY,
    DEVICE_UUID_KEY,
    PUSH_TOKEN_REGISTERED_KEY,
  ]);
}

// Push notifications API
export async function registerPushToken(
  token: string,
  platform: "ios" | "android"
): Promise<void> {
  const response = await authFetch("/push/token", {
    method: "POST",
    body: JSON.stringify({
      token,
      platform,
    }),
  });

  if (!response.ok) {
    throw new Error(await readError(response, "Couldn't register for notifications"));
  }
}

/** The push token last sent to the server (re-sent only when it changes). */
export async function getRegisteredPushToken(): Promise<string | null> {
  const value = await AsyncStorage.getItem(PUSH_TOKEN_REGISTERED_KEY);
  // Older builds stored "true"/"false" here; treat those as "unknown, send again".
  return value && value.startsWith("Expo") ? value : null;
}

export async function setRegisteredPushToken(token: string | null): Promise<void> {
  if (token) await AsyncStorage.setItem(PUSH_TOKEN_REGISTERED_KEY, token);
  else await AsyncStorage.removeItem(PUSH_TOKEN_REGISTERED_KEY);
}
