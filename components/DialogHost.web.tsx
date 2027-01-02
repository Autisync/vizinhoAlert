import React, { useSyncExternalStore } from "react";
import { Modal, Text, View } from "react-native";

import { closeDialog, currentDialog, subscribeDialogs, type DialogButton } from "@/lib/dialog.web";
import { Button, FONT } from "@/components/ui";

/** Draws lib/dialog.web.ts messages on top of everything else. */
export function DialogHost() {
  const dialog = useSyncExternalStore(subscribeDialogs, currentDialog, currentDialog);
  if (!dialog) return null;

  const press = (button?: DialogButton) => {
    closeDialog();
    button?.onPress?.();
  };
  const cancel = dialog.buttons.find((b) => b.style === "cancel") ?? (dialog.buttons.length === 1 ? dialog.buttons[0] : undefined);

  return (
    <Modal visible transparent animationType="fade" onRequestClose={() => press(cancel)}>
      <View className="flex-1 bg-black/70 items-center justify-center p-6">
        <View className="bg-card rounded-2xl p-6 w-full max-w-sm">
          <Text accessibilityRole="header" className="text-foreground text-xl font-bold mb-2" style={FONT.bold}>
            {dialog.title}
          </Text>
          {dialog.body ? <Text className="text-muted text-base mb-6">{dialog.body}</Text> : <View className="h-4" />}
          <View className="gap-2">
            {dialog.buttons
              .filter((b) => b !== cancel || dialog.buttons.length === 1)
              .map((b) => (
                <Button
                  key={b.text}
                  label={b.text ?? "OK"}
                  variant={b.style === "destructive" ? "danger" : "primary"}
                  onPress={() => press(b)}
                />
              ))}
            {cancel && dialog.buttons.length > 1 ? (
              <Button label={cancel.text ?? ""} variant="secondary" onPress={() => press(cancel)} />
            ) : null}
          </View>
        </View>
      </View>
    </Modal>
  );
}
