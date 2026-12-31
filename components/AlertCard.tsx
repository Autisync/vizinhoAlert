import React, { useState } from "react";
import { View, Text, Pressable, ActivityIndicator, Alert as RNAlert } from "react-native";
import { Alert } from "@/types/alerts";
import { ALERT_TYPE_CONFIGS, normalizeAlertType } from "@/lib/constants/alertTypes";
import { AlertIcon } from "@/components/AlertIcon";
import { formatTimeAgo, formatCountdown } from "@/lib/format";
import { acknowledgeAlert, resolveAlert, reportAlert } from "@/lib/api";

interface AlertCardProps {
  alert: Alert;
  /** Called with the updated alert after the owner acts on it. */
  onChange?: (alert: Alert) => void;
  highlighted?: boolean;
}

const colorMap = {
  warning: "#ff9500",
  info: "#00d4ff",
  urgent: "#ff3b30",
};

const borderColorMap = {
  warning: "border-warning/30",
  info: "border-info/30",
  urgent: "border-urgent/30",
};

const STATUS_LABEL: Record<string, string> = {
  acknowledged: "On my way",
  resolved: "Sorted",
  flagged: "Reported",
  expired: "Expired",
};

type Action = "acknowledge" | "resolve" | "report";

export function AlertCard({ alert, onChange, highlighted }: AlertCardProps) {
  const [busy, setBusy] = useState<Action | null>(null);

  const normalizedType = normalizeAlertType(alert.alert_type);
  const config = ALERT_TYPE_CONFIGS.find((t) => t.type === normalizedType);
  if (!config) return null;

  const color = colorMap[config.color];
  const borderClass = highlighted ? "border-info" : borderColorMap[config.color];
  const status = alert.status ?? "active";
  const isOpen = status === "active" || status === "acknowledged";

  const run = async (action: Action) => {
    if (busy) return;
    setBusy(action);
    try {
      const fn = action === "acknowledge" ? acknowledgeAlert : action === "resolve" ? resolveAlert : reportAlert;
      const updated = await fn(alert.id);
      onChange?.(updated);
    } catch (error: any) {
      RNAlert.alert("Couldn't update the alert", error?.message ?? "Please try again.");
    } finally {
      setBusy(null);
    }
  };

  const confirmReport = () => {
    RNAlert.alert(
      "Report this alert?",
      "Use this if the alert was false or felt like harassment. The sender isn't told; senders who are reported repeatedly are blocked from sending alerts.",
      [
        { text: "Cancel", style: "cancel" },
        { text: "Report", style: "destructive", onPress: () => run("report") },
      ]
    );
  };

  return (
    <View
      className={`bg-background border ${borderClass} rounded-lg p-4 mb-4`}
      style={{ borderWidth: 1, opacity: isOpen ? 1 : 0.6 }}
    >
      <View className="flex-row items-start">
        <View
          className="w-12 h-12 rounded-lg items-center justify-center mr-4"
          style={{ backgroundColor: `${color}15` }}
        >
          <AlertIcon icon={config.icon} color={color} size={24} />
        </View>

        <View className="flex-1">
          <View className="flex-row items-center justify-between mb-1">
            <Text
              className="text-foreground text-lg font-semibold flex-1"
              style={{ fontFamily: "SpaceGrotesk_700Bold" }}
            >
              {config.label}
            </Text>
            {STATUS_LABEL[status] ? (
              <Text className="text-muted text-xs ml-2" style={{ fontFamily: "IBMPlexMono_400Regular" }}>
                {STATUS_LABEL[status]}
              </Text>
            ) : null}
          </View>

          <View className="flex-row items-center gap-3">
            <Text className="text-muted text-xs" style={{ fontFamily: "IBMPlexMono_400Regular" }}>
              {formatTimeAgo(alert.created_at)}
            </Text>
            <Text className="text-muted text-xs">•</Text>
            <Text className="text-muted text-xs" style={{ fontFamily: "IBMPlexMono_400Regular" }}>
              {formatCountdown(alert.expires_at)}
            </Text>
          </View>
        </View>
      </View>

      {isOpen ? (
        <View className="flex-row gap-2 mt-4">
          {status === "active" ? (
            <ActionButton label="On my way" busy={busy === "acknowledge"} onPress={() => run("acknowledge")} primary />
          ) : null}
          <ActionButton
            label="Sorted"
            busy={busy === "resolve"}
            onPress={() => run("resolve")}
            primary={status !== "active"}
          />
          <ActionButton label="Report" busy={busy === "report"} onPress={confirmReport} />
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
      className={`flex-1 py-2 rounded-md items-center justify-center ${primary ? "bg-info" : "bg-border"}`}
    >
      {busy ? (
        <ActivityIndicator size="small" color={primary ? "#1a1d23" : "#f4f1ea"} />
      ) : (
        <Text
          className={`text-sm font-bold ${primary ? "text-background" : "text-foreground"}`}
          style={{ fontFamily: "SpaceGrotesk_700Bold" }}
        >
          {label}
        </Text>
      )}
    </Pressable>
  );
}
