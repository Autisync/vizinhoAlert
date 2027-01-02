"""
The privacy policy, in Portuguese and English. It describes what the code does, so change
it together with the code: retention is in cleanup_service.py and models/alert.py, limits
in alert_service.py. Who is responsible comes from PRIVACY_CONTROLLER and PRIVACY_EMAIL.
"""
import html

from app.core.config import settings
from app.models.alert import ALERT_EXPIRY_DAYS
from app.services.alert_service import BAN_DAYS
from app.services.cleanup_service import DEVICE_RETENTION_DAYS, OWNER_DEVICE_RETENTION_DAYS

UPDATED = {"pt": "2 de janeiro de 2027", "en": "2 January 2027"}

# (heading, items). One item is a paragraph, more become a list.
POLICY = {
    "pt": {
        "title": "Privacidade",
        "updated": "Atualizado em {date}",
        "who": "Responsável pelo tratamento",
        "contact": "Contacto",
        "sections": [
            ("O que não pedimos", ["Nome e número de telefone. A matrícula é opcional."]),
            ("O que guardamos", [
                "Telemóvel ou browser onde usa a app: um identificador aleatório (cifrado), o idioma, a data da última utilização, o código que permite enviar notificações e o registo de avisos abusivos.",
                "Veículo: o código do autocolante, o nome e a nota que escrever, e os telemóveis com que o partilha. Quem ler o autocolante vê o nome e a nota.",
                "Matrícula: só se o dono a adicionar, e apenas de forma cifrada, para receber avisos de quem só vê a matrícula. A matrícula escrita por quem avisa não é guardada.",
                "Aviso: o tipo, a hora, a resposta do dono e, só se quem avisa o permitir, a localização arredondada a cerca de 100 metros.",
                "Email: só se o adicionar, para o avisarmos quando a notificação falhar.",
                "Página para avisar sem app: um cookie necessário, com um identificador aleatório, para evitar abusos. Dura até um ano.",
                "App no browser: o identificador, a sessão e as suas preferências ficam guardados no próprio browser, porque a app não funciona sem eles.",
                "Endereço IP: usado para limitar pedidos abusivos e pode constar dos registos técnicos do servidor.",
            ]),
            ("Porque podemos usar estes dados", [
                "Para prestar o serviço que pediu: telemóvel, veículos e avisos recebidos.",
                "Por interesse legítimo em entregar avisos e impedir abusos: dados de quem avisa, cookie e endereço IP.",
                "Com o seu consentimento: localização, email e matrícula. Pode deixar de partilhar a localização, ou remover o email ou a matrícula, a qualquer momento.",
            ]),
            ("Durante quanto tempo", [
                "Avisos: {alerts} dias.",
                "Telemóveis sem veículos e quem avisa pela página web: {device} dias depois da última utilização.",
                "Telemóveis com veículos: {owner} dias depois da última utilização.",
                "Matrícula: até a remover ou apagar o veículo.",
                "Email: até o remover, ou até os dados do telemóvel serem apagados.",
            ]),
            ("Quem recebe dados", [
                "O dono e os condutores do veículo veem o aviso, nunca quem o enviou.",
                "As notificações da app passam pela Expo e pela Apple ou Google. As do browser passam, cifradas, pelo serviço do fabricante (Apple, Google, Microsoft ou Mozilla). Estas empresas podem tratar dados fora da União Europeia.",
                "Os fornecedores de alojamento e de email tratam dados por nossa conta. Não vendemos dados nem mostramos publicidade.",
                "A Autisync está registada em Angola. A nossa equipa pode aceder aos dados a partir de Angola e do Reino Unido.",
            ]),
            ("Bloqueio automático", ["Quem tiver vários avisos denunciados pelos donos fica impedido de enviar avisos durante {ban} dias. Pode contactar-nos para pedir a revisão por uma pessoa."]),
            ("Os seus direitos", [
                "Na app, em Definições, pode apagar todos os seus dados de imediato.",
                "Pode também pedir acesso, retificação, apagamento, limitação ou portabilidade, e opor-se ao tratamento, através do contacto acima.",
                "Pode apresentar queixa à Comissão Nacional de Proteção de Dados (cnpd.pt).",
            ]),
        ],
    },
    "en": {
        "title": "Privacy",
        "updated": "Updated {date}",
        "who": "Data controller",
        "contact": "Contact",
        "sections": [
            ("What we don't ask for", ["Your name or phone number. The number plate is optional."]),
            ("What we keep", [
                "The phone or browser where you use the app: a random identifier (scrambled), the language, when it was last used, the code that lets us send notifications, and a record of abusive alerts.",
                "Vehicle: the sticker's code, the name and note you write, and the phones you share it with. Anyone who scans the sticker sees the name and note.",
                "Number plate: only if the owner adds it, and only scrambled, to receive alerts from people who can only see the plate. The plate a sender types isn't stored.",
                "Alert: the type, the time, the owner's answer and, only if the sender allows it, their location rounded to about 100 metres.",
                "Email: only if you add one, to reach you when a notification fails.",
                "Page for alerting without the app: one necessary cookie with a random identifier, to prevent abuse. It lasts up to a year.",
                "App in the browser: the identifier, session and your preferences are stored in the browser itself, because the app can't work without them.",
                "IP address: used to limit abusive requests, and may appear in the server's technical logs.",
            ]),
            ("Why we may use it", [
                "To provide the service you asked for: phone, vehicles and alerts received.",
                "Our legitimate interest in delivering alerts and stopping abuse: the sender's data, the cookie and the IP address.",
                "With your consent: location, email and number plate. You can stop sharing location, or remove the email or plate, at any time.",
            ]),
            ("How long we keep it", [
                "Alerts: {alerts} days.",
                "Phones without vehicles, and people who send alerts from the web page: {device} days after last use.",
                "Phones with vehicles: {owner} days after last use.",
                "Number plate: until you remove it or delete the vehicle.",
                "Email: until you remove it, or until the phone's data is deleted.",
            ]),
            ("Who receives data", [
                "The vehicle's owner and drivers see the alert, never who sent it.",
                "Phone app notifications pass through Expo and Apple or Google. Browser notifications pass, encrypted, through the browser maker's service (Apple, Google, Microsoft or Mozilla). These companies may process data outside the European Union.",
                "Our hosting and email providers process data on our behalf. We don't sell data or show ads.",
                "Autisync is registered in Angola. Our team may access data from Angola and the United Kingdom.",
            ]),
            ("Automatic blocking", ["Someone whose alerts are reported by several owners can't send alerts for {ban} days. Contact us to have a person review it."]),
            ("Your rights", [
                "In the app, under Settings, you can delete all your data straight away.",
                "You can also ask for access, correction, erasure, restriction or portability, and object to the processing, using the contact above.",
                "You can complain to the Portuguese data protection authority, the CNPD (cnpd.pt).",
            ]),
        ],
    },
}


def privacy_body(locale: str) -> str:
    p = POLICY[locale]
    numbers = {
        "alerts": ALERT_EXPIRY_DAYS, "device": DEVICE_RETENTION_DAYS,
        "owner": OWNER_DEVICE_RETENTION_DAYS, "ban": BAN_DAYS,
    }
    out = [f'<h1>{p["title"]}</h1><p class="lead">{p["updated"].format(date=UPDATED[locale])}</p>']
    if settings.PRIVACY_CONTROLLER:
        out.append(f'<p><b>{p["who"]}:</b> {html.escape(settings.PRIVACY_CONTROLLER)}</p>')
    if settings.PRIVACY_EMAIL:
        address = html.escape(settings.PRIVACY_EMAIL, quote=True)
        out.append(f'<p><b>{p["contact"]}:</b> <a href="mailto:{address}">{address}</a></p>')
    for heading, items in p["sections"]:
        texts = [html.escape(i.format(**numbers)) for i in items]
        body = f"<p>{texts[0]}</p>" if len(texts) == 1 else "<ul>" + "".join(f"<li>{x}</li>" for x in texts) + "</ul>"
        out.append(f"<h2>{html.escape(heading)}</h2>{body}")
    return "".join(out)
