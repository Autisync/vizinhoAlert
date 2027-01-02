"""
Server-side wording in Portuguese (Portugal) and English: push notifications and the
web scan page. The app has its own copy of the UI strings (lib/i18n.ts).
"""
from typing import Optional

SUPPORTED = ("pt", "en")
DEFAULT_LOCALE = "pt"


def normalize_locale(value: Optional[str]) -> str:
    """'pt-PT', 'pt_BR', 'PT' -> 'pt'; 'en-GB' -> 'en'; anything else -> default."""
    if not value:
        return DEFAULT_LOCALE
    code = value.replace("_", "-").split("-")[0].strip().lower()
    return code if code in SUPPORTED else DEFAULT_LOCALE


def locale_from_accept_language(header: Optional[str]) -> str:
    """Pick pt or en from an Accept-Language header, honouring the order given."""
    if not header:
        return DEFAULT_LOCALE
    for part in header.split(","):
        code = part.split(";")[0].strip().split("-")[0].lower()
        if code in SUPPORTED:
            return code
    return "en"


ALERT_LABELS = {
    "pt": {
        "lights_on": "Luzes acesas",
        "window_open": "Janela aberta",
        "alarm_triggered": "Alarme a tocar",
        "parking_issue": "Problema de estacionamento",
        "damage_spotted": "Dano visível",
        "towing_risk": "Risco de reboque",
        "obstruction": "A bloquear passagem",
        "general": "Aviso geral",
    },
    "en": {
        "lights_on": "Lights on",
        "window_open": "Window open",
        "alarm_triggered": "Alarm going off",
        "parking_issue": "Parking issue",
        "damage_spotted": "Damage spotted",
        "towing_risk": "Towing risk",
        "obstruction": "Blocking the way",
        "general": "General alert",
    },
}

# Push body sent to the owner, per alert type.
ALERT_MESSAGES = {
    "pt": {
        "lights_on": "As luzes do seu carro parecem estar acesas",
        "window_open": "Uma janela do seu carro parece estar aberta",
        "alarm_triggered": "O alarme do seu carro está a tocar",
        "parking_issue": "Há um problema com o estacionamento do seu carro",
        "damage_spotted": "Um vizinho viu um dano no seu carro",
        "towing_risk": "O seu carro pode ser rebocado",
        "obstruction": "O seu carro pode estar a bloquear a passagem",
        "general": "Um vizinho enviou um aviso sobre o seu carro",
    },
    "en": {
        "lights_on": "Your vehicle's lights appear to be on",
        "window_open": "A window on your vehicle appears to be open",
        "alarm_triggered": "Your vehicle's alarm is going off",
        "parking_issue": "There's a parking issue with your vehicle",
        "damage_spotted": "A neighbour spotted damage on your vehicle",
        "towing_risk": "Your vehicle may be at risk of towing",
        "obstruction": "Your vehicle may be blocking the way",
        "general": "Someone sent an alert about your vehicle",
    },
}

# Push sent back to an app sender when the owner answers.
STATUS_UPDATES = {
    "pt": {
        "title": "O dono respondeu",
        "acknowledged": "O dono viu o seu aviso e vai a caminho. Obrigado!",
        "resolved": "O dono diz que já está resolvido. Obrigado!",
    },
    "en": {
        "title": "The owner answered",
        "acknowledged": "The owner saw your alert and is on the way. Thank you!",
        "resolved": "The owner says it's sorted. Thank you!",
    },
}


def alert_label(locale: str, alert_type: str) -> str:
    return ALERT_LABELS[normalize_locale(locale)].get(alert_type, alert_type)


def alert_message(locale: str, alert_type: str) -> str:
    table = ALERT_MESSAGES[normalize_locale(locale)]
    return table.get(alert_type, table["general"])


