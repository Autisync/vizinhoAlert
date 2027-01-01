/**
 * App wording in Portuguese (Portugal) and English.
 * The phone's language decides by default; Settings can override it.
 * Server-side wording (push messages, web scan page) lives in backend/app/core/i18n.py.
 */
import { useSyncExternalStore } from "react";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { getLocales } from "expo-localization";

export type Locale = "pt" | "en";

const en = {
  "common.cancel": "Cancel",
  "common.delete": "Delete",
  "common.done": "Done",
  "common.retry": "Try again",
  "common.save": "Save",
  "common.loading": "Loading…",
  "common.vehicle": "Vehicle",
  "common.tryAgain": "Please try again.",

  "alert.lights_on": "Lights on",
  "alert.window_open": "Window open",
  "alert.alarm_triggered": "Alarm going off",
  "alert.parking_issue": "Parking issue",
  "alert.damage_spotted": "Damage spotted",
  "alert.towing_risk": "Towing risk",
  "alert.obstruction": "Blocking the way",
  "alert.general": "General alert",

  "status.acknowledged": "On my way",
  "status.resolved": "Sorted",
  "status.flagged": "Reported",
  "status.expired": "Expired",
  "status.waiting": "Waiting for the owner",
  "status.notNotified": "Owner not notified",

  "home.subtitle": "Alerts about your vehicles",
  "home.tabReceived": "Received",
  "home.tabSent": "Sent",
  "home.scan": "Scan QR",
  "home.vehicles": "Vehicles",
  "home.loadError": "Couldn't reach VizinhoAlert.",
  "home.tapRetry": "Tap to try again",
  "home.emptyTitle": "No alerts yet",
  "home.emptyBody": "When a neighbour scans the sticker on your car, the alert shows up here.",
  "home.emptyCta": "Register a vehicle",
  "home.sentEmptyTitle": "You haven't sent any alerts",
  "home.sentEmptyBody": "Spot a problem with a car that has a VizinhoAlert sticker? Scan it and pick what you saw.",
  "home.sentTo": "To {name}",
  "home.sentToUnknown": "To a vehicle",
  "home.notificationsOff": "Notifications are off, so you won't hear about alerts. Tap to turn them on.",

  "card.onMyWay": "On my way",
  "card.sorted": "Sorted",
  "card.report": "Report",
  "card.updateFailed": "Couldn't update the alert",
  "card.reportTitle": "Report this alert?",
  "card.reportBody": "Use this if the alert was false or felt like harassment. The sender isn't told; senders who are reported repeatedly are blocked from sending alerts.",
  "time.justNow": "Just now",
  "time.minutes": "{n} min ago",
  "time.hours": "{n} h ago",
  "time.days": "{n} d ago",
  "time.left": "{n} d left",

  "scan.title": "Scan a vehicle QR",
  "scan.hint": "Point the camera at the car's sticker",
  "scan.frame": "Fit the code inside the frame",
  "scan.privacy": "The owner is alerted. Nobody sees your name or number.",
  "scan.cameraTitle": "Camera access needed",
  "scan.cameraBody": "VizinhoAlert needs the camera to read vehicle stickers.",
  "scan.cameraGrant": "Allow camera",
  "scan.cameraSettings": "Open settings",
  "scan.back": "Go back",
  "scan.notOursTitle": "Not a VizinhoAlert sticker",
  "scan.notOursBody": "This QR code isn't from a VizinhoAlert vehicle sticker.",
  "scan.failed": "Couldn't send the alert",
  "scan.pickTitle": "What did you see?",
  "scan.pickBody": "We'll try to notify the owner straight away.",
  "scan.shareLocation": "Include my approximate location",
  "scan.sending": "Sending…",
  "scan.sentTitle": "Alert sent",
  "scan.sentBody": "We sent a notification to the owner's phone. You'll hear back when they answer.",
  "scan.pendingTitle": "Alert saved",
  "scan.pendingBody": "We're trying to notify the owner. Check the Sent tab for updates.",
  "scan.failedTitle": "Owner not notified",
  "scan.failedBody": "Your alert is saved, but we couldn't send a notification to the owner's phone. They'll only see it when they open the app. If it's urgent, try to find them another way.",
  "scan.sentType": "Alert",

  "vehicles.title": "My vehicles",
  "vehicles.loadFailed": "Couldn't load your vehicles.",
  "vehicles.emptyTitle": "No vehicles yet",
  "vehicles.emptyBody": "Register your car to get a QR sticker. Neighbours scan it to tell you when something's wrong.",
  "vehicles.add": "Add vehicle",
  "vehicles.addTitle": "Add a vehicle",
  "vehicles.plate": "Number plate",
  "vehicles.plateHelp": "UK, Portugal, Ireland, Spain, France, Germany, Italy and most EU formats. Only a one-way hash of your plate is stored.",
  "vehicles.plateInvalid": "Enter a valid UK or European number plate",
  "vehicles.plateEmpty": "Enter a number plate",
  "vehicles.plateShort": "The plate is too short",
  "vehicles.plateLong": "The plate is too long",
  "vehicles.nickname": "Nickname (optional)",
  "vehicles.nicknamePlaceholder": "e.g. Blue Clio",
  "vehicles.register": "Register vehicle",
  "vehicles.registering": "Registering…",
  "vehicles.registerFailed": "Couldn't register the vehicle",
  "vehicles.added": "Added {date}",
  "vehicles.qrHelp": "Print this sticker and put it inside the windscreen, readable from outside. Anyone can scan it with their phone camera, no app needed.",
  "vehicles.share": "Share or print sticker",
  "vehicles.preparing": "Preparing…",
  "vehicles.shareUnavailable": "Sharing isn't available",
  "vehicles.shareUnavailableBody": "Take a screenshot of the QR code to print it.",
  "vehicles.shareFailed": "Couldn't share the sticker",
  "vehicles.qrFailed": "Couldn't load the QR code.",
  "vehicles.deleteTitle": "Delete this vehicle?",
  "vehicles.deleteBody": "Its sticker stops working and its alerts are deleted.",
  "vehicles.deleteFailed": "Couldn't delete the vehicle.",
  "vehicles.note": "Note for people who scan",
  "vehicles.notePlaceholder": "e.g. Back in 10 min",
  "vehicles.noteHelp": "Shown when someone scans your sticker. Leave empty to hide it.",
  "vehicles.edit": "Edit",
  "vehicles.editTitle": "Edit vehicle",
  "vehicles.saveFailed": "Couldn't save the changes.",
  "vehicles.recoverySave": "Save recovery code",
  "vehicles.recoveryNew": "New recovery code",
  "vehicles.recoveryWarning": "Without a recovery code you can't move this vehicle to a new phone.",
  "vehicles.recoveryTitle": "Recovery code",
  "vehicles.recoveryBody": "Save this code somewhere other than this phone. You'll need it with your plate to move {name} to a new phone. Anyone with both can take over the vehicle, so keep it private. We can't show it again.",
  "vehicles.recoveryShare": "Save or send code",
  "vehicles.recoveryShareText": "VizinhoAlert recovery code for {name}: {code}",
  "vehicles.recoverySaved": "I've saved it",
  "vehicles.recoveryReplaceTitle": "Make a new recovery code?",
  "vehicles.recoveryReplaceBody": "The code you saved before stops working.",
  "vehicles.recoveryFailed": "Couldn't create a recovery code",
  "vehicles.recoverLink": "Changed phone? Use a recovery code",
  "vehicles.recoverTitle": "Move to this phone",
  "vehicles.recoverBody": "Enter the plate and its recovery code. Your sticker keeps working, and alerts come to this phone instead of the old one.",
  "vehicles.recoverTaken": "This plate is already registered on another phone. If it's yours, enter its recovery code.",
  "vehicles.recoverAction": "Move vehicle",
  "vehicles.recoverMismatch": "The plate and recovery code don't match.",
  "vehicles.recoverFailed": "Couldn't move the vehicle",

  "settings.title": "Settings",
  "settings.language": "Language",
  "settings.languageAuto": "Automatic",
  "settings.privacy": "Privacy and data",
  "settings.deviceId": "Anonymous phone ID",
  "settings.hashedTitle": "Plates are hashed",
  "settings.hashedBody": "Your number plate is never stored, only a one-way hash.",
  "settings.autoDeleteTitle": "Auto-delete",
  "settings.autoDeleteBody": "Alerts are deleted after {days} days.",
  "settings.noDataTitle": "No personal data",
  "settings.noDataBody": "No names, emails or phone numbers are stored.",
  "settings.notificationsOff": "Notifications are off",
  "settings.notificationsOffBody": "You won't hear about alerts on your vehicles. Tap to turn them on in your phone's settings.",
  "settings.yourData": "Your data",
  "settings.delete": "Delete all my data",
  "settings.deleteSub": "Vehicles, stickers, alerts and this phone's ID",
  "settings.deleteTitle": "Delete all my data?",
  "settings.deleteBody": "This removes your vehicles, their QR stickers, your alerts and this phone's anonymous ID from VizinhoAlert. Stickers already on your cars stop working. This can't be undone.",
  "settings.deleteConfirm": "Delete everything",
  "settings.deleted": "Data deleted",
  "settings.deletedBody": "Everything linked to this phone has been removed.",
  "settings.deleteFailed": "Couldn't delete your data",
  "settings.about": "About",
  "settings.aboutBody": "Privacy-first car alerts. Get told when neighbours spot something wrong with your vehicle.",
  "settings.footer": "GDPR compliant · EU-hosted",
  "settings.version": "Version {v}",
};

