// Polyfill for crypto.getRandomValues (must be first import)
import "react-native-get-random-values";

import { Stack, useRouter } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { useEffect } from "react";
import { View } from "react-native";
import {
  useFonts,
  SpaceGrotesk_400Regular,
  SpaceGrotesk_700Bold,
} from "@expo-google-fonts/space-grotesk";
import { IBMPlexMono_400Regular } from "@expo-google-fonts/ibm-plex-mono";
import "react-native-reanimated";
import "../global.css";

import { configureNotifications } from "@/lib/pushNotifications";

SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const [fontsLoaded] = useFonts({
    SpaceGrotesk_400Regular,
    SpaceGrotesk_700Bold,
    IBMPlexMono_400Regular,
  });

  const router = useRouter();

  useEffect(() => {
    if (fontsLoaded) {
      SplashScreen.hideAsync();
    }
  }, [fontsLoaded]);

  // Notification handler, Android channel, and "tap a notification -> open that alert".
  useEffect(() => {
    let removeListener = () => {};
    configureNotifications((alertId) => {
      router.navigate({ pathname: "/", params: alertId ? { alert: alertId } : {} });
    })
      .then((remove) => (removeListener = remove))
      .catch((error) => console.warn("[VizinhoAlert] Notification setup failed:", error));
    return () => removeListener();
  }, [router]);

  if (!fontsLoaded) {
    return null;
  }

  return (
    <View style={{ flex: 1, backgroundColor: "#1a1d23" }}>
      <StatusBar style="light" />
      <Stack
        screenOptions={{
          contentStyle: { backgroundColor: "#1a1d23" },
        }}
      >
        <Stack.Screen name="index" options={{ headerShown: false }} />
        <Stack.Screen
          name="scan"
          options={{
            headerShown: false,
            presentation: "fullScreenModal",
          }}
        />
        <Stack.Screen
          name="vehicles"
          options={{
            headerShown: true,
            title: "My Vehicles",
            headerStyle: { backgroundColor: "#1a1d23" },
            headerTintColor: "#f4f1ea",
            headerTitleStyle: { fontFamily: "SpaceGrotesk_700Bold" },
          }}
        />
        <Stack.Screen
          name="settings"
          options={{
            headerShown: true,
            title: "Settings",
            headerStyle: { backgroundColor: "#1a1d23" },
            headerTintColor: "#f4f1ea",
            headerTitleStyle: { fontFamily: "SpaceGrotesk_700Bold" },
          }}
        />
      </Stack>
    </View>
  );
}
