import React, { useCallback, useRef, useState } from "react";
import {
  View,
  Text,
  FlatList,
  RefreshControl,
  Pressable,
  TextInput,
  Modal,
  Image,
  KeyboardAvoidingView,
  Platform,
  Alert as RNAlert,
  Share,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useFocusEffect } from "expo-router";
import { Car, KeyRound, Pencil, Plus, QrCode, Trash2, X } from "lucide-react-native";
import * as FileSystem from "expo-file-system/legacy";
import * as Sharing from "expo-sharing";

import { Vehicle, VehicleQR } from "@/types/alerts";
import {
  createRecoveryCode,
  deleteVehicle,
  fetchMyVehicles,
  fetchVehicleQR,
  recoverVehicle,
  registerVehicle,
  updateVehicle,
} from "@/lib/api";
import { formatRecoveryCode, isCompleteRecoveryCode } from "@/lib/recoveryCode";
import { isValidLicensePlate, normalizeLicensePlate } from "@/lib/licensePlate";
import { formatDate } from "@/lib/format";
import { Banner, Button, COLORS, EmptyState, FONT, SkeletonList } from "@/components/ui";
import { t as translate, useT } from "@/lib/i18n";

const MAX_PLATE = 11;

function plateError(plate: string): string | null {
  const normalized = normalizeLicensePlate(plate);
  if (!normalized) return translate("vehicles.plateEmpty");
  if (normalized.length < 4) return translate("vehicles.plateShort");
  if (normalized.length > MAX_PLATE) return translate("vehicles.plateLong");
  return isValidLicensePlate(normalized) ? null : translate("vehicles.plateInvalid");
}

function Field({
  label,
  help,
  error,
  ...input
}: React.ComponentProps<typeof TextInput> & { label: string; help?: string; error?: string | null }) {
  return (
    <View className="mb-4">
      <Text className="text-foreground text-sm font-medium mb-2">{label}</Text>
      <TextInput
        placeholderTextColor={COLORS.muted}
        className={`bg-card rounded-lg px-4 py-3 text-foreground text-base ${error ? "border border-urgent" : ""}`}
        accessibilityLabel={label}
        {...input}
      />
      {error ? (
        <Text className="text-urgent text-xs mt-2">{error}</Text>
      ) : help ? (
        <Text className="text-muted text-xs mt-2">{help}</Text>
      ) : null}
    </View>
  );
}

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

