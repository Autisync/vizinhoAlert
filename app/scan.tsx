import React, { useCallback, useEffect, useRef, useState } from "react";
import { View, Text, Pressable, Alert as RNAlert, Linking } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useLocalSearchParams, useRouter } from "expo-router";
import { CameraView, useCameraPermissions } from "expo-camera";
import * as Location from "expo-location";
import * as Haptics from "expo-haptics";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { X, Camera } from "lucide-react-native";

import { AlertType } from "@/lib/constants/alertTypes";
import { createAlert } from "@/lib/api";
import type { AlertDelivery } from "@/types/alerts";
import { extractQrToken } from "@/lib/qrToken";
import { AlertTypeSelectorModal } from "@/components/AlertTypeSelectorModal";
import { BroadcastSuccessModal } from "@/components/BroadcastSuccessModal";
import { Button, COLORS, FONT } from "@/components/ui";
import { useT } from "@/lib/i18n";

const SHARE_LOCATION_KEY = "@vizinhoalert:share_location";

/** Approximate position, or null. Never blocks the alert for more than ~5 s. */
async function approximatePosition(): Promise<{ latitude: number; longitude: number } | null> {
  try {
    const { status } = await Location.requestForegroundPermissionsAsync();
    if (status !== "granted") return null;
    const recent = await Location.getLastKnownPositionAsync({ maxAge: 2 * 60 * 1000 });
    if (recent) return recent.coords;
    const fresh = await Promise.race([
      Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced }),
      new Promise<null>((resolve) => setTimeout(() => resolve(null), 5000)),
    ]);
    return fresh ? fresh.coords : null;
  } catch {
    return null;
  }
}

