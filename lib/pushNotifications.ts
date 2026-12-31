import { Platform } from "react-native";
import * as Device from "expo-device";
import Constants from "expo-constants";

import { registerPushToken, setRegisteredPushToken } from "@/lib/api";

// Must match ANDROID_CHANNEL_ID in backend/app/services/push_service.py.
export const ANDROID_ALERT_CHANNEL_ID = "alerts";

/** Expo Go (SDK 53+) can't receive remote push; a development or store build can. */
function isExpoGo(): boolean {
  return Constants.appOwnership === "expo";
}

function pushSupported(): boolean {
  return Platform.OS !== "web" && !isExpoGo();
}

/** Lazy-load expo-notifications so Expo Go and web never touch the native module. */
async function getNotificationsModule() {
  return await import("expo-notifications");
}

let configured = false;

/**
 * Call once at app start: shows alerts while the app is open, creates the Android
 * channel, and runs `onOpen` when the owner taps a notification.
 * Returns a function that removes the tap listener.
 */
export async function configureNotifications(onOpen: (alertId?: string) => void): Promise<() => void> {
  if (!pushSupported()) return () => {};

  const Notifications = await getNotificationsModule();

  if (!configured) {
    configured = true;
    Notifications.setNotificationHandler({
      handleNotification: async () => ({
        shouldShowBanner: true,
        shouldShowList: true,
        shouldPlaySound: true,
        shouldSetBadge: false,
      }),
    });

    if (Platform.OS === "android") {
      await Notifications.setNotificationChannelAsync(ANDROID_ALERT_CHANNEL_ID, {
        name: "Vehicle alerts",
        description: "When a neighbour alerts you about your vehicle",
        importance: Notifications.AndroidImportance.HIGH,
        vibrationPattern: [0, 250, 150, 250],
        lightColor: "#00d4ff",
      });
    }
  }

  const alertIdOf = (response: { notification: { request: { content: { data?: any } } } }) => {
    const id = response.notification.request.content.data?.alert_id;
    return typeof id === "string" ? id : undefined;
  };

  // App opened from a notification while it was closed.
  const last = await Notifications.getLastNotificationResponseAsync();
  if (last) onOpen(alertIdOf(last));

  const subscription = Notifications.addNotificationResponseReceivedListener((response) => {
    onOpen(alertIdOf(response));
  });
  return () => subscription.remove();
}

/** Listen for alerts that arrive while the app is open (to refresh the inbox). */
export async function onAlertReceived(callback: () => void): Promise<() => void> {
  if (!pushSupported()) return () => {};
  const Notifications = await getNotificationsModule();
  const subscription = Notifications.addNotificationReceivedListener(() => callback());
  return () => subscription.remove();
}

async function getExpoPushToken(): Promise<string | null> {
  if (!Device.isDevice) {
    console.log("[VizinhoAlert] Push notifications require a physical device");
    return null;
  }

  const Notifications = await getNotificationsModule();
  const projectId =
    (Constants as any).easConfig?.projectId ?? Constants.expoConfig?.extra?.eas?.projectId;
  if (!projectId) {
    console.warn("[VizinhoAlert] No EAS projectId found; push tokens need one.");
    return null;
  }
  const token = await Notifications.getExpoPushTokenAsync({ projectId });
  return token.data;
}

/**
 * Ask for permission (first time only) and send this phone's push token to the API.
 * Runs on every launch and always re-sends the token (one small request), so the
 * server re-links it after a reinstall, a new sign-in or "delete my data".
 */
export async function setupPushNotifications(): Promise<void> {
  if (!pushSupported()) return;

  try {
    const Notifications = await getNotificationsModule();

    const { status: existingStatus } = await Notifications.getPermissionsAsync();
    let finalStatus = existingStatus;
    if (existingStatus !== "granted") {
      const { status } = await Notifications.requestPermissionsAsync();
      finalStatus = status;
    }
    if (finalStatus !== "granted") {
      console.log("[VizinhoAlert] Push notification permission denied");
      return;
    }

    const pushToken = await getExpoPushToken();
    if (!pushToken) return;

    const platform = Platform.OS as "ios" | "android";
    await registerPushToken(pushToken, platform);
    await setRegisteredPushToken(pushToken);
  } catch (error) {
    // Never crash the app over notifications.
    console.warn("[VizinhoAlert] Push notification setup failed (non-critical):", error);
  }
}

/** True when the owner has turned notifications off for this app. */
export async function notificationsBlocked(): Promise<boolean> {
  if (!pushSupported()) return false;
  try {
    const Notifications = await getNotificationsModule();
    const { status } = await Notifications.getPermissionsAsync();
    return status === "denied";
  } catch {
    return false;
  }
}
