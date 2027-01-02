import React from "react";
import { View, Text, Pressable, Modal, ScrollView, Switch, ActivityIndicator } from "react-native";
import { X } from "lucide-react-native";
import { AlertType, ALERT_COLORS, ALERT_TYPE_CONFIGS } from "@/lib/constants/alertTypes";
import { AlertIcon } from "@/components/AlertIcon";
import { COLORS, FONT } from "@/components/ui";
import { useT, type I18nKey } from "@/lib/i18n";

interface AlertTypeSelectorModalProps {
  visible: boolean;
  onClose: () => void;
  onSelectType: (type: AlertType) => void;
  /** Leave out when no location is sent. */
  shareLocation?: boolean;
  onShareLocationChange?: (value: boolean) => void;
  sending?: boolean;
}

export function AlertTypeSelectorModal({
  visible,
  onClose,
  onSelectType,
  shareLocation,
  onShareLocationChange,
  sending = false,
}: AlertTypeSelectorModalProps) {
  const t = useT();
  return (
    <Modal visible={visible} animationType="slide" transparent onRequestClose={onClose}>
      <View className="flex-1 bg-black/60 justify-end">
        <View className="bg-background rounded-t-3xl pt-6 pb-10 px-4" style={{ maxHeight: "90%" }}>
          <View className="flex-row items-center justify-between mb-1 px-2">
            <Text className="text-foreground text-2xl font-bold" style={FONT.bold}>
              {t("scan.pickTitle")}
            </Text>
            <Pressable
              onPress={onClose}
              accessibilityRole="button"
              accessibilityLabel={t("common.cancel")}
              className="w-10 h-10 items-center justify-center rounded-full bg-border"
            >
              <X size={20} color={COLORS.foreground} />
            </Pressable>
          </View>
          <Text className="text-muted text-sm mb-5 px-2">{t("scan.pickBody")}</Text>

          <ScrollView contentContainerStyle={{ flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between" }}>
            {ALERT_TYPE_CONFIGS.map((c) => {
              const color = ALERT_COLORS[c.color];
              return (
                <Pressable
                  key={c.type}
                  onPress={() => onSelectType(c.type)}
                  disabled={sending}
                  accessibilityRole="button"
                  accessibilityLabel={t(`alert.${c.type}` as I18nKey)}
                  className="w-[48%] mb-3 rounded-xl p-4 justify-between"
                  style={{
                    backgroundColor: `${color}1a`,
                    borderWidth: 1,
                    borderColor: `${color}4d`,
                    minHeight: 104,
                    opacity: sending ? 0.5 : 1,
                  }}
                >
                  <AlertIcon icon={c.icon} color={color} size={28} />
                  <Text className="text-foreground text-sm font-semibold mt-3" style={FONT.bold}>
                    {t(`alert.${c.type}` as I18nKey)}
                  </Text>
                </Pressable>
              );
            })}
          </ScrollView>

          {onShareLocationChange ? (
            <View className="flex-row items-center justify-between px-2 mt-3">
              <Text className="text-muted text-sm flex-1 mr-3">{t("scan.shareLocation")}</Text>
              <Switch
                value={shareLocation}
                onValueChange={onShareLocationChange}
                trackColor={{ true: COLORS.info, false: COLORS.border }}
                thumbColor={COLORS.foreground}
              />
            </View>
          ) : null}

          {sending ? (
            <View className="flex-row items-center justify-center mt-4">
              <ActivityIndicator color={COLORS.info} />
              <Text className="text-muted ml-2">{t("scan.sending")}</Text>
            </View>
          ) : null}
        </View>
      </View>
    </Modal>
  );
}
