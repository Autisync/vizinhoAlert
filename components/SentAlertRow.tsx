import React, { memo } from "react";
import { View, Text } from "react-native";
import { BellOff, CheckCircle2, Clock, Navigation } from "lucide-react-native";
import { SentAlert } from "@/types/alerts";
import { normalizeAlertType } from "@/lib/constants/alertTypes";
import { COLORS, FONT } from "@/components/ui";
import { formatTimeAgo } from "@/lib/format";
import { useT, type I18nKey } from "@/lib/i18n";

/** One alert this phone sent, and what the owner answered. */
function SentAlertRowInner({ alert }: { alert: SentAlert }) {
  const t = useT();
  const type = normalizeAlertType(alert.alert_type);
  const answered = alert.status === "acknowledged" || alert.status === "resolved";
  const unreached = alert.status === "active" && alert.delivery === "failed";
  const Icon = unreached ? BellOff : alert.status === "resolved" ? CheckCircle2 : alert.status === "acknowledged" ? Navigation : Clock;
  const statusText =
    unreached ? t("status.notNotified") : alert.status === "active" ? t("status.waiting") : t(`status.${alert.status}` as I18nKey);

  return (
    <View className="bg-card border border-border rounded-xl p-4 mb-3 flex-row items-center">
      <View className="flex-1">
        <Text className="text-foreground text-base font-semibold" style={FONT.bold}>
          {t(`alert.${type}` as I18nKey)}
        </Text>
        <Text className="text-muted text-xs mt-1" style={FONT.mono}>
          {alert.vehicle_nickname ? t("home.sentTo", { name: alert.vehicle_nickname }) : t("home.sentToUnknown")} ·{" "}
          {formatTimeAgo(alert.created_at)}
        </Text>
      </View>
      <View className="flex-row items-center ml-3">
        <Icon size={16} color={answered ? COLORS.ok : unreached ? COLORS.warning : COLORS.muted} />
        <Text className={`text-xs ml-1 ${answered ? "text-ok" : unreached ? "text-warning" : "text-muted"}`}>{statusText}</Text>
      </View>
    </View>
  );
}

export const SentAlertRow = memo(SentAlertRowInner);