export default function ScanScreen() {
  const t = useT();
  const router = useRouter();
  const params = useLocalSearchParams<{ token?: string }>();
  const [permission, requestPermission] = useCameraPermissions();
  const scannedRef = useRef(false);
  const [scannedToken, setScannedToken] = useState<string | null>(null);
  const [pickerVisible, setPickerVisible] = useState(false);
  const [successVisible, setSuccessVisible] = useState(false);
  const [sentType, setSentType] = useState<AlertType | null>(null);
  const [delivery, setDelivery] = useState<AlertDelivery>("pending");
  const [sending, setSending] = useState(false);
  const [shareLocation, setShareLocation] = useState(false);

  useEffect(() => {
    AsyncStorage.getItem(SHARE_LOCATION_KEY).then((v) => setShareLocation(v === "true")).catch(() => {});
  }, []);

  useEffect(() => {
    if (permission && !permission.granted && permission.canAskAgain) requestPermission();
  }, [permission, requestPermission]);

  const openPicker = useCallback((token: string) => {
    scannedRef.current = true;
    setScannedToken(token);
    setPickerVisible(true);
  }, []);

  // Opened from a sticker link (vizinhoalert://scan?token=…): skip the camera.
  useEffect(() => {
    const token = params.token ? extractQrToken(String(params.token)) : null;
    if (token) openPicker(token);
  }, [params.token, openPicker]);

  const reset = () => {
    scannedRef.current = false;
    setScannedToken(null);
  };

  const handleBarCodeScanned = ({ data }: { data: string }) => {
    if (scannedRef.current) return; // the camera fires many times per second
    const token = extractQrToken(data);
    if (token) {
      Haptics.selectionAsync().catch(() => {});
      openPicker(token);
      return;
    }
    scannedRef.current = true;
    RNAlert.alert(t("scan.notOursTitle"), t("scan.notOursBody"), [{ text: "OK", onPress: reset }]);
  };

  const changeShareLocation = (value: boolean) => {
    setShareLocation(value);
    AsyncStorage.setItem(SHARE_LOCATION_KEY, value ? "true" : "false").catch(() => {});
  };

  const handleSelect = async (type: AlertType) => {
    if (!scannedToken || sending) return;
    setSending(true);
    try {
      const where = shareLocation ? await approximatePosition() : null;
      const alert = await createAlert(scannedToken, type, where?.latitude, where?.longitude);
      Haptics.notificationAsync(
        alert.delivery === "failed" ? Haptics.NotificationFeedbackType.Warning : Haptics.NotificationFeedbackType.Success
      ).catch(() => {});
      setDelivery(alert.delivery ?? "pending");
      setSentType(type);
      setPickerVisible(false);
      setSuccessVisible(true);
    } catch (error: any) {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error).catch(() => {});
      setPickerVisible(false);
      RNAlert.alert(t("scan.failed"), error?.message ?? t("common.tryAgain"));
      reset();
    } finally {
      setSending(false);
    }
  };

  const closePicker = () => {
    if (sending) return;
    setPickerVisible(false);
    reset();
  };

  const closeSuccess = () => {
    setSuccessVisible(false);
    router.replace({ pathname: "/", params: { tab: "sent" } });
  };

  if (!permission) {
    return <SafeAreaView className="flex-1 bg-background" />;
  }

  if (!permission.granted) {
    return (
      <SafeAreaView className="flex-1 bg-background items-center justify-center px-6">
        <View className="w-20 h-20 rounded-full bg-warning/20 items-center justify-center mb-6">
          <Camera size={36} color={COLORS.warning} strokeWidth={1.5} />
        </View>
        <Text className="text-foreground text-2xl font-bold mb-4 text-center" style={FONT.bold}>
          {t("scan.cameraTitle")}
        </Text>
        <Text className="text-muted text-center text-base mb-8">{t("scan.cameraBody")}</Text>
        <View className="w-full mb-3">
          {permission.canAskAgain ? (
            <Button label={t("scan.cameraGrant")} onPress={requestPermission} />
          ) : (
            <Button label={t("scan.cameraSettings")} onPress={() => Linking.openSettings()} />
          )}
        </View>
        <Pressable onPress={() => router.back()} className="py-3" accessibilityRole="button">
          <Text className="text-muted text-base">{t("scan.back")}</Text>
        </Pressable>
      </SafeAreaView>
    );
  }

  return (
    <View className="flex-1 bg-black">
      <CameraView
        style={{ flex: 1 }}
        facing="back"
        barcodeScannerSettings={{ barcodeTypes: ["qr"] }}
        onBarcodeScanned={pickerVisible || successVisible ? undefined : handleBarCodeScanned}
      />

      <View style={{ position: "absolute", top: 0, left: 0, right: 0, bottom: 0 }} pointerEvents="box-none">
        <SafeAreaView className="flex-1" pointerEvents="box-none">
          <View className="flex-row items-center justify-between px-4 py-4">
            <View className="flex-1 mr-3">
              <Text className="text-white text-xl font-bold" style={FONT.bold}>
                {t("scan.title")}
              </Text>
              <Text className="text-white/70 text-xs" style={FONT.mono}>
                {t("scan.hint")}
              </Text>
            </View>
            <Pressable
              onPress={() => router.back()}
              accessibilityRole="button"
              accessibilityLabel={t("scan.back")}
              className="w-11 h-11 rounded-full bg-black/50 items-center justify-center"
            >
              <X size={20} color="#ffffff" />
            </Pressable>
          </View>

          <View className="flex-1 items-center justify-center" pointerEvents="none">
            <View className="w-64 h-64 border-2 border-info rounded-2xl" />
            <Text className="text-white/80 text-sm mt-4 text-center">{t("scan.frame")}</Text>
          </View>

          <View className="px-6 pb-8" pointerEvents="none">
            <View className="bg-black/60 rounded-xl p-4">
              <Text className="text-white/90 text-sm text-center">{t("scan.privacy")}</Text>
            </View>
          </View>
        </SafeAreaView>
      </View>

      <AlertTypeSelectorModal
        visible={pickerVisible}
        onClose={closePicker}
        onSelectType={handleSelect}
        shareLocation={shareLocation}
        onShareLocationChange={changeShareLocation}
        sending={sending}
      />
      <BroadcastSuccessModal visible={successVisible} onClose={closeSuccess} alertType={sentType} delivery={delivery} />
    </View>
  );
}
