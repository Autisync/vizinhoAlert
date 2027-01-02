// Shows notifications for the web app. It caches nothing: the app always loads fresh.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

const windows = () => self.clients.matchAll({ type: "window", includeUncontrolled: true });

self.addEventListener("push", (event) => {
  let message = {};
  try {
    message = event.data ? event.data.json() : {};
  } catch (e) {
    // show something anyway: browsers withdraw the permission after silent pushes
  }
  const data = message.data || {};
  event.waitUntil(
    Promise.all([
      self.registration.showNotification(message.title || "VizinhoAlert", {
        body: message.body || "",
        icon: "/app/icon-192.png",
        badge: "/app/badge-96.png",
        tag: data.alert_id ? data.kind + "-" + data.alert_id : undefined,
        data,
      }),
      windows().then((all) => all.forEach((w) => w.postMessage({ type: "received" }))),
    ])
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const data = event.notification.data || {};
  const query =
    data.kind === "status" ? "?tab=sent" : data.alert_id ? "?tab=received&alert=" + encodeURIComponent(data.alert_id) : "";
  event.waitUntil(
    windows().then((all) => {
      const open = all.find((w) => new URL(w.url).pathname.startsWith("/app"));
      if (!open) return self.clients.openWindow("/app/" + query);
      open.postMessage({ type: "open", data });
      return open.focus();
    })
  );
});