type Key = keyof typeof en;

const pt: Record<Key, string> = {
  "common.cancel": "Cancelar",
  "common.delete": "Apagar",
  "common.done": "Concluído",
  "common.retry": "Tentar outra vez",
  "common.save": "Guardar",
  "common.loading": "A carregar…",
  "common.vehicle": "Veículo",
  "common.tryAgain": "Tente outra vez.",

  "alert.lights_on": "Luzes acesas",
  "alert.window_open": "Janela aberta",
  "alert.alarm_triggered": "Alarme a tocar",
  "alert.parking_issue": "Problema de estacionamento",
  "alert.damage_spotted": "Dano visível",
  "alert.towing_risk": "Risco de reboque",
  "alert.obstruction": "A bloquear passagem",
  "alert.general": "Aviso geral",

  "status.acknowledged": "A caminho",
  "status.resolved": "Resolvido",
  "status.flagged": "Denunciado",
  "status.expired": "Expirado",
  "status.waiting": "À espera do dono",
  "status.notNotified": "Dono não notificado",

  "home.subtitle": "Avisos sobre os seus veículos",
  "home.tabReceived": "Recebidos",
  "home.tabSent": "Enviados",
  "home.scan": "Ler QR",
  "home.vehicles": "Veículos",
  "home.loadError": "Não foi possível ligar ao VizinhoAlert.",
  "home.tapRetry": "Toque para tentar outra vez",
  "home.emptyTitle": "Ainda sem avisos",
  "home.emptyBody": "Quando um vizinho ler o autocolante do seu carro, o aviso aparece aqui.",
  "home.emptyCta": "Registar um veículo",
  "home.sentEmptyTitle": "Ainda não enviou avisos",
  "home.sentEmptyBody": "Viu um problema num carro com autocolante VizinhoAlert? Leia o código e escolha o que viu.",
  "home.sentTo": "Para {name}",
  "home.sentToUnknown": "Para um veículo",
  "home.notificationsOff": "As notificações estão desligadas e não vai saber dos avisos. Toque para as ligar.",

  "card.onMyWay": "Vou a caminho",
  "card.sorted": "Resolvido",
  "card.report": "Denunciar",
  "card.updateFailed": "Não foi possível atualizar o aviso",
  "card.reportTitle": "Denunciar este aviso?",
  "card.reportBody": "Use isto se o aviso era falso ou pareceu assédio. Quem enviou não é informado; quem é denunciado várias vezes fica impedido de enviar avisos.",
  "time.justNow": "Agora mesmo",
  "time.minutes": "há {n} min",
  "time.hours": "há {n} h",
  "time.days": "há {n} d",
  "time.left": "faltam {n} d",

  "scan.title": "Ler o QR de um veículo",
  "scan.hint": "Aponte a câmara para o autocolante do carro",
  "scan.frame": "Coloque o código dentro da moldura",
  "scan.privacy": "O dono é avisado. Ninguém vê o seu nome ou número.",
  "scan.cameraTitle": "É preciso acesso à câmara",
  "scan.cameraBody": "O VizinhoAlert precisa da câmara para ler os autocolantes dos veículos.",
  "scan.cameraGrant": "Permitir câmara",
  "scan.cameraSettings": "Abrir definições",
  "scan.back": "Voltar",
  "scan.notOursTitle": "Não é um autocolante VizinhoAlert",
  "scan.notOursBody": "Este código QR não é de um autocolante de veículo VizinhoAlert.",
  "scan.failed": "Não foi possível enviar o aviso",
  "scan.pickTitle": "O que viu?",
  "scan.pickBody": "Vamos tentar notificar o dono de imediato.",
  "scan.shareLocation": "Incluir a minha localização aproximada",
  "scan.sending": "A enviar…",
  "scan.sentTitle": "Aviso enviado",
  "scan.sentBody": "Enviámos uma notificação para o telemóvel do dono. Será avisado quando ele responder.",
  "scan.pendingTitle": "Aviso registado",
  "scan.pendingBody": "Estamos a tentar notificar o dono. Veja o estado no separador Enviados.",
  "scan.failedTitle": "Dono não notificado",
  "scan.failedBody": "O seu aviso ficou registado, mas não conseguimos enviar uma notificação para o telemóvel do dono. Ele só o verá quando abrir a app. Se for urgente, tente encontrá-lo de outra forma.",
  "scan.sentType": "Aviso",

  "vehicles.title": "Os meus veículos",
  "vehicles.loadFailed": "Não foi possível carregar os seus veículos.",
  "vehicles.emptyTitle": "Ainda sem veículos",
  "vehicles.emptyBody": "Registe o seu carro para receber um autocolante QR. Os vizinhos leem-no para o avisar quando algo não está bem.",
  "vehicles.add": "Adicionar veículo",
  "vehicles.addTitle": "Adicionar um veículo",
  "vehicles.plate": "Matrícula",
  "vehicles.plateHelp": "Portugal, Reino Unido, Irlanda, Espanha, França, Alemanha, Itália e a maioria dos formatos da UE. Só guardamos um código cifrado da matrícula.",
  "vehicles.plateInvalid": "Introduza uma matrícula europeia válida",
  "vehicles.plateEmpty": "Introduza a matrícula",
  "vehicles.plateShort": "A matrícula é demasiado curta",
  "vehicles.plateLong": "A matrícula é demasiado longa",
  "vehicles.nickname": "Nome (opcional)",
  "vehicles.nicknamePlaceholder": "ex.: Clio azul",
  "vehicles.register": "Registar veículo",
  "vehicles.registering": "A registar…",
  "vehicles.registerFailed": "Não foi possível registar o veículo",
  "vehicles.added": "Adicionado a {date}",
  "vehicles.qrHelp": "Imprima este autocolante e cole-o por dentro do para-brisas, legível de fora. Qualquer pessoa o lê com a câmara do telemóvel, sem app.",
  "vehicles.share": "Partilhar ou imprimir",
  "vehicles.preparing": "A preparar…",
  "vehicles.shareUnavailable": "Partilha indisponível",
  "vehicles.shareUnavailableBody": "Tire uma captura de ecrã do código QR para o imprimir.",
  "vehicles.shareFailed": "Não foi possível partilhar o autocolante",
  "vehicles.qrFailed": "Não foi possível carregar o código QR.",
  "vehicles.deleteTitle": "Apagar este veículo?",
  "vehicles.deleteBody": "O autocolante deixa de funcionar e os avisos são apagados.",
  "vehicles.deleteFailed": "Não foi possível apagar o veículo.",
  "vehicles.note": "Nota para quem lê o código",
  "vehicles.notePlaceholder": "ex.: Volto em 10 min",
  "vehicles.noteHelp": "Aparece a quem ler o seu autocolante. Deixe vazio para esconder.",
  "vehicles.edit": "Editar",
  "vehicles.editTitle": "Editar veículo",
  "vehicles.saveFailed": "Não foi possível guardar as alterações.",
  "vehicles.recoverySave": "Guardar código de recuperação",
  "vehicles.recoveryNew": "Novo código de recuperação",
  "vehicles.recoveryWarning": "Sem um código de recuperação, não pode passar este veículo para um telemóvel novo.",
  "vehicles.recoveryTitle": "Código de recuperação",
  "vehicles.recoveryBody": "Guarde este código fora deste telemóvel. Vai precisar dele e da matrícula para passar {name} para um telemóvel novo. Quem tiver os dois pode ficar com o veículo, por isso não o partilhe. Não o podemos mostrar outra vez.",
  "vehicles.recoveryShare": "Guardar ou enviar código",
  "vehicles.recoveryShareText": "Código de recuperação VizinhoAlert de {name}: {code}",
  "vehicles.recoverySaved": "Já guardei",
  "vehicles.recoveryReplaceTitle": "Criar um novo código de recuperação?",
  "vehicles.recoveryReplaceBody": "O código que guardou antes deixa de funcionar.",
  "vehicles.recoveryFailed": "Não foi possível criar um código de recuperação",
  "vehicles.recoverLink": "Mudou de telemóvel? Use um código de recuperação",
  "vehicles.recoverTitle": "Passar para este telemóvel",
  "vehicles.recoverBody": "Introduza a matrícula e o código de recuperação. O autocolante continua a funcionar e os avisos passam a chegar a este telemóvel em vez do antigo.",
  "vehicles.recoverTaken": "Esta matrícula já está registada noutro telemóvel. Se for sua, introduza o código de recuperação.",
  "vehicles.recoverAction": "Passar veículo",
  "vehicles.recoverMismatch": "A matrícula e o código de recuperação não correspondem.",
  "vehicles.recoverFailed": "Não foi possível passar o veículo",

  "settings.title": "Definições",
  "settings.language": "Idioma",
  "settings.languageAuto": "Automático",
  "settings.privacy": "Privacidade e dados",
  "settings.deviceId": "ID anónimo do telemóvel",
  "settings.hashedTitle": "Matrículas cifradas",
  "settings.hashedBody": "A sua matrícula nunca é guardada, só um código cifrado.",
  "settings.autoDeleteTitle": "Apagado automático",
  "settings.autoDeleteBody": "Os avisos são apagados ao fim de {days} dias.",
  "settings.noDataTitle": "Sem dados pessoais",
  "settings.noDataBody": "Não guardamos nomes, emails nem números de telefone.",
  "settings.notificationsOff": "As notificações estão desligadas",
  "settings.notificationsOffBody": "Não vai saber dos avisos sobre os seus veículos. Toque para as ligar nas definições do telemóvel.",
  "settings.yourData": "Os seus dados",
  "settings.delete": "Apagar todos os meus dados",
  "settings.deleteSub": "Veículos, autocolantes, avisos e o ID deste telemóvel",
  "settings.deleteTitle": "Apagar todos os seus dados?",
  "settings.deleteBody": "Isto remove do VizinhoAlert os seus veículos, os autocolantes QR, os avisos e o ID anónimo deste telemóvel. Os autocolantes já colados deixam de funcionar. Não é possível desfazer.",
  "settings.deleteConfirm": "Apagar tudo",
  "settings.deleted": "Dados apagados",
  "settings.deletedBody": "Tudo o que estava ligado a este telemóvel foi removido.",
  "settings.deleteFailed": "Não foi possível apagar os seus dados",
  "settings.about": "Sobre",
  "settings.aboutBody": "Avisos de carro com privacidade em primeiro lugar. Saiba quando um vizinho vê algo errado com o seu veículo.",
  "settings.footer": "Conforme o RGPD · Alojado na UE",
  "settings.version": "Versão {v}",
};

