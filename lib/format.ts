import { getLocale, t } from "@/lib/i18n";

export function formatTimeAgo(dateString: string): string {
  const diff = Date.now() - new Date(dateString).getTime();
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);
  if (minutes < 1) return t("time.justNow");
  if (minutes < 60) return t("time.minutes", { n: minutes });
  if (hours < 24) return t("time.hours", { n: hours });
  return t("time.days", { n: days });
}

export function formatCountdown(dateString: string): string {
  const diff = new Date(dateString).getTime() - Date.now();
  if (diff <= 0) return t("status.expired");
  return t("time.left", { n: Math.max(1, Math.floor(diff / 86400000)) });
}

export function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString(getLocale() === "pt" ? "pt-PT" : "en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
