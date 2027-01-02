import React, { useCallback, useState } from "react";
import { View, Text } from "react-native";
import { useFocusEffect } from "expo-router";

import { fetchBackupEmail, removeBackupEmail, setBackupEmail, verifyBackupEmail } from "@/lib/api";
import type { BackupEmail } from "@/types/alerts";
import { Button, Field, Section } from "@/components/ui";
import { showDialog } from "@/lib/dialog";
import { useT } from "@/lib/i18n";

/** Optional address used when a push can't be sent. Hidden unless the server can send email. */
export function BackupEmailSection() {
  const t = useT();
  const [saved, setSaved] = useState<BackupEmail | null>(null);
  const [address, setAddress] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);

  useFocusEffect(
    useCallback(() => {
      fetchBackupEmail().then(setSaved).catch(() => {});
    }, [])
  );

  const run = async (request: () => Promise<BackupEmail>) => {
    setBusy(true);
    try {
      setSaved(await request());
      setCode("");
    } catch (error: any) {
      showDialog(t("settings.emailFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setBusy(false);
    }
  };

  // An address already saved can always be removed, even if email was turned off since.
  if (!saved || !(saved.email_available || saved.email || saved.email_pending)) return null;

  return (
    <Section title={t("settings.email")}>
      <View className="bg-card rounded-xl p-5">
        <Text className="text-muted text-sm mb-4">
          {saved.email ? t("settings.emailActive", { email: saved.email }) : t("settings.emailBody")}
        </Text>
        {saved.email_pending ? (
          <>
            <Field
              label={t("settings.emailCode", { email: saved.email_pending })}
              value={code}
              onChangeText={(text) => setCode(text.replace(/\D/g, ""))}
              keyboardType="number-pad"
              autoComplete="one-time-code"
              maxLength={6}
              className="bg-background rounded-lg px-4 py-3 text-foreground text-base"
            />
            <View className="gap-2">
              <Button
                label={t("settings.emailConfirm")}
                onPress={() => run(() => verifyBackupEmail(code))}
                busy={busy}
                disabled={code.length !== 6}
              />
              <Button
                label={t("settings.emailOther")}
                variant="secondary"
                onPress={() => setSaved({ ...saved, email_pending: null })}
                disabled={busy}
              />
            </View>
          </>
        ) : saved.email ? (
          <Button label={t("settings.emailRemove")} variant="secondary" onPress={() => run(removeBackupEmail)} busy={busy} />
        ) : (
          <>
            <Field
              label={t("settings.emailAddress")}
              value={address}
              onChangeText={setAddress}
              keyboardType="email-address"
              autoComplete="email"
              autoCapitalize="none"
              autoCorrect={false}
              maxLength={254}
              className="bg-background rounded-lg px-4 py-3 text-foreground text-base"
            />
            <Button
              label={t("settings.emailSend")}
              onPress={() => run(() => setBackupEmail(address.trim()))}
              busy={busy}
              disabled={!/^\S+@\S+\.\S+$/.test(address.trim())}
            />
          </>
        )}
      </View>
    </Section>
  );
}
