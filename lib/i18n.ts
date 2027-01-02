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
  "vehicles.emptyBody": "Add your car and print its QR sticker, or activate one you were given. Neighbours scan it to tell you when something's wrong.",
  "vehicles.add": "Add vehicle",
  "vehicles.addTitle": "Add a vehicle",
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
  "vehicles.recoveryBody": "Save this code somewhere other than this phone. You'll need it to move {name} to a new phone. Anyone who has it can take over the vehicle, so keep it private. We can't show it again.",
  "vehicles.recoveryShare": "Save or send code",
  "vehicles.recoveryShareText": "VizinhoAlert recovery code for {name}: {code}",
  "vehicles.recoverySaved": "I've saved it",
  "vehicles.recoveryReplaceTitle": "Make a new recovery code?",
  "vehicles.recoveryReplaceBody": "The code you saved before stops working.",
  "vehicles.recoveryFailed": "Couldn't create a recovery code",

  "settings.title": "Settings",
  "settings.language": "Language",
  "settings.languageAuto": "Automatic",
  "settings.privacy": "Privacy and data",
  "settings.deviceId": "Anonymous phone ID",
  "settings.autoDeleteTitle": "Auto-delete",
  "settings.autoDeleteBody": "Alerts are deleted after {days} days.",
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
  "settings.version": "Version {v}",

  "scan.emailedTitle": "Owner emailed",
  "scan.emailedBody": "We couldn't notify the owner's phone, so we sent them an email. They may take longer to see it.",
  "vehicles.codeLink": "Have a code? Use it here",
  "vehicles.codeTitle": "Use a code",
  "vehicles.codeBody": "Enter the activation code that came with a printed sticker, your recovery code from another phone, or a code from someone sharing their car.",
  "vehicles.code": "Code",
  "vehicles.codeAction": "Continue",
  "vehicles.codeWrong": "That code isn't valid. Check it and try again.",
  "vehicles.codeFailed": "Couldn't use the code",
  "vehicles.verified": "Verified sticker",
  "vehicles.sharedByOther": "Shared with you",
  "vehicles.shareCar": "Share with another driver",
  "vehicles.shareCarTitle": "Share {name}",
  "vehicles.shareCarBody": "The other driver enters this code in the app, under Vehicles. They'll get this vehicle's alerts too. It works once, within 24 hours.",
  "vehicles.shareCarSend": "Send code",
  "vehicles.shareCarText": "VizinhoAlert code to share {name}: {code}",
  "vehicles.shareCarFailed": "Couldn't create a code to share",
  "vehicles.stopSharing": "Stop sharing ({n})",
  "vehicles.stopSharingTitle": "Stop sharing this vehicle?",
  "vehicles.stopSharingBody": "Only this phone will get its alerts.",
  "vehicles.stopSharingAction": "Stop sharing",
  "vehicles.stopSharingFailed": "Couldn't stop sharing",
  "vehicles.leaveTitle": "Remove this vehicle from your phone?",
  "vehicles.leaveBody": "You'll stop getting its alerts. The owner keeps the vehicle.",
  "vehicles.leave": "Remove",
  "settings.keepTitle": "What we don't ask for",
  "settings.keepBody": "Your name or phone number. The number plate is optional.",
  "settings.policy": "Read the privacy policy",
  "settings.email": "Backup email",
  "settings.emailBody": "If a notification can't reach your phone, we'll email you instead. Optional.",
  "settings.emailAddress": "Email address",
  "settings.emailSend": "Send code",
  "settings.emailCode": "Code sent to {email}",
  "settings.emailConfirm": "Confirm email",
  "settings.emailOther": "Use another address",
  "settings.emailActive": "We'll write to {email} if a notification can't be sent.",
  "settings.emailRemove": "Remove email",
  "settings.emailFailed": "Couldn't update the email",

  "card.viaPlate": "Reported by plate. The sender won't see your answer.",
  "scan.manual": "Can't scan? Type it",
  "scan.code": "Sticker code",
  "scan.codeHelp": "The six letters and numbers printed large on the sticker.",
  "scan.codeWrong": "No car has that code. Check it and try again.",
  "scan.codeFailed": "Couldn't check the code",
  "scan.plateHelp": "Only see the plate? This only works if the owner added it. For privacy, we don't tell you whether they did. The plate you type isn't stored.",
  "scan.plateAction": "Report by plate",
  "scan.plateTitle": "We've received your alert",
  "scan.plateBody": "If this plate is registered, we'll try to alert the owner. We can't tell you whether it is. If there's danger, call 112. If the car is blocking the way, contact the police.",
  "vehicles.plate": "Number plate",
  "vehicles.plateAdd": "Add number plate",
  "vehicles.plateRemove": "Remove number plate",
  "vehicles.plateBody": "Optional. Lets people who can only see your plate alert you. We keep it scrambled and never show it to anyone.",
  "vehicles.plateRemoveTitle": "Remove the plate?",
  "web.section": "This browser",
  "web.storage": "Your cars are linked to this browser. If you clear its data or switch device, you'll need the recovery code.",
  "web.install": "Install the app",
  "web.askTitle": "Turn on notifications",
  "web.askBody": "Tap here so this device tells you when someone alerts you about your car.",
  "web.blocked": "This browser blocks our notifications. Open this site's settings in the browser and allow them.",
  "web.unsupported": "This browser can't show notifications, so you'd only see alerts by opening the app. Try an up-to-date Chrome, Edge, Firefox or Safari.",
  "web.failedTitle": "Couldn't turn on notifications",
  "web.failedBody": "Check your connection and tap to try again.",
  "install.title": "Add VizinhoAlert to your home screen",
  "install.body": "On iPhone and iPad, notifications only work from the home screen. Do this before adding your car. You need iOS 16.4 or later.",
  "install.step1": "Tap the browser's share button",
  "install.step2": "Choose “Add to Home Screen”",
  "install.step3": "Open VizinhoAlert from the home screen",
  "install.justAlert": "I only want to alert someone about their car",
  "vehicles.codeCopied": "Code copied",
  "vehicles.plateRemoveBody": "People can still alert you with the sticker.",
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
  "vehicles.emptyBody": "Adicione o seu carro e imprima o autocolante QR, ou ative um que lhe tenham dado. Os vizinhos leem-no para o avisar quando algo não está bem.",
  "vehicles.add": "Adicionar veículo",
  "vehicles.addTitle": "Adicionar um veículo",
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
  "vehicles.recoveryBody": "Guarde este código fora deste telemóvel. Vai precisar dele para passar {name} para um telemóvel novo. Quem o tiver pode ficar com o veículo, por isso não o partilhe. Não o podemos mostrar outra vez.",
  "vehicles.recoveryShare": "Guardar ou enviar código",
  "vehicles.recoveryShareText": "Código de recuperação VizinhoAlert de {name}: {code}",
  "vehicles.recoverySaved": "Já guardei",
  "vehicles.recoveryReplaceTitle": "Criar um novo código de recuperação?",
  "vehicles.recoveryReplaceBody": "O código que guardou antes deixa de funcionar.",
  "vehicles.recoveryFailed": "Não foi possível criar um código de recuperação",

  "settings.title": "Definições",
  "settings.language": "Idioma",
  "settings.languageAuto": "Automático",
  "settings.privacy": "Privacidade e dados",
  "settings.deviceId": "ID anónimo do telemóvel",
  "settings.autoDeleteTitle": "Apagado automático",
  "settings.autoDeleteBody": "Os avisos são apagados ao fim de {days} dias.",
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
  "settings.version": "Versão {v}",

  "scan.emailedTitle": "Dono avisado por email",
  "scan.emailedBody": "Não foi possível notificar o telemóvel do dono, por isso enviámos-lhe um email. Pode demorar mais a ver.",
  "vehicles.codeLink": "Tem um código? Use-o aqui",
  "vehicles.codeTitle": "Usar um código",
  "vehicles.codeBody": "Introduza o código de ativação que veio com um autocolante impresso, o código de recuperação de outro telemóvel ou o código de quem partilha o carro consigo.",
  "vehicles.code": "Código",
  "vehicles.codeAction": "Continuar",
  "vehicles.codeWrong": "Este código não é válido. Confirme-o e tente outra vez.",
  "vehicles.codeFailed": "Não foi possível usar o código",
  "vehicles.verified": "Autocolante verificado",
  "vehicles.sharedByOther": "Partilhado consigo",
  "vehicles.shareCar": "Partilhar com outro condutor",
  "vehicles.shareCarTitle": "Partilhar {name}",
  "vehicles.shareCarBody": "O outro condutor introduz este código na app, em Veículos, e passa também a receber os avisos deste veículo. Funciona uma vez, durante 24 horas.",
  "vehicles.shareCarSend": "Enviar código",
  "vehicles.shareCarText": "Código VizinhoAlert para partilhar {name}: {code}",
  "vehicles.shareCarFailed": "Não foi possível criar um código de partilha",
  "vehicles.stopSharing": "Deixar de partilhar ({n})",
  "vehicles.stopSharingTitle": "Deixar de partilhar este veículo?",
  "vehicles.stopSharingBody": "Só este telemóvel passa a receber os avisos.",
  "vehicles.stopSharingAction": "Deixar de partilhar",
  "vehicles.stopSharingFailed": "Não foi possível deixar de partilhar",
  "vehicles.leaveTitle": "Remover este veículo do seu telemóvel?",
  "vehicles.leaveBody": "Deixa de receber os avisos. O dono mantém o veículo.",
  "vehicles.leave": "Remover",
  "settings.keepTitle": "O que não pedimos",
  "settings.keepBody": "Nome e número de telefone. A matrícula é opcional.",
  "settings.policy": "Ler a política de privacidade",
  "settings.email": "Email de reserva",
  "settings.emailBody": "Se não conseguirmos notificar o seu telemóvel, enviamos-lhe um email. Opcional.",
  "settings.emailAddress": "Endereço de email",
  "settings.emailSend": "Enviar código",
  "settings.emailCode": "Código enviado para {email}",
  "settings.emailConfirm": "Confirmar email",
  "settings.emailOther": "Usar outro endereço",
  "settings.emailActive": "Escrevemos para {email} se não for possível enviar uma notificação.",
  "settings.emailRemove": "Remover email",
  "settings.emailFailed": "Não foi possível atualizar o email",

  "card.viaPlate": "Aviso por matrícula. Quem avisou não vê a sua resposta.",
  "scan.manual": "Não consegue ler? Escreva",
  "scan.code": "Código do autocolante",
  "scan.codeHelp": "As seis letras e números impressos em grande no autocolante.",
  "scan.codeWrong": "Nenhum carro tem esse código. Confirme-o e tente outra vez.",
  "scan.codeFailed": "Não foi possível confirmar o código",
  "scan.plateHelp": "Só vê a matrícula? Só funciona se o dono a tiver adicionado. Por privacidade, não lhe dizemos se o fez. A matrícula que escrever não fica guardada.",
  "scan.plateAction": "Avisar por matrícula",
  "scan.plateTitle": "Recebemos o seu aviso",
  "scan.plateBody": "Se esta matrícula estiver registada, vamos tentar avisar o dono. Não podemos dizer-lhe se está. Se houver perigo, ligue 112. Se o carro estiver a bloquear a passagem, contacte a polícia.",
  "vehicles.plate": "Matrícula",
  "vehicles.plateAdd": "Adicionar matrícula",
  "vehicles.plateRemove": "Remover matrícula",
  "vehicles.plateBody": "Opcional. Permite que quem só vê a matrícula o avise. Guardamo-la de forma cifrada e nunca a mostramos a ninguém.",
  "vehicles.plateRemoveTitle": "Remover a matrícula?",
  "web.section": "Este browser",
  "web.storage": "Os seus carros estão associados a este browser. Se apagar os dados dele ou mudar de dispositivo, vai precisar do código de recuperação.",
  "web.install": "Instalar a app",
  "web.askTitle": "Ligue as notificações",
  "web.askBody": "Toque aqui para este dispositivo o avisar quando houver um problema com o seu carro.",
  "web.blocked": "Este browser está a bloquear as nossas notificações. Abra as definições deste site no browser e permita-as.",
  "web.unsupported": "Este browser não mostra notificações, por isso só veria os avisos ao abrir a app. Experimente o Chrome, Edge, Firefox ou Safari atualizado.",
  "web.failedTitle": "Não foi possível ligar as notificações",
  "web.failedBody": "Verifique a ligação à internet e toque para tentar outra vez.",
  "install.title": "Adicione o VizinhoAlert ao ecrã principal",
  "install.body": "No iPhone e no iPad, as notificações só funcionam a partir do ecrã principal. Faça isto antes de adicionar o carro. Precisa do iOS 16.4 ou posterior.",
  "install.step1": "Toque no botão de partilha do browser",
  "install.step2": "Escolha «Adicionar ao ecrã principal»",
  "install.step3": "Abra o VizinhoAlert a partir do ecrã principal",
  "install.justAlert": "Só quero avisar alguém sobre um carro",
  "vehicles.codeCopied": "Código copiado",
  "vehicles.plateRemoveBody": "Continuam a poder avisá-lo com o autocolante.",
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
