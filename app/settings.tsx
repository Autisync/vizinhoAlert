import React, { useState, useCallback } from "react";
import { View, Text, ScrollView, Pressable, ActivityIndicator, Linking, Alert as RNAlert } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useFocusEffect, useRouter } from "expo-router";
import Constants from "expo-constants";
import { Shield, Trash2, Info, Car, BellOff } from "lucide-react-native";

import { deleteMyData, getOrCreateDeviceId } from "@/lib/api";
import { notificationsBlocked } from "@/lib/pushNotifications";
import { ALERT_EXPIRY_DAYS } from "@/types/alerts";

const APP_VERSION = Constants.expoConfig?.version ?? "1.0.0";

export default function SettingsScreen() {
  const router = useRouter();
  const [deviceId, setDeviceId] = useState<string>("");
  const [pushBlocked, setPushBlocked] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const loadSettings = useCallback(async () => {
    const id = await getOrCreateDeviceId();
    setDeviceId(id);
    setPushBlocked(await notificationsBlocked());
  }, []);

  const confirmDelete = () => {
    RNAlert.alert(
      "Delete all my data?",
      "This removes your vehicles, their QR stickers, your alerts and this phone's anonymous ID from VizinhoAlert. Stickers already on your cars stop working. This can't be undone.",
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Delete everything",
          style: "destructive",
          onPress: async () => {
            setDeleting(true);
            try {
              await deleteMyData();
              RNAlert.alert("Data deleted", "Everything linked to this phone has been removed.");
              router.replace("/");
            } catch (error: any) {
              RNAlert.alert("Couldn't delete your data", error?.message ?? "Please try again.");
            } finally {
              setDeleting(false);
            }
          },
        },
      ]
    );
  };

  useFocusEffect(
    useCallback(() => {
      loadSettings();
    }, [loadSettings])
  );

  return (
    <SafeAreaView className="flex-1 bg-background" edges={["bottom"]}>
      <ScrollView className="flex-1 px-4 pt-6">
        {/* Privacy Info */}
        <View className="mb-8">
          <Text
            className="text-foreground text-lg font-semibold mb-4"
            style={{ fontFamily: "SpaceGrotesk_700Bold" }}
          >
            Privacy & Data
          </Text>

          <View className="bg-border/30 rounded-xl p-5">
            <View className="flex-row items-start mb-5">
              <Shield size={20} color="#00d4ff" />
              <View className="flex-1 ml-3">
                <Text className="text-foreground text-sm font-medium mb-1">
                  Anonymous Device ID
                </Text>
                <Text
                  className="text-muted text-xs"
                  style={{ fontFamily: "IBMPlexMono_400Regular" }}
                >
                  {deviceId.substring(0, 8)}...{deviceId.substring(deviceId.length - 4)}
                </Text>
              </View>
            </View>

            <View className="flex-row items-start mb-5">
              <Car size={20} color="#00d4ff" />
              <View className="flex-1 ml-3">
                <Text className="text-foreground text-sm font-medium mb-1">
                  Vehicle IDs Are Hashed
                </Text>
                <Text className="text-muted text-sm">
                  Your license plate is never stored - only a one-way hash
                </Text>
              </View>
            </View>

            <View className="flex-row items-start mb-5">
              <Trash2 size={20} color="#00d4ff" />
              <View className="flex-1 ml-3">
                <Text className="text-foreground text-sm font-medium mb-1">
                  Auto-Delete Policy
                </Text>
                <Text className="text-muted text-sm">
                  Alerts are automatically deleted after {ALERT_EXPIRY_DAYS} days
                </Text>
              </View>
            </View>

            <View className="flex-row items-start">
              <Info size={20} color="#00d4ff" />
              <View className="flex-1 ml-3">
                <Text className="text-foreground text-sm font-medium mb-1">
                  No Personal Data Collected
                </Text>
                <Text className="text-muted text-sm">
                  No names, emails, or phone numbers are stored
                </Text>
              </View>
            </View>
          </View>
        </View>

        {pushBlocked ? (
          <Pressable
            onPress={() => Linking.openSettings()}
            className="bg-warning/15 border border-warning/40 rounded-xl p-4 mb-8 flex-row items-start"
          >
            <BellOff size={20} color="#ff9500" />
            <View className="flex-1 ml-3">
              <Text className="text-foreground text-sm font-medium mb-1">Notifications are off</Text>
              <Text className="text-muted text-sm">
                You won't hear about alerts on your vehicles. Tap to turn them on in your phone's settings.
              </Text>
            </View>
          </Pressable>
        ) : null}

        {/* Your data */}
        <View className="mb-8">
          <Text
            className="text-foreground text-lg font-semibold mb-4"
            style={{ fontFamily: "SpaceGrotesk_700Bold" }}
          >
            Your Data
          </Text>
          <Pressable
            onPress={confirmDelete}
            disabled={deleting}
            accessibilityRole="button"
            className="bg-urgent/15 border border-urgent/40 rounded-xl p-4 flex-row items-center"
          >
            {deleting ? <ActivityIndicator color="#ff3b30" /> : <Trash2 size={20} color="#ff3b30" />}
            <View className="flex-1 ml-3">
              <Text className="text-foreground text-sm font-medium">Delete all my data</Text>
              <Text className="text-muted text-xs mt-1">Vehicles, stickers, alerts and this phone's ID</Text>
            </View>
          </Pressable>
        </View>

        {/* About */}
        <View className="mb-8">
          <Text
            className="text-foreground text-lg font-semibold mb-4"
            style={{ fontFamily: "SpaceGrotesk_700Bold" }}
          >
            About
          </Text>

          <View className="bg-border/30 rounded-xl p-5">
            <Text
              className="text-foreground text-xl font-bold mb-2"
              style={{ fontFamily: "SpaceGrotesk_700Bold" }}
            >
              VizinhoAlert
            </Text>
            <Text className="text-muted text-sm mb-4">
              Privacy-first car alert system. Get notified when neighbors spot something with your vehicle.
            </Text>

            <View className="border-t border-border pt-4">
              <Text
                className="text-muted text-xs text-center"
                style={{ fontFamily: "IBMPlexMono_400Regular" }}
              >
                GDPR compliant • EU-hosted infrastructure
              </Text>
              <Text
                className="text-muted text-xs text-center mt-1"
                style={{ fontFamily: "IBMPlexMono_400Regular" }}
              >
                Version {APP_VERSION}
              </Text>
            </View>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
