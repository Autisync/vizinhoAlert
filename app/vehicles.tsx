import React, { useCallback, useRef, useState } from "react";
import {
  View,
  Text,
  FlatList,
  RefreshControl,
  Pressable,
  Modal,
  Image,
  KeyboardAvoidingView,
  Platform,
  Alert as RNAlert,
  Share,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useFocusEffect } from "expo-router";
import { BadgeCheck, Car, KeyRound, Pencil, Plus, QrCode, RectangleEllipsis, Trash2, Users, X } from "lucide-react-native";
import * as FileSystem from "expo-file-system/legacy";
import * as Sharing from "expo-sharing";

import { Vehicle, VehicleQR } from "@/types/alerts";
import {
  createVehicleCode,
  deleteVehicle,
  fetchMyVehicles,
  fetchVehicleQR,
  redeemCode,
  registerVehicle,
  setPlate,
  stopSharing,
  updateVehicle,
} from "@/lib/api";
import { formatCode, isCompleteCode, isPlausiblePlate } from "@/lib/code";
import { formatDate } from "@/lib/format";
import { Banner, Button, COLORS, EmptyState, Field, FONT, SkeletonList } from "@/components/ui";
import { t as translate, useT } from "@/lib/i18n";

// One sheet walks through every step: iOS can drop a modal that opens while another closes.
type Step = "add" | "redeem" | "code" | "qr" | "edit" | "plate";

