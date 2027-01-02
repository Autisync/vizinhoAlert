import React, { useSyncExternalStore } from "react";
import { Text, View } from "react-native";

import { Button, Section } from "@/components/ui";
import { useT } from "@/lib/i18n";
import { canInstall, install, subscribeInstall } from "@/lib/webInstall";

export function WebAppSection() {
  const t = useT();
  const installable = useSyncExternalStore(subscribeInstall, canInstall, () => false);
  return (
    <Section title={t("web.section")}>
      <View className="bg-card rounded-xl p-5">
        <Text className="text-muted text-sm">{t("web.storage")}</Text>
        {installable ? (
          <View className="mt-4">
            <Button label={t("web.install")} variant="secondary" onPress={install} />
          </View>
        ) : null}
      </View>
    </Section>
  );
}