def alert_email(locale: Optional[str], alert_type: str, nickname: Optional[str]) -> tuple[str, str]:
    """Subject and body of the email sent when no push could reach the owner."""
    what = alert_message(locale, alert_type)
    subject = f"VizinhoAlert · {nickname}" if nickname else "VizinhoAlert"
    if normalize_locale(locale) == "en":
        return subject, (
            f"{what}.\n\nWe couldn't send a notification to your phone, so we're emailing you instead. "
            "Open the VizinhoAlert app to answer, and check that its notifications are on.\n\n"
            "You can remove this address in the app, under Settings."
        )
    return subject, (
        f"{what}.\n\nNão conseguimos enviar uma notificação para o seu telemóvel, por isso enviamos este email. "
        "Abra a app VizinhoAlert para responder e confirme que as notificações estão ligadas.\n\n"
        "Pode remover este endereço na app, em Definições."
    )


def email_code_message(locale: Optional[str], code: str, minutes: int) -> tuple[str, str]:
    if normalize_locale(locale) == "en":
        return f"{code} is your VizinhoAlert code", (
            f"Type {code} in the app to confirm this address. The code works for {minutes} minutes.\n\n"
            "If you didn't ask for it, ignore this email and nothing else will be sent."
        )
    return f"{code} é o seu código VizinhoAlert", (
        f"Escreva {code} na app para confirmar este endereço. O código é válido durante {minutes} minutos.\n\n"
        "Se não o pediu, ignore este email e não enviaremos mais nada."
    )


def status_update(locale: str, status: str) -> tuple[str, str]:
    table = STATUS_UPDATES[normalize_locale(locale)]
    return table["title"], table.get(status, "")


