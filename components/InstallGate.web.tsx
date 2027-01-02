import React, { useState } from "react";
import { Linking, Pressable, ScrollView, Text, View } from "react-native";

import { Bell, Share, SquarePlus, type LucideIcon } from "@/components/icons";
import { COLORS, FONT } from "@/components/ui";
import { getLocale, useT } from "@/lib/i18n";
import { isAppleMobile, isInstalled } from "@/lib/webInstall";

function Step({ icon: Icon, text }: { icon: LucideIcon; text: string }) {
  return (
    <View className="flex-row items-center bg-card rounded-xl p-4 mb-3">
      <Icon size={24} color={COLORS.info} />
      <Text className="text-foreground text-base flex-1 ml-4">{text}</Text>
    </View>
  );
}

/**
 * On iPhone and iPad, notifications only work from the home screen, and an app opened from
 * there doesn't see what was saved in Safari. So nobody adds a car before installing.
 */
export function InstallGate({ children }: { children: React.ReactNode }) {
  const t = useT();
  const [mustInstall] = useState(() => isAppleMobile() && !isInstalled());
  if (!mustInstall) return <>{children}</>;
  return (
    <ScrollView className="flex-1 bg-background" contentContainerStyle={{ padding: 24, paddingTop: 56 }}>
      <Text accessibilityRole="header" className="text-foreground text-2xl font-bold mb-3" style={FONT.bold}>
        {t("install.title")}
      </Text>
      <Text className="text-muted text-base mb-8">{t("install.body")}</Text>
      <Step icon={Share} text={t("install.step1")} />
      <Step icon={SquarePlus} text={t("install.step2")} />
      <Step icon={Bell} text={t("install.step3")} />
      <Pressable
        onPress={() => Linking.openURL(`/vehicle/find?lang=${getLocale()}`)}
        accessibilityRole="link"
        className="py-4 mt-4"
      >
        <Text className="text-info text-base">{t("install.justAlert")}</Text>
      </Pressable>
    </ScrollView>
  );
}
