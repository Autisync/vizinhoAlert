import React from "react";
import { View, Text, Modal } from "react-native";
import { BellOff, CheckCircle } from "lucide-react-native";
import { AlertType } from "@/lib/constants/alertTypes";
import type { AlertDelivery } from "@/types/alerts";
import { Button, COLORS, FONT } from "@/components/ui";
import { useT, type I18nKey } from "@/lib/i18n";

interface BroadcastSuccessModalProps {
  visible: boolean;
  onClose: () => void;
  alertType: AlertType | null;
  /** Whether a push could be sent to the owner; "pending" when not known yet. */
  delivery: AlertDelivery;
}

export function BroadcastSuccessModal({ visible, onClose, alertType, delivery }: BroadcastSuccessModalProps) {
  const t = useT();
  const failed = delivery === "failed";
  const Icon = failed ? BellOff : CheckCircle;
  const title = failed ? "scan.failedTitle" : delivery === "sent" ? "scan.sentTitle" : "scan.pendingTitle";
  const body = failed ? "scan.failedBody" : delivery === "sent" ? "scan.sentBody" : "scan.pendingBody";
  return (
    <Modal visible={visible} animationType="fade" transparent onRequestClose={onClose}>
      <View className="flex-1 bg-black/80 justify-center items-center px-6">
        <View className="bg-background rounded-2xl p-8 w-full max-w-sm items-center border border-border">
          <View className={`w-20 h-20 rounded-full items-center justify-center mb-6 ${failed ? "bg-warning/15" : "bg-ok/15"}`}>
            <Icon size={48} color={failed ? COLORS.warning : COLORS.ok} strokeWidth={1.5} />
          </View>
          <Text className="text-foreground text-2xl font-bold mb-2 text-center" style={FONT.bold}>
            {t(title)}
          </Text>
          <Text className="text-muted text-center mb-6">{t(body)}</Text>

          {alertType ? (
            <View className="bg-card rounded-lg p-4 w-full mb-6 flex-row items-center justify-between">
              <Text className="text-muted text-sm">{t("scan.sentType")}</Text>
              <Text className="text-foreground text-sm font-semibold" style={FONT.bold}>
                {t(`alert.${alertType}` as I18nKey)}
              </Text>
            </View>
          ) : null}

          <View className="w-full">
            <Button label={t("common.done")} onPress={onClose} />
          </View>
        </View>
      </View>
    </Modal>
  );
}