function Sheet({ visible, title, onClose, children }: { visible: boolean; title: string; onClose: () => void; children: React.ReactNode }) {
  return (
    <Modal visible={visible} animationType="slide" transparent onRequestClose={onClose}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} className="flex-1 bg-black/60 justify-end">
        <View className="bg-background rounded-t-3xl pt-6 pb-10 px-6">
          <View className="flex-row items-center justify-between mb-6">
            <Text className="text-foreground text-2xl font-bold" style={FONT.bold}>
              {title}
            </Text>
            <Pressable
              onPress={onClose}
              accessibilityRole="button"
              accessibilityLabel={translate("common.cancel")}
              className="w-10 h-10 items-center justify-center rounded-full bg-border"
            >
              <X size={20} color={COLORS.foreground} />
            </Pressable>
          </View>
          {children}
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

function TextLink({ label, onPress }: { label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button" className="py-4 items-center">
      <Text className="text-info text-sm text-center">{label}</Text>
    </Pressable>
  );
}

export default function VehiclesScreen() {
  const t = useT();
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [visible, setVisible] = useState(false);
  const [step, setStep] = useState<Step>("add"); // stays drawn while the sheet slides away
  const [busy, setBusy] = useState(false);

  // Add and edit share these
  const [selected, setSelected] = useState<Vehicle | null>(null);
  const [nickname, setNickname] = useState("");
  const [note, setNote] = useState("");

  // A code typed by the user
  const [typedCode, setTypedCode] = useState("");
  const [codeErr, setCodeErr] = useState<string | null>(null);

  // A code made for the user: shown once. `next` is the step that follows it.
  const [made, setMade] = useState<{ kind: "recovery" | "share"; code: string; next?: "qr" | "edit" } | null>(null);
  const [cardBusyId, setCardBusyId] = useState<string | null>(null);

  const [plate, setPlateText] = useState("");

  const [qr, setQr] = useState<VehicleQR | null>(null);
  const qrFor = useRef<string | null>(null); // the vehicle whose sticker is on screen
  const [sharing, setSharing] = useState(false);

  const nameOf = (v: Vehicle | null) => v?.nickname || t("common.vehicle");
  const show = (next: Step) => {
    setStep(next);
    setVisible(true);
  };
  const replace = (v: Vehicle) => setVehicles((prev) => prev.map((x) => (x.id === v.id ? v : x)));

  const load = useCallback(async () => {
    try {
      setVehicles(await fetchMyVehicles());
      setLoadError(null);
    } catch (error: any) {
      setLoadError(error?.message ?? translate("vehicles.loadFailed"));
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load])
  );

  const onRefresh = async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  };

  const openAdd = () => {
    setNickname("");
    setNote("");
    show("add");
  };

  const openRedeem = () => {
    setTypedCode("");
    setCodeErr(null);
    show("redeem");
  };

  const openEdit = (v: Vehicle) => {
    setSelected(v);
    setNickname(v.nickname ?? "");
    setNote(v.driver_note ?? "");
    show("edit");
  };

  const openQr = async (v: Vehicle) => {
    setSelected(v);
    setQr(null);
    qrFor.current = v.id;
    show("qr");
    try {
      const loaded = await fetchVehicleQR(v.id);
      if (qrFor.current === v.id) setQr(loaded);
    } catch {
      if (qrFor.current !== v.id) return;
      setVisible(false);
      RNAlert.alert(t("vehicles.qrFailed"));
    }
  };

  const openNext = (v: Vehicle, next?: "qr" | "edit") => {
    if (next === "qr") openQr(v);
    else if (next === "edit") openEdit(v);
    else setVisible(false);
  };

  const makeCode = async (v: Vehicle, kind: "recovery" | "share", next?: "qr" | "edit") => {
    setCardBusyId(v.id);
    try {
      const code = await createVehicleCode(v.id, kind);
      const updated = kind === "recovery" ? { ...v, has_recovery_code: true } : v;
      replace(updated);
      setSelected(updated);
      setMade({ kind, code, next });
      show("code");
    } catch (error: any) {
      // A new vehicle still gets its sticker; its card keeps asking to save a code.
      if (next) openNext(v, next);
      else {
        RNAlert.alert(
          t(kind === "recovery" ? "vehicles.recoveryFailed" : "vehicles.shareCarFailed"),
          error?.message ?? t("common.tryAgain")
        );
      }
    } finally {
      setCardBusyId(null);
    }
  };

  const add = async () => {
    setBusy(true);
    try {
      const created = await registerVehicle(nickname.trim() || undefined, note.trim() || undefined);
      setVehicles((prev) => [...prev, created]);
      await makeCode(created, "recovery", "qr");
    } catch (error: any) {
      RNAlert.alert(t("vehicles.registerFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setBusy(false);
    }
  };

  const redeem = async () => {
    setBusy(true);
    try {
      const result = await redeemCode(typedCode);
      if (!result) {
        setCodeErr(t("vehicles.codeWrong"));
        return;
      }
      const { kind, vehicle } = result;
      setVehicles((prev) => [...prev.filter((v) => v.id !== vehicle.id), vehicle]);
      // A newly activated sticker still needs a recovery code and a name.
      if (kind === "activated" && !vehicle.has_recovery_code) await makeCode(vehicle, "recovery", "edit");
      else setVisible(false);
    } catch (error: any) {
      RNAlert.alert(t("vehicles.codeFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setBusy(false);
    }
  };

  const onRecoveryPress = (v: Vehicle) => {
    if (!v.has_recovery_code) {
      makeCode(v, "recovery");
      return;
    }
    RNAlert.alert(t("vehicles.recoveryReplaceTitle"), t("vehicles.recoveryReplaceBody"), [
      { text: t("common.cancel"), style: "cancel" },
      { text: t("vehicles.recoveryNew"), onPress: () => makeCode(v, "recovery") },
    ]);
  };

  const sendCode = () => {
    if (!made) return;
    const text = made.kind === "recovery" ? "vehicles.recoveryShareText" : "vehicles.shareCarText";
    Share.share({ message: t(text, { name: nameOf(selected), code: made.code }) }).catch(() => {});
  };

  const confirmStopSharing = (v: Vehicle) => {
    RNAlert.alert(t("vehicles.stopSharingTitle"), t("vehicles.stopSharingBody"), [
      { text: t("common.cancel"), style: "cancel" },
      {
        text: t("vehicles.stopSharingAction"),
        style: "destructive",
        onPress: async () => {
          try {
            await stopSharing(v.id);
            replace({ ...v, shared_with: 0 });
          } catch (error: any) {
            RNAlert.alert(t("vehicles.stopSharingFailed"), error?.message ?? t("common.tryAgain"));
          }
        },
      },
    ]);
  };

  const onPlatePress = (v: Vehicle) => {
    if (!v.has_plate) {
      setSelected(v);
      setPlateText("");
      show("plate");
      return;
    }
    RNAlert.alert(t("vehicles.plateRemoveTitle"), t("vehicles.plateRemoveBody"), [
      { text: t("common.cancel"), style: "cancel" },
      { text: t("vehicles.leave"), style: "destructive", onPress: () => savePlate(v, null) },
    ]);
  };

  const savePlate = async (v: Vehicle, value: string | null) => {
    setBusy(true);
    try {
      replace(await setPlate(v.id, value));
      setVisible(false);
    } catch (error: any) {
      RNAlert.alert(t("vehicles.saveFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setBusy(false);
    }
  };

  const saveEdit = async () => {
    if (!selected) return;
    setBusy(true);
    try {
      replace(await updateVehicle(selected.id, { nickname: nickname.trim(), driver_note: note.trim() }));
      setVisible(false);
    } catch (error: any) {
      RNAlert.alert(t("vehicles.saveFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setBusy(false);
    }
  };

  // Leaving the code early (X) still goes on to the sticker or the name.
  const close = () => {
    if (step === "code" && selected) openNext(selected, made?.next);
    else setVisible(false);
  };

  // Save the sticker PNG and open the share sheet (print, AirDrop, email, save to Photos/Files).
  const shareQr = async () => {
    if (!qr || sharing) return;
    setSharing(true);
    try {
      if (!(await Sharing.isAvailableAsync())) {
        RNAlert.alert(t("vehicles.shareUnavailable"), t("vehicles.shareUnavailableBody"));
        return;
      }
      const base64 = qr.qr_code_data.replace(/^data:image\/png;base64,/, "");
      const name = (selected?.nickname || "vehicle").replace(/[^A-Za-z0-9_-]+/g, "-").toLowerCase();
      const uri = `${FileSystem.cacheDirectory}vizinhoalert-${name}.png`;
      await FileSystem.writeAsStringAsync(uri, base64, { encoding: FileSystem.EncodingType.Base64 });
      await Sharing.shareAsync(uri, { mimeType: "image/png", dialogTitle: "VizinhoAlert", UTI: "public.png" });
    } catch (error: any) {
      RNAlert.alert(t("vehicles.shareFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setSharing(false);
    }
  };

  const confirmDelete = (v: Vehicle) => {
    const member = v.role === "member";
    RNAlert.alert(t(member ? "vehicles.leaveTitle" : "vehicles.deleteTitle"), t(member ? "vehicles.leaveBody" : "vehicles.deleteBody"), [
      { text: t("common.cancel"), style: "cancel" },
      {
        text: t(member ? "vehicles.leave" : "common.delete"),
        style: "destructive",
        onPress: async () => {
          try {
            await deleteVehicle(v.id);
            setVehicles((prev) => prev.filter((x) => x.id !== v.id));
          } catch {
            RNAlert.alert(t("vehicles.deleteFailed"));
          }
        },
      },
    ]);
  };

  const title = {
    add: t("vehicles.addTitle"),
    redeem: t("vehicles.codeTitle"),
    code: made?.kind === "share" ? t("vehicles.shareCarTitle", { name: nameOf(selected) }) : t("vehicles.recoveryTitle"),
    qr: nameOf(selected),
    edit: t("vehicles.editTitle"),
    plate: t("vehicles.plateAdd"),
  }[step];

  const nameAndNote = (
    <>
      <Field
        label={t("vehicles.nickname")}
        value={nickname}
        onChangeText={setNickname}
        placeholder={t("vehicles.nicknamePlaceholder")}
        maxLength={50}
      />
      <Field
        label={t("vehicles.note")}
        value={note}
        onChangeText={setNote}
        placeholder={t("vehicles.notePlaceholder")}
        maxLength={80}
        help={t("vehicles.noteHelp")}
      />
    </>
  );

  const renderVehicle = ({ item: v }: { item: Vehicle }) => (
    <View className="bg-card border border-border rounded-xl p-4 mb-4">
      <View className="flex-row items-center">
        <View className="w-12 h-12 rounded-lg bg-info/15 items-center justify-center mr-4">
          <Car size={24} color={COLORS.info} />
        </View>
        <View className="flex-1">
          <Text className="text-foreground text-lg font-semibold" style={FONT.bold}>
            {v.nickname || t("common.vehicle")}
          </Text>
          <Text className="text-muted text-xs" style={FONT.mono}>
            {t("vehicles.added", { date: formatDate(v.created_at) })}
          </Text>
          {v.is_verified ? (
            <View className="flex-row items-center mt-1">
              <BadgeCheck size={14} color={COLORS.ok} />
              <Text className="text-ok text-xs ml-1">{t("vehicles.verified")}</Text>
            </View>
          ) : null}
          {v.role === "member" ? (
            <View className="flex-row items-center mt-1">
              <Users size={14} color={COLORS.muted} />
              <Text className="text-muted text-xs ml-1">{t("vehicles.sharedByOther")}</Text>
            </View>
          ) : null}
        </View>
      </View>
      {v.driver_note ? (
        <View className="mt-3 border-l-2 border-info pl-3">
          <Text className="text-muted text-sm">{v.driver_note}</Text>
        </View>
      ) : null}
      <View className="flex-row gap-2 mt-4">
        <View className="flex-1">
          <Button label="QR" icon={QrCode} compact onPress={() => openQr(v)} />
        </View>
        <View className="flex-1">
          <Button label={t("vehicles.edit")} icon={Pencil} compact variant="secondary" onPress={() => openEdit(v)} />
        </View>
        <Pressable
          onPress={() => confirmDelete(v)}
          accessibilityRole="button"
          accessibilityLabel={t(v.role === "member" ? "vehicles.leave" : "common.delete")}
          className="w-11 rounded-xl bg-urgent/15 items-center justify-center"
        >
          <Trash2 size={18} color={COLORS.urgent} />
        </Pressable>
      </View>
      {v.role === "member" ? null : (
        <View className="mt-3 gap-2">
          {v.has_recovery_code ? null : <Text className="text-warning text-xs">{t("vehicles.recoveryWarning")}</Text>}
          <Button
            label={t(v.has_recovery_code ? "vehicles.recoveryNew" : "vehicles.recoverySave")}
            icon={KeyRound}
            compact
            variant="secondary"
            disabled={cardBusyId !== null}
            onPress={() => onRecoveryPress(v)}
          />
          <Button
            label={t("vehicles.shareCar")}
            icon={Users}
            compact
            variant="secondary"
            disabled={cardBusyId !== null}
            onPress={() => makeCode(v, "share")}
          />
          {v.is_verified ? (
            <Button
              label={t(v.has_plate ? "vehicles.plateRemove" : "vehicles.plateAdd")}
              icon={RectangleEllipsis}
              compact
              variant="secondary"
              onPress={() => onPlatePress(v)}
            />
          ) : null}
          {v.shared_with ? (
            <TextLink label={t("vehicles.stopSharing", { n: v.shared_with })} onPress={() => confirmStopSharing(v)} />
          ) : null}
        </View>
      )}
    </View>
  );

  return (
    <SafeAreaView className="flex-1 bg-background" edges={["bottom"]}>
      <FlatList
        data={loading ? [] : vehicles}
        keyExtractor={(v) => v.id}
        renderItem={renderVehicle}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={COLORS.info} />}
        contentContainerStyle={{ padding: 16, paddingBottom: 112 }}
        ListHeaderComponent={
          <View>
            {loadError ? <Banner tone="error" title={loadError} body={t("home.tapRetry")} onPress={onRefresh} /> : null}
            {loading ? <SkeletonList rows={2} height={140} /> : null}
          </View>
        }
        ListEmptyComponent={
          loading || loadError ? null : (
            <View>
              <EmptyState
                icon={Car}
                title={t("vehicles.emptyTitle")}
                body={t("vehicles.emptyBody")}
                action={{ label: t("vehicles.add"), onPress: openAdd }}
              />
              <TextLink label={t("vehicles.codeLink")} onPress={openRedeem} />
            </View>
          )
        }
      />

      {vehicles.length > 0 ? (
        <View className="absolute bottom-6 left-4 right-4">
          <Button label={t("vehicles.add")} icon={Plus} onPress={openAdd} />
        </View>
      ) : null}

      <Sheet visible={visible} title={title} onClose={close}>
        {step === "add" ? (
          <>
            {nameAndNote}
            <Button label={t(busy ? "vehicles.registering" : "vehicles.register")} onPress={add} busy={busy} />
            <TextLink label={t("vehicles.codeLink")} onPress={openRedeem} />
          </>
        ) : null}
        {step === "redeem" ? (
          <>
            <Text className="text-muted text-sm mb-4">{t("vehicles.codeBody")}</Text>
            <Field
              label={t("vehicles.code")}
              value={typedCode}
              onChangeText={(text) => {
                setTypedCode(formatCode(text));
                setCodeErr(null);
              }}
              placeholder="XXXX-XXXX-XXXX"
              autoCapitalize="characters"
              autoCorrect={false}
              error={codeErr}
            />
            <Button label={t("vehicles.codeAction")} onPress={redeem} busy={busy} disabled={!isCompleteCode(typedCode)} />
          </>
        ) : null}
        {step === "code" && made ? (
          <>
            <Text className="text-muted text-sm mb-4">
              {t(made.kind === "recovery" ? "vehicles.recoveryBody" : "vehicles.shareCarBody", { name: nameOf(selected) })}
            </Text>
            <View className="bg-card rounded-lg p-4 mb-4">
              <Text selectable className="text-foreground text-xl text-center" style={FONT.mono}>
                {made.code}
              </Text>
            </View>
            <View className="mb-3">
              <Button label={t(made.kind === "recovery" ? "vehicles.recoveryShare" : "vehicles.shareCarSend")} onPress={sendCode} />
            </View>
            <Button
              label={t(made.kind === "recovery" ? "vehicles.recoverySaved" : "common.done")}
              variant="secondary"
              onPress={close}
            />
          </>
        ) : null}
        {step === "qr" ? (
          <View className="items-center">
            {qr ? (
              <Image source={{ uri: qr.qr_code_data }} style={{ width: 240, height: 318, borderRadius: 8 }} resizeMode="contain" accessibilityLabel="QR" />
            ) : (
              <View className="rounded-xl bg-card" style={{ width: 240, height: 318 }} />
            )}
            <Text className="text-muted text-sm text-center mt-4">{t("vehicles.qrHelp")}</Text>
            <View className="w-full mt-4">
              <Button label={t(sharing ? "vehicles.preparing" : "vehicles.share")} onPress={shareQr} busy={sharing} disabled={!qr} />
            </View>
          </View>
        ) : null}
        {step === "plate" && selected ? (
          <>
            <Text className="text-muted text-sm mb-4">{t("vehicles.plateBody")}</Text>
            <Field
              label={t("vehicles.plate")}
              value={plate}
              onChangeText={(text) => setPlateText(text.toUpperCase())}
              placeholder="AA-00-AA"
              autoCapitalize="characters"
              autoCorrect={false}
              maxLength={14}
            />
            <Button label={t("common.save")} onPress={() => savePlate(selected, plate)} busy={busy} disabled={!isPlausiblePlate(plate)} />
          </>
        ) : null}
        {step === "edit" ? (
          <>
            {nameAndNote}
            <Button label={t("common.save")} onPress={saveEdit} busy={busy} />
          </>
        ) : null}
      </Sheet>
    </SafeAreaView>
  );
}
