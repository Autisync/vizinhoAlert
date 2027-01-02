// Polyfill for crypto.getRandomValues (must be first import)
import "react-native-get-random-values";

import { Stack, useRouter } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { useEffect, useState } from "react";
import { View } from "react-native";
import { useFonts } from "expo-font";
import { SpaceGrotesk_400Regular } from "@expo-google-fonts/space-grotesk/400Regular";
import { SpaceGrotesk_700Bold } from "@expo-google-fonts/space-grotesk/700Bold";
import { IBMPlexMono_400Regular } from "@expo-google-fonts/ibm-plex-mono/400Regular";
import "react-native-reanimated";
import "../global.css";

import { configureNotifications } from "@/lib/pushNotifications";
import { loadLocale, useT } from "@/lib/i18n";
import { COLORS } from "@/components/ui";
import { DialogHost } from "@/components/DialogHost";
import { InstallGate } from "@/components/InstallGate";

SplashScreen.preventAutoHideAsync();

const header = {
  headerShown: true,
  headerStyle: { backgroundColor: COLORS.background },
  headerTintColor: COLORS.foreground,
  headerTitleStyle: { fontFamily: "SpaceGrotesk_700Bold" },
  headerShadowVisible: false,
} as const;

/** Home sits under every screen, so one opened straight from a link still has a way back. */
export const unstable_settings = { initialRouteName: "index" };

export default function RootLayout() {
  const t = useT();
  const router = useRouter();
  const [fontsLoaded] = useFonts({ SpaceGrotesk_400Regular, SpaceGrotesk_700Bold, IBMPlexMono_400Regular });
  const [localeReady, setLocaleReady] = useState(false);

  useEffect(() => {
    loadLocale().finally(() => setLocaleReady(true));
  }, []);

  const ready = fontsLoaded && localeReady;

  useEffect(() => {
    if (ready) SplashScreen.hideAsync();
  }, [ready]);

  // Notification handler, Android channel, and "tap a notification -> open it".
  useEffect(() => {
    let removeListener = () => {};
    configureNotifications((alertId, kind) => {
      if (kind === "status") router.navigate({ pathname: "/", params: { tab: "sent" } });
      else router.navigate({ pathname: "/", params: alertId ? { alert: alertId, tab: "received" } : { tab: "received" } });
    })
      .then((remove) => (removeListener = remove))
      .catch((error) => console.warn("[VizinhoAlert] Notification setup failed:", error));
    return () => removeListener();
  }, [router]);

  if (!ready) return null;

  return (
    <View className="web:w-full web:max-w-xl web:self-center" style={{ flex: 1, backgroundColor: COLORS.background }}>
      <StatusBar style="light" />
      <InstallGate>
        <Stack screenOptions={{ contentStyle: { backgroundColor: COLORS.background } }}>
          <Stack.Screen name="index" options={{ headerShown: false }} />
          <Stack.Screen name="scan" options={{ headerShown: false, presentation: "fullScreenModal" }} />
          <Stack.Screen name="vehicles" options={{ ...header, title: t("vehicles.title") }} />
          <Stack.Screen name="settings" options={{ ...header, title: t("settings.title") }} />
          <Stack.Screen name="vehicle/[token]" options={{ headerShown: false }} />
        </Stack>
      </InstallGate>
      <DialogHost />
    </View>
  );
}
