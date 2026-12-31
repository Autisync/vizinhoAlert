import React, { useCallback, useEffect, useRef, useState } from "react";
import { View, Text, FlatList, RefreshControl, Pressable, Linking } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useFocusEffect, useLocalSearchParams, useRouter } from "expo-router";
import { Bell, Car, QrCode, Send, Settings } from "lucide-react-native";

import { Alert, SentAlert } from "@/types/alerts";
import { ensureAuthenticated, fetchMyAlerts, fetchSentAlerts } from "@/lib/api";
import { notificationsBlocked, onAlertReceived, setupPushNotifications } from "@/lib/pushNotifications";
import { AlertCard } from "@/components/AlertCard";
import { SentAlertRow } from "@/components/SentAlertRow";
import { Banner, Button, COLORS, EmptyState, FONT, SegmentedControl, SkeletonList } from "@/components/ui";
import { useT } from "@/lib/i18n";

type Tab = "received" | "sent";

export default function HomeScreen() {
  const t = useT();
  const router = useRouter();
  const { alert: highlightedAlertId, tab: tabParam } = useLocalSearchParams<{ alert?: string; tab?: Tab }>();
  const [tab, setTab] = useState<Tab>(tabParam === "sent" ? "sent" : "received");
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [sent, setSent] = useState<SentAlert[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [pushOff, setPushOff] = useState(false);
  const pushSetupDone = useRef(false);

  useEffect(() => {
    if (tabParam === "sent" || tabParam === "received") setTab(tabParam);
  }, [tabParam]);

  const load = useCallback(async () => {
    try {
      await ensureAuthenticated();
      if (!pushSetupDone.current) {
        // Once per launch: permission prompt (first time) and token upload, in the background.
        pushSetupDone.current = true;
        setupPushNotifications().then(() => notificationsBlocked().then(setPushOff));
      }
      // Both lists in parallel: one round trip of waiting instead of two.
      const [received, mine] = await Promise.all([fetchMyAlerts(), fetchSentAlerts().catch(() => null)]);
      setAlerts(received);
      if (mine) setSent(mine);
      setLoadError(null);
    } catch (error: any) {
      setLoadError(error?.message ?? t("home.loadError"));
    } finally {
      setLoading(false);
    }
  }, [t]);

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }, [load]);

  // Reload when the inbox comes back into view (after scanning, settings, a tapped notification).
  useFocusEffect(
    useCallback(() => {
      load();
    }, [load, highlightedAlertId])
  );

  // A push arrived while the app is open: a new alert, or an owner answering ours.
  useEffect(() => {
    let unsubscribe = () => {};
    onAlertReceived(() => load()).then((fn) => (unsubscribe = fn));
    return () => unsubscribe();
  }, [load]);

  const updateAlert = useCallback((updated: Alert) => {
    setAlerts((current) => current.map((a) => (a.id === updated.id ? updated : a)));
  }, []);

  const header = (
    <View>
      {pushOff ? (
        <Banner tone="warning" title={t("home.notificationsOff")} onPress={() => Linking.openSettings()} />
      ) : null}
      {loadError ? <Banner tone="error" title={loadError} body={t("home.tapRetry")} onPress={onRefresh} /> : null}
      <View className="mb-4">
        <SegmentedControl
          value={tab}
          onChange={setTab}
          options={[
            { value: "received", label: t("home.tabReceived") },
            { value: "sent", label: t("home.tabSent") },
          ]}
        />
      </View>
      {loading ? <SkeletonList /> : null}
    </View>
  );

  const emptyReceived =
    loading || loadError ? null : (
      <EmptyState
        icon={Bell}
        title={t("home.emptyTitle")}
        body={t("home.emptyBody")}
        action={{ label: t("home.emptyCta"), onPress: () => router.push("/vehicles") }}
      />
    );
  const emptySent =
    loading || loadError ? null : (
      <EmptyState icon={Send} title={t("home.sentEmptyTitle")} body={t("home.sentEmptyBody")} />
    );

  const refresh = <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={COLORS.info} />;

  return (
    <SafeAreaView className="flex-1 bg-background">
      <View className="flex-row items-center justify-between px-4 py-4 border-b border-border">
        <View>
          <Text className="text-foreground text-2xl font-bold" style={FONT.bold}>
            VizinhoAlert
          </Text>
          <Text className="text-muted text-xs" style={FONT.mono}>
            {t("home.subtitle")}
          </Text>
        </View>
        <Pressable
          onPress={() => router.push("/settings")}
          accessibilityRole="button"
          accessibilityLabel={t("settings.title")}
          className="w-11 h-11 rounded-full bg-border items-center justify-center"
        >
          <Settings size={20} color={COLORS.foreground} />
        </Pressable>
      </View>

      {tab === "received" ? (
        <FlatList
          data={loading ? [] : alerts}
          keyExtractor={(a) => a.id}
          renderItem={({ item }) => (
            <AlertCard alert={item} onChange={updateAlert} highlighted={item.id === highlightedAlertId} />
          )}
          ListHeaderComponent={header}
          ListEmptyComponent={emptyReceived}
          refreshControl={refresh}
          contentContainerStyle={{ padding: 16, paddingBottom: 112 }}
          initialNumToRender={8}
          windowSize={7}
          removeClippedSubviews
        />
      ) : (
        <FlatList
          data={loading ? [] : sent}
          keyExtractor={(a) => a.id}
          renderItem={({ item }) => <SentAlertRow alert={item} />}
          ListHeaderComponent={header}
          ListEmptyComponent={emptySent}
          refreshControl={refresh}
          contentContainerStyle={{ padding: 16, paddingBottom: 112 }}
          initialNumToRender={10}
          windowSize={7}
          removeClippedSubviews
        />
      )}

      <View className="absolute bottom-6 left-4 right-4 flex-row gap-3">
        <View className="flex-1">
          <Button label={t("home.scan")} icon={QrCode} onPress={() => router.push("/scan")} />
        </View>
        <View className="flex-1">
          <Button label={t("home.vehicles")} icon={Car} variant="secondary" onPress={() => router.push("/vehicles")} />
        </View>
      </View>
    </SafeAreaView>
  );
}
