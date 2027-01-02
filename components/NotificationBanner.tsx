import React from "react";
import { Platform } from "react-native";

import { Banner } from "@/components/ui";
import { useT } from "@/lib/i18n";
import type { NotificationState } from "@/lib/pushNotifications";

/** Says why the owner won't hear about alerts, and what to do. Nothing when all is well. */
export function NotificationBanner({ state, onPress }: { state: NotificationState; onPress: () => void }) {
  const t = useT();
  if (state === "on") return null;
  if (Platform.OS !== "web") return <Banner tone="warning" title={t("home.notificationsOff")} onPress={onPress} />;
  if (state === "ask") return <Banner tone="warning" title={t("web.askTitle")} body={t("web.askBody")} onPress={onPress} />;
  if (state === "failed") return <Banner tone="error" title={t("web.failedTitle")} body={t("web.failedBody")} onPress={onPress} />;
  return <Banner tone="warning" title={t("settings.notificationsOff")} body={t(state === "blocked" ? "web.blocked" : "web.unsupported")} />;
}