function RecoverLink({ label, onPress }: { label: string; onPress: () => void }) {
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

  // Add
  const [addVisible, setAddVisible] = useState(false);
  const [plate, setPlate] = useState("");
  const [nickname, setNickname] = useState("");
  const [note, setNote] = useState("");
  const [plateErr, setPlateErr] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Edit
  const [editing, setEditing] = useState<Vehicle | null>(null);
  const [editNickname, setEditNickname] = useState("");
  const [editNote, setEditNote] = useState("");
  const [saving, setSaving] = useState(false);

  // Recovery code: shown once after it is made
  const [recovery, setRecovery] = useState<{ vehicle: Vehicle; code: string; thenQr: boolean } | null>(null);
  const [recoveryBusyId, setRecoveryBusyId] = useState<string | null>(null);

  // Move a vehicle here from another phone
  const [recoverVisible, setRecoverVisible] = useState(false);
  const [recoverTaken, setRecoverTaken] = useState(false);
  const [recoverCode, setRecoverCode] = useState("");
  const [recoverErr, setRecoverErr] = useState<string | null>(null);
  const [recovering, setRecovering] = useState(false);

  // QR
  const [qr, setQr] = useState<VehicleQR | null>(null);
  const [qrName, setQrName] = useState("");
  const [qrLoading, setQrLoading] = useState(false);
  const [qrVisible, setQrVisible] = useState(false);
  const [sharing, setSharing] = useState(false);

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

  const onPlateChange = (text: string) => {
    const upper = text.toUpperCase();
    setPlate(upper);
    // Only judge the plate once it could be complete, so typing isn't shouted at.
    setPlateErr(normalizeLicensePlate(upper).length >= 4 ? plateError(upper) : null);
  };

  const closeAdd = () => {
    setAddVisible(false);
    setPlate("");
    setNickname("");
    setNote("");
    setPlateErr(null);
  };

  const add = async () => {
    const err = plateError(plate);
    if (err) {
      setPlateErr(err);
      return;
    }
    setSubmitting(true);
    try {
      const created = await registerVehicle(normalizeLicensePlate(plate), nickname.trim() || undefined);
      const withNote = note.trim() ? await updateVehicle(created.id, { driver_note: note.trim() }) : created;
      setVehicles((prev) => [...prev, withNote]);
      await makeRecoveryCode(withNote, true);
      closeAdd();
    } catch (error: any) {
      const message: string = error?.message ?? "";
      if (message.includes("Invalid license plate")) setPlateErr(t("vehicles.plateInvalid"));
      else if (message === "This vehicle is already registered") openRecover(true);
      else RNAlert.alert(t("vehicles.registerFailed"), message || t("common.tryAgain"));
    } finally {
      setSubmitting(false);
    }
  };

  const makeRecoveryCode = async (v: Vehicle, thenQr = false) => {
    setRecoveryBusyId(v.id);
    try {
      const code = await createRecoveryCode(v.id);
      setVehicles((prev) => prev.map((x) => (x.id === v.id ? { ...x, has_recovery_code: true } : x)));
      setRecovery({ vehicle: v, code, thenQr });
    } catch (error: any) {
      // A new vehicle still gets its sticker; its card keeps asking to save a code.
      if (thenQr) openQr(v);
      else RNAlert.alert(t("vehicles.recoveryFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setRecoveryBusyId(null);
    }
  };

  const onRecoveryPress = (v: Vehicle) => {
    if (!v.has_recovery_code) {
      makeRecoveryCode(v);
      return;
    }
    RNAlert.alert(t("vehicles.recoveryReplaceTitle"), t("vehicles.recoveryReplaceBody"), [
      { text: t("common.cancel"), style: "cancel" },
      { text: t("vehicles.recoveryNew"), onPress: () => makeRecoveryCode(v) },
    ]);
  };

  const shareRecovery = () => {
    if (!recovery) return;
    const name = recovery.vehicle.nickname || t("common.vehicle");
    Share.share({ message: t("vehicles.recoveryShareText", { name, code: recovery.code }) }).catch(() => {});
  };

  const closeRecovery = () => {
    const done = recovery;
    setRecovery(null);
    if (done?.thenQr) openQr(done.vehicle);
  };

  // Keeps the plate already typed in the add form.
  const openRecover = (taken: boolean) => {
    setAddVisible(false);
    setRecoverTaken(taken);
    setRecoverVisible(true);
  };

  const closeRecover = () => {
    setRecoverVisible(false);
    setRecoverCode("");
    setRecoverErr(null);
    closeAdd();
  };

  const recover = async () => {
    const err = plateError(plate);
    if (err) {
      setPlateErr(err);
      return;
    }
    setRecovering(true);
    try {
      const moved = await recoverVehicle(normalizeLicensePlate(plate), recoverCode);
      if (!moved) {
        setRecoverErr(t("vehicles.recoverMismatch"));
        return;
      }
      setVehicles((prev) => [...prev.filter((v) => v.id !== moved.id), moved]);
      closeRecover();
    } catch (error: any) {
      RNAlert.alert(t("vehicles.recoverFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setRecovering(false);
    }
  };

  const openEdit = (v: Vehicle) => {
    setEditing(v);
    setEditNickname(v.nickname ?? "");
    setEditNote(v.driver_note ?? "");
  };

  const saveEdit = async () => {
    if (!editing) return;
    setSaving(true);
    try {
      const updated = await updateVehicle(editing.id, { nickname: editNickname.trim(), driver_note: editNote.trim() });
      setVehicles((prev) => prev.map((v) => (v.id === updated.id ? { ...v, ...updated } : v)));
      setEditing(null);
    } catch (error: any) {
      RNAlert.alert(t("vehicles.saveFailed"), error?.message ?? t("common.tryAgain"));
    } finally {
      setSaving(false);
    }
  };

  const openQr = async (v: Vehicle) => {
    setQrName(v.nickname || t("common.vehicle"));
    setQr(null);
    setQrVisible(true);
    setQrLoading(true);
    try {
      setQr(await fetchVehicleQR(v.id));
    } catch {
      setQrVisible(false);
      RNAlert.alert(t("vehicles.qrFailed"));
    } finally {
      setQrLoading(false);
    }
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
      const name = (qrName || "vehicle").replace(/[^A-Za-z0-9_-]+/g, "-").toLowerCase();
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
    RNAlert.alert(t("vehicles.deleteTitle"), t("vehicles.deleteBody"), [
      { text: t("common.cancel"), style: "cancel" },
      {
        text: t("common.delete"),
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

  // Add, move and recovery code share one sheet: iOS can drop a modal that opens while
  // another is still closing. The last step stays drawn while the sheet slides away.
  const step = recovery ? "code" : recoverVisible ? "recover" : addVisible ? "add" : null;
  const lastStep = useRef<"add" | "recover" | "code">("add");
  if (step) lastStep.current = step;
  const shownStep = step ?? lastStep.current;
  const sheet = {
    add: { title: t("vehicles.addTitle"), close: closeAdd },
    recover: { title: t("vehicles.recoverTitle"), close: closeRecover },
    code: { title: t("vehicles.recoveryTitle"), close: closeRecovery },
  }[shownStep];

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
          accessibilityLabel={t("common.delete")}
          className="w-11 rounded-xl bg-urgent/15 items-center justify-center"
        >
          <Trash2 size={18} color={COLORS.urgent} />
        </Pressable>
      </View>
      <View className="mt-3">
        {v.has_recovery_code ? null : <Text className="text-warning text-xs mb-2">{t("vehicles.recoveryWarning")}</Text>}
        <Button
          label={t(v.has_recovery_code ? "vehicles.recoveryNew" : "vehicles.recoverySave")}
          icon={KeyRound}
          compact
          variant="secondary"
          busy={recoveryBusyId === v.id}
          disabled={recoveryBusyId !== null}
          onPress={() => onRecoveryPress(v)}
        />
      </View>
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
                action={{ label: t("vehicles.add"), onPress: () => setAddVisible(true) }}
              />
              <RecoverLink label={t("vehicles.recoverLink")} onPress={() => openRecover(false)} />
            </View>
          )
        }
      />

      {vehicles.length > 0 ? (
        <View className="absolute bottom-6 left-4 right-4">
          <Button label={t("vehicles.add")} icon={Plus} onPress={() => setAddVisible(true)} />
        </View>
      ) : null}

      <Sheet visible={step !== null} title={sheet.title} onClose={sheet.close}>
        {shownStep === "add" ? (
          <>
            <Field
              label={t("vehicles.plate")}
              value={plate}
              onChangeText={onPlateChange}
              placeholder="AA-12-BB"
              autoCapitalize="characters"
              autoCorrect={false}
              maxLength={14}
              error={plateErr}
              help={t("vehicles.plateHelp")}
            />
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
            <Button
              label={submitting ? t("vehicles.registering") : t("vehicles.register")}
              onPress={add}
              busy={submitting}
              disabled={!plate.trim() || !!plateErr}
            />
            <RecoverLink label={t("vehicles.recoverLink")} onPress={() => openRecover(false)} />
          </>
        ) : null}
        {shownStep === "recover" ? (
          <>
            <Text className="text-muted text-sm mb-4">
              {t(recoverTaken ? "vehicles.recoverTaken" : "vehicles.recoverBody")}
            </Text>
            <Field
              label={t("vehicles.plate")}
              value={plate}
              onChangeText={onPlateChange}
              placeholder="AA-12-BB"
              autoCapitalize="characters"
              autoCorrect={false}
              maxLength={14}
              error={plateErr}
            />
            <Field
              label={t("vehicles.recoveryTitle")}
              value={recoverCode}
              onChangeText={(text) => {
                setRecoverCode(formatRecoveryCode(text));
                setRecoverErr(null);
              }}
              placeholder="XXXX-XXXX-XXXX"
              autoCapitalize="characters"
              autoCorrect={false}
              error={recoverErr}
            />
            <Button
              label={t("vehicles.recoverAction")}
              onPress={recover}
              busy={recovering}
              disabled={!plate.trim() || !!plateErr || !isCompleteRecoveryCode(recoverCode)}
            />
          </>
        ) : null}
        {shownStep === "code" ? (
          <>
            <Text className="text-muted text-sm mb-4">
              {t("vehicles.recoveryBody", { name: recovery?.vehicle.nickname || t("common.vehicle") })}
            </Text>
            <View className="bg-card rounded-lg p-4 mb-4">
              <Text selectable className="text-foreground text-xl text-center" style={FONT.mono}>
                {recovery?.code}
              </Text>
            </View>
            <View className="mb-3">
              <Button label={t("vehicles.recoveryShare")} onPress={shareRecovery} />
            </View>
            <Button label={t("vehicles.recoverySaved")} variant="secondary" onPress={closeRecovery} />
          </>
        ) : null}
      </Sheet>

      <Sheet visible={!!editing} title={t("vehicles.editTitle")} onClose={() => setEditing(null)}>
        <Field
          label={t("vehicles.nickname")}
          value={editNickname}
          onChangeText={setEditNickname}
          placeholder={t("vehicles.nicknamePlaceholder")}
          maxLength={50}
        />
        <Field
          label={t("vehicles.note")}
          value={editNote}
          onChangeText={setEditNote}
          placeholder={t("vehicles.notePlaceholder")}
          maxLength={80}
          help={t("vehicles.noteHelp")}
        />
        <Button label={t("common.save")} onPress={saveEdit} busy={saving} />
      </Sheet>

      <Modal visible={qrVisible} animationType="fade" transparent onRequestClose={() => setQrVisible(false)}>
        <View className="flex-1 bg-black/80 justify-center items-center px-6">
          <View className="bg-background rounded-2xl p-6 w-full max-w-sm items-center border border-border">
            <View className="flex-row items-center justify-between w-full mb-4">
              <Text className="text-foreground text-xl font-bold flex-1" style={FONT.bold}>
                {qrName}
              </Text>
              <Pressable
                onPress={() => setQrVisible(false)}
                accessibilityRole="button"
                accessibilityLabel={t("common.done")}
                className="w-9 h-9 items-center justify-center rounded-full bg-border"
              >
                <X size={16} color={COLORS.foreground} />
              </Pressable>
            </View>
            {qrLoading || !qr ? (
              <View className="rounded-xl bg-card" style={{ width: 240, height: 318 }} />
            ) : (
              <Image source={{ uri: qr.qr_code_data }} style={{ width: 240, height: 318, borderRadius: 8 }} resizeMode="contain" accessibilityLabel="QR" />
            )}
            <Text className="text-muted text-sm text-center mt-4">{t("vehicles.qrHelp")}</Text>
            <View className="w-full mt-4">
              <Button
                label={sharing ? t("vehicles.preparing") : t("vehicles.share")}
                onPress={shareQr}
                busy={sharing}
                disabled={!qr}
              />
            </View>
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}