# Web scan page (opened from the phone camera, no app needed).
WEB = {
    "pt": {
        "lang": "pt-PT",
        "title": "Avisar o dono deste carro",
        "lead": "Escolha o que viu. O dono recebe um aviso no telemóvel. Ninguém vê o seu nome ou número.",
        "vehicle": "Carro",
        "note": "Nota do dono",
        "share_location": "Incluir a minha localização aproximada",
        "sending": "A enviar…",
        "sent_title": "Aviso enviado",
        "pending_title": "Aviso registado",
        "delivery_pending": "Estamos a tentar notificar o dono.",
        "delivery_sent": "Enviámos uma notificação para o telemóvel do dono. Pode fechar esta página ou esperar pela resposta.",
        "delivery_emailed": "Não foi possível notificar o telemóvel do dono, por isso enviámos-lhe um email. Pode demorar mais a ver.",
        "failed_title": "Aviso registado, mas o dono não foi notificado",
        "delivery_failed": "Não conseguimos enviar uma notificação para o telemóvel do dono. Ele só verá o aviso quando abrir a app. Se for urgente, tente encontrá-lo de outra forma.",
        "waiting": "À espera da resposta do dono…",
        "acknowledged": "O dono viu o aviso e vai a caminho.",
        "resolved": "O dono diz que já está resolvido. Obrigado!",
        "flagged": "Este aviso foi marcado pelo dono.",
        "expired": "Este aviso expirou.",
        "err_cooldown": "Já avisou este carro há pouco. Tente outra vez daqui a 15 minutos.",
        "err_hourly_limit": "Enviou muitos avisos na última hora. Tente mais tarde.",
        "err_blocked": "Este dispositivo não pode enviar avisos de momento.",
        "err_rate": "Demasiados pedidos. Espere um pouco e tente outra vez.",
        "err_generic": "Não foi possível enviar. Verifique a ligação e tente outra vez.",
        "not_found_title": "Este autocolante não está ativo",
        "not_found_lead": "O carro foi removido ou o código não é válido.",
        "inactive_title": "Este autocolante ainda não foi ativado",
        "inactive_lead": "Se é seu, abra a app VizinhoAlert, toque em Veículos e use o código de ativação que veio com ele.",
        "privacy": "Privacidade",
        "find_title": "Não consegue ler o QR?",
        "find_code": "Código do autocolante",
        "find_code_help": "Escreva as seis letras e números impressos em grande no autocolante.",
        "find_go": "Avisar",
        "find_wrong": "Não há nenhum autocolante com esse código. Confirme-o e tente outra vez.",
        "find_plate_link": "Só vê a matrícula? Avise por matrícula",
        "plate": "Matrícula",
        "plate_help": "Só funciona se o dono tiver adicionado a matrícula. Por privacidade, não lhe dizemos se o fez. A matrícula que escrever não fica guardada.",
        "plate_short": "Escreva a matrícula completa.",
        "plate_done_title": "Recebemos o seu aviso",
        "plate_done": "Se esta matrícula estiver registada, vamos tentar avisar o dono. Não podemos dizer-lhe se está. Se houver perigo, ligue 112. Se o carro estiver a bloquear a passagem, contacte a polícia.",
        "footer": "VizinhoAlert: avisos entre vizinhos, sem trocar contactos.",
        "get_sticker": "Quero um autocolante para o meu carro",
        "switch": "English",
        "home_title": "Avisos entre vizinhos, sem trocar contactos",
        "home_lead": "Cole o autocolante VizinhoAlert no carro. Quem vir as luzes acesas, uma janela aberta ou risco de reboque avisa-o num toque, sem saber o seu nome ou número.",
        "home_steps": ["Registe o carro na app. A matrícula é opcional.", "Imprima o autocolante ou ative um já impresso.", "Os vizinhos leem o código com a câmara e escolhem o aviso."],
    },
    "en": {
        "lang": "en",
        "title": "Alert the owner of this car",
        "lead": "Pick what you saw. The owner gets a notification on their phone. Nobody sees your name or number.",
        "vehicle": "Car",
        "note": "Owner's note",
        "share_location": "Include my approximate location",
        "sending": "Sending…",
        "sent_title": "Alert sent",
        "pending_title": "Alert saved",
        "delivery_pending": "We're trying to notify the owner.",
        "delivery_sent": "We sent a notification to the owner's phone. You can close this page or wait for their answer.",
        "delivery_emailed": "We couldn't notify the owner's phone, so we sent them an email. They may take longer to see it.",
        "failed_title": "Alert saved, but the owner wasn't notified",
        "delivery_failed": "We couldn't send a notification to the owner's phone. They'll only see the alert when they open the app. If it's urgent, try to find them another way.",
        "waiting": "Waiting for the owner's answer…",
        "acknowledged": "The owner saw your alert and is on the way.",
        "resolved": "The owner says it's sorted. Thank you!",
        "flagged": "The owner flagged this alert.",
        "expired": "This alert has expired.",
        "err_cooldown": "You alerted this car a moment ago. Try again in 15 minutes.",
        "err_hourly_limit": "You've sent a lot of alerts in the last hour. Try again later.",
        "err_blocked": "This device can't send alerts right now.",
        "err_rate": "Too many requests. Wait a little and try again.",
        "err_generic": "Couldn't send. Check your connection and try again.",
        "not_found_title": "This sticker isn't active",
        "not_found_lead": "The car was removed or the code isn't valid.",
        "inactive_title": "This sticker hasn't been activated yet",
        "inactive_lead": "If it's yours, open the VizinhoAlert app, tap Vehicles and use the activation code that came with it.",
        "privacy": "Privacy",
        "find_title": "Can't scan the QR?",
        "find_code": "Sticker code",
        "find_code_help": "Type the six letters and numbers printed large on the sticker.",
        "find_go": "Alert",
        "find_wrong": "No sticker has that code. Check it and try again.",
        "find_plate_link": "Only see the plate? Report by plate",
        "plate": "Number plate",
        "plate_help": "This only works if the owner added their plate. For privacy, we don't tell you whether they did. The plate you type isn't stored.",
        "plate_short": "Type the whole number plate.",
        "plate_done_title": "We've received your alert",
        "plate_done": "If this plate is registered, we'll try to alert the owner. We can't tell you whether it is. If there's danger, call 112. If the car is blocking the way, contact the police.",
        "footer": "VizinhoAlert: neighbours alerting each other, no contact details shared.",
        "get_sticker": "Get a sticker for my car",
        "switch": "Português",
        "home_title": "Neighbours alerting each other, no contact details shared",
        "home_lead": "Put a VizinhoAlert sticker on your car. Anyone who sees the lights on, a window open or a towing risk can tell you in one tap, without knowing your name or number.",
        "home_steps": ["Register your car in the app. The plate is optional.", "Print the sticker or activate a pre-printed one.", "Neighbours scan it with their camera and pick the alert."],
    },
}
