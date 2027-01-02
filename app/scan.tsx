import React, { useCallback, useEffect, useRef, useState } from "react";
import { View, Text, Pressable, Linking, Platform, ScrollView } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useLocalSearchParams, useRouter } from "expo-router";
import * as Location from "expo-location";
import * as Haptics from "expo-haptics";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { X, Camera } from "@/components/icons";

import { AlertType } from "@/lib/constants/alertTypes";
import { alertByPlate, createAlert, findByCode } from "@/lib/api";
import { SHORT_CODE_LENGTH, isPlausiblePlate, normalizeCode } from "@/lib/code";
import type { AlertDelivery } from "@/types/alerts";
import { extractQrToken } from "@/lib/qrToken";
import { AlertTypeSelectorModal } from "@/components/AlertTypeSelectorModal";
import { BroadcastSuccessModal } from "@/components/BroadcastSuccessModal";
import { QrCamera, useCameraPermissions } from "@/components/QrCamera";
import { Button, COLORS, Field, FONT } from "@/components/ui";
import { showDialog } from "@/lib/dialog";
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
  const [delivery, setDelivery] = useState<AlertDelivery | "plate">("pending");
  const [sending, setSending] = useState(false);
  const [shareLocation, setShareLocation] = useState(false);
  // Typing the sticker's short code, or a plate, instead of scanning
  const [manual, setManual] = useState(false);
  const [code, setCode] = useState("");
  const [codeErr, setCodeErr] = useState<string | null>(null);
  const [finding, setFinding] = useState(false);
  const [plate, setPlateText] = useState("");
  const [byPlate, setByPlate] = useState(false);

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

  // Opened straight from a link or a reload: there is nothing to go back to.
  const goBack = () => (router.canGoBack() ? router.back() : router.replace("/"));

  const reset = () => {
    scannedRef.current = false;
    setScannedToken(null);
    setByPlate(false);
  };

  const findCode = async () => {
    setFinding(true);
    try {
      const token = await findByCode(code);
      if (token) openPicker(token);
      else setCodeErr(t("scan.codeWrong"));
    } catch (error: any) {
      showDialog(t("scan.codeFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setFinding(false);
    }
  };

  const reportPlate = () => {
    setByPlate(true);
    setPickerVisible(true);
  };

  const handleBarCodeScanned = (data: string) => {
    if (scannedRef.current) return; // the camera fires many times per second
    const token = extractQrToken(data);
    if (token) {
      Haptics.selectionAsync().catch(() => {});
      openPicker(token);
      return;
    }
    scannedRef.current = true;
    showDialog(t("scan.notOursTitle"), t("scan.notOursBody"), [{ text: "OK", onPress: reset }]);
  };

  const changeShareLocation = (value: boolean) => {
    setShareLocation(value);
    AsyncStorage.setItem(SHARE_LOCATION_KEY, value ? "true" : "false").catch(() => {});
  };

  const handleSelect = async (type: AlertType) => {
    if (sending || !(byPlate || scannedToken)) return;
    setSending(true);
    try {
      if (byPlate) {
        await alertByPlate(plate, type);
        setDelivery("plate");
        setSentType(type);
        setPickerVisible(false);
        setSuccessVisible(true);
        return;
      }
      if (!scannedToken) return;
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
      showDialog(t("scan.failed"), error?.message ?? t("common.tryAgain"));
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
    // A plate alert isn't listed under Sent: that would show the plate is registered.
    if (delivery === "plate") router.replace("/");
    else router.replace({ pathname: "/", params: { tab: "sent" } });
  };

  const modals = (
    <>
      <AlertTypeSelectorModal
        visible={pickerVisible}
        onClose={closePicker}
        onSelectType={handleSelect}
        shareLocation={shareLocation}
        onShareLocationChange={byPlate ? undefined : changeShareLocation}
        sending={sending}
      />
      <BroadcastSuccessModal visible={successVisible} onClose={closeSuccess} alertType={sentType} delivery={delivery} />
    </>
  );

  if (manual) {
    return (
      <SafeAreaView className="flex-1 bg-background">
        <ScrollView contentContainerStyle={{ padding: 24 }} keyboardShouldPersistTaps="handled" automaticallyAdjustKeyboardInsets>
          <View className="flex-row items-center justify-between mb-6">
            <Text className="text-foreground text-2xl font-bold flex-1" style={FONT.bold}>
              {t("scan.manual")}
            </Text>
            <Pressable
              onPress={() => setManual(false)}
              accessibilityRole="button"
              accessibilityLabel={t("scan.back")}
              className="w-11 h-11 rounded-full bg-border items-center justify-center"
            >
              <X size={20} color={COLORS.foreground} />
            </Pressable>
          </View>
          <Field
            label={t("scan.code")}
            help={t("scan.codeHelp")}
            error={codeErr}
            value={code}
            onChangeText={(text) => {
              setCode(text.toUpperCase());
              setCodeErr(null);
            }}
            placeholder="K7M 4QX"
            autoCapitalize="characters"
            autoCorrect={false}
            maxLength={9}
          />
          <Button
            label={t("vehicles.codeAction")}
            onPress={findCode}
            busy={finding}
            disabled={normalizeCode(code).length !== SHORT_CODE_LENGTH}
          />
          <View className="h-10" />
          <Field
            label={t("vehicles.plate")}
            help={t("scan.plateHelp")}
            value={plate}
            onChangeText={(text) => setPlateText(text.toUpperCase())}
            placeholder="AA-00-AA"
            autoCapitalize="characters"
            autoCorrect={false}
            maxLength={14}
          />
          <Button label={t("scan.plateAction")} variant="secondary" onPress={reportPlate} disabled={!isPlausiblePlate(plate)} />
        </ScrollView>
        {modals}
      </SafeAreaView>
    );
  }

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
          {Platform.OS === "web" && !permission.canAskAgain ? (
            <Button label={t("scan.manual")} onPress={() => setManual(true)} />
          ) : permission.canAskAgain ? (
            <Button label={t("scan.cameraGrant")} onPress={requestPermission} />
          ) : (
            <Button label={t("scan.cameraSettings")} onPress={() => Linking.openSettings()} />
          )}
        </View>
        {Platform.OS === "web" && !permission.canAskAgain ? null : (
          <Pressable onPress={() => setManual(true)} className="py-3" accessibilityRole="button">
            <Text className="text-info text-base">{t("scan.manual")}</Text>
          </Pressable>
        )}
        <Pressable onPress={goBack} className="py-3" accessibilityRole="button">
          <Text className="text-muted text-base">{t("scan.back")}</Text>
        </Pressable>
      </SafeAreaView>
    );
  }

  return (
    <View className="flex-1 bg-black">
      <QrCamera onScan={pickerVisible || successVisible ? undefined : handleBarCodeScanned} />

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
              onPress={goBack}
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

          <View className="px-6 pb-8" pointerEvents="box-none">
            <Pressable
              onPress={() => setManual(true)}
              accessibilityRole="button"
              className="bg-black/60 rounded-xl p-4 mb-3 items-center"
            >
              <Text className="text-info text-base">{t("scan.manual")}</Text>
            </Pressable>
            <View className="bg-black/60 rounded-xl p-4" pointerEvents="none">
              <Text className="text-white/90 text-sm text-center">{t("scan.privacy")}</Text>
            </View>
          </View>
        </SafeAreaView>
      </View>

      {modals}
    </View>
  );
}
