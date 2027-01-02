import React, { memo, useState } from "react";
import { View, Text, Pressable, ActivityIndicator } from "react-native";
import { Alert } from "@/types/alerts";
import { ALERT_COLORS, ALERT_TYPE_CONFIGS, normalizeAlertType } from "@/lib/constants/alertTypes";
import { AlertIcon } from "@/components/AlertIcon";
import { COLORS, FONT } from "@/components/ui";
import { formatTimeAgo, formatCountdown } from "@/lib/format";
import { acknowledgeAlert, resolveAlert, reportAlert } from "@/lib/api";
import { showDialog } from "@/lib/dialog";
import { useT, type I18nKey } from "@/lib/i18n";

interface AlertCardProps {
  alert: Alert;
  /** Called with the updated alert after the owner acts on it. */
  onChange?: (alert: Alert) => void;
  highlighted?: boolean;
}

const borderColorMap = {
  warning: "border-warning/30",
  info: "border-info/30",
  urgent: "border-urgent/30",
};

type Action = "acknowledge" | "resolve" | "report";

function AlertCardInner({ alert, onChange, highlighted }: AlertCardProps) {
  const t = useT();
  const [busy, setBusy] = useState<Action | null>(null);

  const type = normalizeAlertType(alert.alert_type);
  const config = ALERT_TYPE_CONFIGS.find((c) => c.type === type);
  if (!config) return null;

  const color = ALERT_COLORS[config.color];
  const borderClass = highlighted ? "border-info" : borderColorMap[config.color];
  const status = alert.status ?? "active";
  const isOpen = status === "active" || status === "acknowledged";

  const run = async (action: Action) => {
    if (busy) return;
    setBusy(action);
    try {
      const fn = action === "acknowledge" ? acknowledgeAlert : action === "resolve" ? resolveAlert : reportAlert;
      onChange?.(await fn(alert.id));
    } catch (error: any) {
      showDialog(t("card.updateFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setBusy(null);
    }
  };

  const confirmReport = () => {
    showDialog(t("card.reportTitle"), t("card.reportBody"), [
      { text: t("common.cancel"), style: "cancel" },
      { text: t("card.report"), style: "destructive", onPress: () => run("report") },
    ]);
  };

  return (
    <View
      className={`bg-card border ${borderClass} rounded-xl p-4 mb-4`}
      style={{ borderWidth: 1, opacity: isOpen ? 1 : 0.65 }}
      accessible={false}
    >
      <View className="flex-row items-start">
        <View
          className="w-12 h-12 rounded-lg items-center justify-center mr-4"
          style={{ backgroundColor: `${color}1f` }}
        >
          <AlertIcon icon={config.icon} color={color} size={24} />
        </View>

        <View className="flex-1">
          <View className="flex-row items-center justify-between mb-1">
            <Text className="text-foreground text-lg font-semibold flex-1" style={FONT.bold}>
              {t(`alert.${type}` as I18nKey)}
            </Text>
            {status !== "active" ? (
              <Text className="text-muted text-xs ml-2" style={FONT.mono}>
                {t(`status.${status}` as I18nKey)}
              </Text>
            ) : null}
          </View>
          <Text className="text-muted text-xs" style={FONT.mono}>
            {formatTimeAgo(alert.created_at)} · {formatCountdown(alert.expires_at)}
          </Text>
          {alert.via_plate ? <Text className="text-muted text-xs mt-1">{t("card.viaPlate")}</Text> : null}
        </View>
      </View>

      {isOpen ? (
        <View className="flex-row gap-2 mt-4">
          {status === "active" ? (
            <ActionButton label={t("card.onMyWay")} busy={busy === "acknowledge"} onPress={() => run("acknowledge")} primary />
          ) : null}
          <ActionButton
            label={t("card.sorted")}
            busy={busy === "resolve"}
            onPress={() => run("resolve")}
            primary={status !== "active"}
          />
          <ActionButton label={t("card.report")} busy={busy === "report"} onPress={confirmReport} />
        </View>
      ) : null}
    </View>
  );
}

function ActionButton({
  label,
  onPress,
  busy,
  primary,
}: {
  label: string;
  onPress: () => void;
  busy: boolean;
  primary?: boolean;
}) {
  return (
    <Pressable
      onPress={onPress}
      disabled={busy}
      accessibilityRole="button"
      accessibilityLabel={label}
      className={`flex-auto px-2 py-3 rounded-lg items-center justify-center ${primary ? "bg-info" : "bg-border"}`}
    >
      {busy ? (
        <ActivityIndicator size="small" color={primary ? COLORS.background : COLORS.foreground} />
      ) : (
        <Text className={`text-sm font-bold ${primary ? "text-background" : "text-foreground"}`} style={FONT.bold}>
          {label}
        </Text>
      )}
    </Pressable>
  );
}

export const AlertCard = memo(AlertCardInner);
