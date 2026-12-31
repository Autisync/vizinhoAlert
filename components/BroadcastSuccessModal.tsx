import React from "react";
import { View, Text, Modal } from "react-native";
import { CheckCircle } from "lucide-react-native";
import { AlertType } from "@/lib/constants/alertTypes";
import { Button, COLORS, FONT } from "@/components/ui";
import { useT, type I18nKey } from "@/lib/i18n";

interface BroadcastSuccessModalProps {
  visible: boolean;
  onClose: () => void;
  alertType: AlertType | null;
}

export function BroadcastSuccessModal({ visible, onClose, alertType }: BroadcastSuccessModalProps) {
  const t = useT();
  return (
    <Modal visible={visible} animationType="fade" transparent onRequestClose={onClose}>
      <View className="flex-1 bg-black/80 justify-center items-center px-6">
        <View className="bg-background rounded-2xl p-8 w-full max-w-sm items-center border border-border">
          <View className="w-20 h-20 rounded-full bg-ok/15 items-center justify-center mb-6">
            <CheckCircle size={48} color={COLORS.ok} strokeWidth={1.5} />
          </View>
          <Text className="text-foreground text-2xl font-bold mb-2 text-center" style={FONT.bold}>
            {t("scan.sentTitle")}
          </Text>
          <Text className="text-muted text-center mb-6">{t("scan.sentBody")}</Text>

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
