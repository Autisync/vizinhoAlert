/**
 * Notifications in a browser: the service worker (public/sw.js) shows them, and the API
 * sends them through the browser's own push service. Same functions as pushNotifications.ts.
 */
import { fetchWebPushKey, registerWebPush } from "@/lib/api";
import type { NotificationKind, NotificationState } from "@/lib/pushNotifications";

export type { NotificationKind, NotificationState };

const supported = () =>
  typeof window !== "undefined" && "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

async function registration(): Promise<ServiceWorkerRegistration> {
  await navigator.serviceWorker.register("/app/sw.js", { scope: "/app/" });
  return navigator.serviceWorker.ready;
}

function onMessage(type: string, run: (data: any) => void): () => void {
  const listen = (event: MessageEvent) => {
    if (event.data?.type === type) run(event.data.data ?? {});
  };
  navigator.serviceWorker.addEventListener("message", listen);
  return () => navigator.serviceWorker.removeEventListener("message", listen);
}

/** A tap while the app is closed opens /app/?alert=…, which the router reads by itself. */
export async function configureNotifications(
  onOpen: (alertId?: string, kind?: NotificationKind) => void
): Promise<() => void> {
  if (!supported()) return () => {};
  await registration();
  return onMessage("open", (data) =>
    onOpen(typeof data.alert_id === "string" ? data.alert_id : undefined, data.kind === "status" ? "status" : "alert")
  );
}

export async function onAlertReceived(callback: () => void): Promise<() => void> {
  return supported() ? onMessage("received", callback) : () => {};
}

function toBytes(key: string): Uint8Array<ArrayBuffer> {
  const text = atob(key.replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(text, (c) => c.charCodeAt(0));
}

function sameKey(subscription: PushSubscription, key: Uint8Array): boolean {
  const used = subscription.options.applicationServerKey;
  if (!used) return false;
  const bytes = new Uint8Array(used);
  return bytes.length === key.length && bytes.every((b, i) => b === key[i]);
}

async function subscribe(): Promise<void> {
  const [{ pushManager }, key] = await Promise.all([registration(), fetchWebPushKey().then(toBytes)]);
  let subscription = await pushManager.getSubscription();
  if (subscription && !sameKey(subscription, key)) {
    await subscription.unsubscribe(); // the server has a new key
    subscription = null;
  }
  subscription ??= await pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key });
  await registerWebPush(subscription.toJSON());
}

/** This visit's attempt to link the browser: true once the server can reach it. */
let linking: Promise<boolean> | null = null;

function link(): Promise<boolean> {
  return subscribe().then(
    () => true,
    (error) => {
      console.warn("[VizinhoAlert] Browser notifications failed:", error);
      return false;
    }
  );
}

/** On every visit: link this browser again if notifications are on. Never asks; that takes a tap. */
export async function setupPushNotifications(): Promise<void> {
  if (!supported() || Notification.permission !== "granted") return;
  await (linking = link());
}

export async function notificationState(): Promise<NotificationState> {
  if (!supported()) return "unsupported";
  if (Notification.permission === "denied") return "blocked";
  if (Notification.permission !== "granted") return "ask";
  return (await (linking ??= link())) ? "on" : "ask";
}

/** Must run from a tap: browsers ignore the question otherwise. */
export async function enableNotifications(): Promise<NotificationState> {
  if (!supported()) return "unsupported";
  if ((await Notification.requestPermission()) === "granted") {
    await setupPushNotifications();
    // Ask the browser not to clear this site's data when it runs low on space.
    navigator.storage?.persist?.().catch(() => {});
    return (await linking) ? "on" : "failed";
  }
  return notificationState();
}
