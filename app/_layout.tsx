// Polyfill for crypto.getRandomValues (must be first import)
import "react-native-get-random-values";

import { Stack, useRouter } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { useEffect, useState } from "react";
import { View } from "react-native";
import { useFonts, SpaceGrotesk_400Regular, SpaceGrotesk_700Bold } from "@expo-google-fonts/space-grotesk";
import { IBMPlexMono_400Regular } from "@expo-google-fonts/ibm-plex-mono";
import "react-native-reanimated";
import "../global.css";

import { configureNotifications } from "@/lib/pushNotifications";
import { loadLocale, useT } from "@/lib/i18n";
import { COLORS } from "@/components/ui";

SplashScreen.preventAutoHideAsync();

const header = {
  headerShown: true,
  headerStyle: { backgroundColor: COLORS.background },
  headerTintColor: COLORS.foreground,
  headerTitleStyle: { fontFamily: "SpaceGrotesk_700Bold" },
  headerShadowVisible: false,
} as const;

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
    <View style={{ flex: 1, backgroundColor: COLORS.background }}>
      <StatusBar style="light" />
      <Stack screenOptions={{ contentStyle: { backgroundColor: COLORS.background } }}>
        <Stack.Screen name="index" options={{ headerShown: false }} />
        <Stack.Screen name="scan" options={{ headerShown: false, presentation: "fullScreenModal" }} />
        <Stack.Screen name="vehicles" options={{ ...header, title: t("vehicles.title") }} />
        <Stack.Screen name="settings" options={{ ...header, title: t("settings.title") }} />
        <Stack.Screen name="vehicle/[token]" options={{ headerShown: false }} />
      </Stack>
    </View>
  );
}
