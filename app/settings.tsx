import React, { useCallback, useState } from "react";
import { View, Text, ScrollView, Pressable, ActivityIndicator, Linking, Alert as RNAlert } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useFocusEffect, useRouter } from "expo-router";
import Constants from "expo-constants";
import { BellOff, Car, Info, Shield, Trash2 } from "lucide-react-native";

import { deleteMyData, getOrCreateDeviceId, updateDeviceLocale } from "@/lib/api";
import { notificationsBlocked } from "@/lib/pushNotifications";
import { ALERT_EXPIRY_DAYS } from "@/types/alerts";
import { COLORS, FONT, SegmentedControl } from "@/components/ui";
import { getLocale, getLocaleOverride, setLocale, useT, type Locale } from "@/lib/i18n";

const APP_VERSION = Constants.expoConfig?.version ?? "1.0.0";

type LangChoice = "auto" | Locale;

function Row({ icon: Icon, title, body }: { icon: typeof Shield; title: string; body: string }) {
  return (
    <View className="flex-row items-start mb-5">
      <Icon size={20} color={COLORS.info} />
      <View className="flex-1 ml-3">
        <Text className="text-foreground text-sm font-medium mb-1">{title}</Text>
        <Text className="text-muted text-sm">{body}</Text>
      </View>
    </View>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <View className="mb-8">
      <Text className="text-foreground text-lg font-semibold mb-4" style={FONT.bold}>
        {title}
      </Text>
      {children}
    </View>
  );
}

export default function SettingsScreen() {
  const t = useT();
  const router = useRouter();
  const [deviceId, setDeviceId] = useState("");
  const [pushBlocked, setPushBlocked] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [lang, setLang] = useState<LangChoice>(getLocaleOverride() ?? "auto");

  useFocusEffect(
    useCallback(() => {
      getOrCreateDeviceId().then(setDeviceId);
      notificationsBlocked().then(setPushBlocked);
    }, [])
  );

  const changeLanguage = async (choice: LangChoice) => {
    setLang(choice);
    await setLocale(choice === "auto" ? null : choice);
    // Push messages follow the app language; failure here is harmless (sent again on next launch).
    updateDeviceLocale(getLocale()).catch(() => {});
  };

  const confirmDelete = () => {
    RNAlert.alert(t("settings.deleteTitle"), t("settings.deleteBody"), [
      { text: t("common.cancel"), style: "cancel" },
      {
        text: t("settings.deleteConfirm"),
        style: "destructive",
        onPress: async () => {
          setDeleting(true);
          try {
            await deleteMyData();
            RNAlert.alert(t("settings.deleted"), t("settings.deletedBody"));
            router.replace("/");
          } catch (error: any) {
            RNAlert.alert(t("settings.deleteFailed"), error?.message ?? t("common.tryAgain"));
          } finally {
            setDeleting(false);
          }
        },
      },
    ]);
  };

  return (
    <SafeAreaView className="flex-1 bg-background" edges={["bottom"]}>
      <ScrollView className="flex-1" contentContainerStyle={{ padding: 16, paddingTop: 24 }}>
        {pushBlocked ? (
          <Pressable
            onPress={() => Linking.openSettings()}
            accessibilityRole="button"
            className="bg-warning/15 border border-warning/40 rounded-xl p-4 mb-8 flex-row items-start"
          >
            <BellOff size={20} color={COLORS.warning} />
            <View className="flex-1 ml-3">
              <Text className="text-foreground text-sm font-medium mb-1">{t("settings.notificationsOff")}</Text>
              <Text className="text-muted text-sm">{t("settings.notificationsOffBody")}</Text>
            </View>
          </Pressable>
        ) : null}

        <Section title={t("settings.language")}>
          <SegmentedControl<LangChoice>
            value={lang}
            onChange={changeLanguage}
            options={[
              { value: "auto", label: t("settings.languageAuto") },
              { value: "pt", label: "Português" },
              { value: "en", label: "English" },
            ]}
          />
        </Section>

        <Section title={t("settings.privacy")}>
          <View className="bg-card rounded-xl p-5 pb-0">
            <Row
              icon={Shield}
              title={t("settings.deviceId")}
              body={deviceId ? `${deviceId.substring(0, 8)}…${deviceId.substring(deviceId.length - 4)}` : "…"}
            />
            <Row icon={Car} title={t("settings.hashedTitle")} body={t("settings.hashedBody")} />
            <Row icon={Trash2} title={t("settings.autoDeleteTitle")} body={t("settings.autoDeleteBody", { days: ALERT_EXPIRY_DAYS })} />
            <Row icon={Info} title={t("settings.noDataTitle")} body={t("settings.noDataBody")} />
          </View>
        </Section>

        <Section title={t("settings.yourData")}>
          <Pressable
            onPress={confirmDelete}
            disabled={deleting}
            accessibilityRole="button"
            className="bg-urgent/15 border border-urgent/40 rounded-xl p-4 flex-row items-center"
          >
            {deleting ? <ActivityIndicator color={COLORS.urgent} /> : <Trash2 size={20} color={COLORS.urgent} />}
            <View className="flex-1 ml-3">
              <Text className="text-foreground text-sm font-medium">{t("settings.delete")}</Text>
              <Text className="text-muted text-xs mt-1">{t("settings.deleteSub")}</Text>
            </View>
          </Pressable>
        </Section>

        <Section title={t("settings.about")}>
          <View className="bg-card rounded-xl p-5">
            <Text className="text-foreground text-xl font-bold mb-2" style={FONT.bold}>
              VizinhoAlert
            </Text>
            <Text className="text-muted text-sm mb-4">{t("settings.aboutBody")}</Text>
            <View className="border-t border-border pt-4">
              <Text className="text-muted text-xs text-center" style={FONT.mono}>
                {t("settings.footer")}
              </Text>
              <Text className="text-muted text-xs text-center mt-1" style={FONT.mono}>
                {t("settings.version", { v: APP_VERSION })}
              </Text>
            </View>
          </View>
        </Section>
      </ScrollView>
    </SafeAreaView>
  );
}