const DICTS: Record<Locale, Record<Key, string>> = { en, pt };
const OVERRIDE_KEY = "@vizinhoalert:locale";

function deviceLocale(): Locale {
  try {
    const code = getLocales()[0]?.languageCode?.toLowerCase();
    return code === "pt" ? "pt" : "en";
  } catch {
    return "en";
  }
}

let override: Locale | null = null;
let current: Locale = deviceLocale();
const listeners = new Set<() => void>();

/** Load the saved choice (call once at start-up, before the first screen). */
export async function loadLocale(): Promise<Locale> {
  try {
    const saved = await AsyncStorage.getItem(OVERRIDE_KEY);
    if (saved === "pt" || saved === "en") {
      override = saved;
      current = saved;
    }
  } catch {
    // keep the phone's language
  }
  return current;
}

export function getLocale(): Locale {
  return current;
}

export function getLocaleOverride(): Locale | null {
  return override;
}

/** null = follow the phone's language. */
export async function setLocale(choice: Locale | null): Promise<void> {
  override = choice;
  current = choice ?? deviceLocale();
  try {
    if (choice) await AsyncStorage.setItem(OVERRIDE_KEY, choice);
    else await AsyncStorage.removeItem(OVERRIDE_KEY);
  } catch {
    // the choice still applies for this session
  }
  listeners.forEach((l) => l());
}

export function t(key: Key, vars?: Record<string, string | number>): string {
  let text = DICTS[current][key] ?? en[key] ?? key;
  if (vars) {
    for (const [name, value] of Object.entries(vars)) {
      text = text.replace(`{${name}}`, String(value));
    }
  }
  return text;
}

/** Re-render on language change; returns the translate function. */
export function useT(): typeof t {
  useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => current,
    () => current // static web render
  );
  return t;
}

export type I18nKey = Key;
