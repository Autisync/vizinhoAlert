"""The public home page at /, in Portuguese and English. What it promises must match what the code does."""
import json

from app.core.config import settings
from app.core.i18n import ALERT_LABELS, ALERT_MESSAGES
from app.models.alert import ALERT_EXPIRY_DAYS
from app.web.page import ALERT_ORDER, ALERT_TONE, ICONS, LOGO, _e

COPY = {
    "pt": {
        "lang": "pt-PT", "switch": "English", "other": "en",
        "title": "VizinhoAlert: um vizinho avisa-o se algo se passar com o seu carro",
        "description": "Cole um autocolante no carro. Quem vir as luzes acesas, uma janela aberta ou risco de reboque avisa-o num toque, sem saber o seu nome nem o seu número.",
        "nav_how": "Como funciona", "nav_faq": "Perguntas", "open": "Abrir a app",
        "h1": "Deixou as luzes acesas? Um vizinho avisa-o.",
        "lead": "Cole o autocolante VizinhoAlert no carro. Quem vir um problema lê o código e avisa-o num toque, sem saber o seu nome nem o seu número.",
        "cta": "Adicionar o meu carro",
        "find": "Viu um problema num carro?", "find_label": "Código do autocolante",
        "find_help": "Escreva as seis letras e números do autocolante. Não precisa da app.",
        "find_go": "Avisar o dono", "find_plate": "Só vê a matrícula?",
        "demo_pick": "Escolha o que o vizinho viu", "demo_phone": "O que aparece no seu telemóvel", "demo_now": "agora", "demo_car": "Clio azul",
        "how": "Como funciona",
        "steps": [
            ("Adicione o carro", "Abra a app no browser e dê um nome ao carro. Não pedimos o seu nome, telefone nem email."),
            ("Cole o autocolante", "Imprima-o em casa ou ative um já impresso. Fica por dentro do para-brisas, legível de fora."),
            ("Receba o aviso e responda", "A notificação chega ao seu telemóvel. Toque em «Vou a caminho» e quem avisou fica a saber."),
        ],
        "shot": "Caixa de avisos da app, com dois avisos recebidos sobre um carro",
        "what": "O que lhe podem dizer", "what_lead": "São oito avisos prontos. Ninguém pode escrever mensagens, por isso não há insultos nem publicidade no seu para-brisas.",
        "privacy": "Privado para os dois lados",
        "privacy_items": [
            "Quem avisa não vê o seu nome nem o seu contacto, e o dono não vê quem avisou.",
            "A matrícula é opcional. Se a adicionar, fica guardada apenas de forma cifrada.",
            "A localização só é enviada se quem avisa quiser, arredondada a cerca de 100 metros.",
            "Os avisos são apagados ao fim de {days} dias.",
        ],
        "privacy_link": "Ler a política de privacidade",
        "groups": "Para condomínios, garagens e oficinas",
        "groups_body": "Preparamos folhas de autocolantes prontas a imprimir. Cada um traz o seu código de ativação, para entregar ao dono do carro.",
        "groups_cta": "Pedir autocolantes", "groups_subject": "Autocolantes VizinhoAlert",
        "faq": "Perguntas frequentes",
        "questions": [
            ("Quem avisa precisa de instalar alguma coisa?", "Não. Basta ler o código com a câmara do telemóvel e escolher o aviso na página que abre."),
            ("Onde está a app?", "No browser, em vizinhoalert.eu/app. Ainda não está nas lojas da Apple e da Google. Pode adicioná-la ao ecrã principal do telemóvel."),
            ("Funciona no iPhone?", "Sim, com o iOS 16.4 ou posterior. Adicione primeiro a app ao ecrã principal: só assim o iPhone mostra as notificações."),
            ("E se mudar de telemóvel?", "Ao adicionar um carro recebe um código de recuperação. Guarde-o: serve para passar o carro para o telemóvel novo."),
            ("E se alguém enviar avisos falsos?", "Pode denunciá-los na app. Quem for denunciado várias vezes deixa de poder enviar avisos durante algum tempo."),
            ("Serve para emergências?", "Não. Se houver perigo, ligue 112."),
        ],
        "footer": "Avisos entre vizinhos, sem trocar contactos.", "privacy_short": "Privacidade",
    },
    "en": {
        "lang": "en", "switch": "Português", "other": "pt",
        "title": "VizinhoAlert: a neighbour tells you when something's up with your car",
        "description": "Put a sticker on your car. Anyone who sees the lights on, a window open or a towing risk can tell you in one tap, without knowing your name or number.",
        "nav_how": "How it works", "nav_faq": "Questions", "open": "Open the app",
        "h1": "Left your lights on? A neighbour tells you.",
        "lead": "Put the VizinhoAlert sticker on your car. Anyone who spots a problem scans the code and alerts you in one tap, without knowing your name or number.",
        "cta": "Add my car",
        "find": "Seen a problem with a car?", "find_label": "Sticker code",
        "find_help": "Type the six letters and numbers on the sticker. You don't need the app.",
        "find_go": "Alert the owner", "find_plate": "Only see the plate?",
        "demo_pick": "Pick what the neighbour saw", "demo_phone": "What shows on your phone", "demo_now": "now", "demo_car": "Blue Clio",
        "how": "How it works",
        "steps": [
            ("Add your car", "Open the app in your browser and give your car a nickname. We don't ask for your name, phone number or email."),
            ("Put the sticker on", "Print it at home or activate a pre-printed one. It goes inside the windscreen, readable from outside."),
            ("Get the alert and answer", "The notification reaches your phone. Tap “On my way” and the person who alerted you finds out."),
        ],
        "shot": "The app's inbox with two alerts received about a car",
        "what": "What people can tell you", "what_lead": "There are eight ready-made alerts. Nobody can write messages, so there are no insults or adverts on your windscreen.",
        "privacy": "Private for both sides",
        "privacy_items": [
            "The person alerting you never sees your name or contact details, and the owner never sees who sent the alert.",
            "Your number plate is optional. If you add it, we only keep it scrambled.",
            "Location is only sent if the person alerting you agrees, rounded to about 100 metres.",
            "Alerts are deleted after {days} days.",
        ],
        "privacy_link": "Read the privacy policy",
        "groups": "For apartment blocks, car parks and garages",
        "groups_body": "We prepare sheets of stickers, ready to print. Each one comes with its own activation code to hand to the car's owner.",
        "groups_cta": "Ask for stickers", "groups_subject": "VizinhoAlert stickers",
        "faq": "Common questions",
        "questions": [
            ("Does the person alerting me need to install anything?", "No. They scan the code with their phone's camera and pick the alert on the page that opens."),
            ("Where is the app?", "In your browser, at vizinhoalert.eu/app. It isn't in the Apple or Google stores yet. You can add it to your phone's home screen."),
            ("Does it work on iPhone?", "Yes, with iOS 16.4 or later. Add the app to your home screen first: iPhones only show its notifications that way."),
            ("What if I change phones?", "When you add a car you get a recovery code. Keep it: it moves the car to your new phone."),
            ("What if someone sends false alerts?", "You can report them in the app. Anyone reported several times can't send alerts for a while."),
            ("Is it for emergencies?", "No. If there's danger, call 112."),
        ],
        "footer": "Neighbours alerting each other, no contact details shared.", "privacy_short": "Privacy",
    },
}

CSS = """
@font-face{font-family:SG;src:url(/static/space-grotesk-700.woff2) format("woff2");font-weight:700;font-display:swap}
:root{--bg:#1a1d23;--deep:#14161b;--card:#22262e;--line:#343a45;--fg:#f4f1ea;--muted:#a9aeb9;--info:#00d4ff;--warn:#ff9500;--urgent:#ff6b62;color-scheme:dark}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-text-size-adjust:100%}
h1,h2,h3,.brand{font-family:SG,system-ui,sans-serif;font-weight:700;letter-spacing:-.02em;text-wrap:balance;margin:0}h1{font-size:clamp(38px,5.6vw,64px);line-height:1.04}h2{font-size:clamp(28px,3.6vw,40px);line-height:1.12}h3{font-size:20px;line-height:1.3;letter-spacing:-.01em}
p{margin:0}a{color:var(--info)}:focus-visible{outline:3px solid var(--info);outline-offset:3px;border-radius:6px}.w{max-width:1120px;margin:0 auto;padding:0 24px}.muted{color:var(--muted)}
header.w{display:flex;align-items:center;gap:28px;padding-top:20px;padding-bottom:20px}.brand{display:flex;align-items:center;gap:10px;font-size:19px;color:inherit;text-decoration:none;margin-right:auto}header a.n{color:var(--muted);text-decoration:none;font-size:16px}header a.n:hover{color:var(--fg)}
.btn{display:inline-block;background:var(--info);color:#08222a;border:0;border-radius:12px;padding:14px 22px;font:600 17px/1.3 inherit;font-family:inherit;font-weight:600;font-size:17px;text-decoration:none;cursor:pointer;transition:background .15s}.btn:hover{background:#5ce3ff}.btn.s{padding:10px 16px;font-size:15px}.btn.q{background:none;color:var(--fg);box-shadow:inset 0 0 0 1.5px var(--line)}.btn.q:hover{background:var(--card)}
.hero{display:grid;grid-template-columns:minmax(0,11fr) minmax(0,9fr);gap:56px;align-items:center;padding-top:48px;padding-bottom:88px}.hero .lead{font-size:20px;color:var(--muted);margin:20px 0 28px;max-width:34em}
.find{margin-top:40px;padding-top:24px;border-top:1px solid var(--line);max-width:520px}.find label{display:block;font-weight:600;margin-bottom:10px}.find form{display:flex;gap:10px;margin-top:18px}.find input{flex:1;min-width:0;background:var(--deep);border:1.5px solid var(--line);border-radius:12px;padding:12px 16px;color:var(--fg);font:700 20px/1.3 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.12em;text-transform:uppercase}.find input::placeholder{color:#6d7480}.find p{font-size:15px;margin-top:10px}
.demo{position:relative;background:var(--deep);border-radius:28px;padding:28px 28px 32px;display:grid;gap:22px}.demo h3{font:600 15px/1.4 system-ui,sans-serif;letter-spacing:0;color:var(--muted)}
.picks{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}.picks button{display:flex;align-items:center;gap:8px;background:var(--card);color:var(--fg);border:1.5px solid transparent;border-radius:999px;padding:9px 14px;font:600 15px/1.3 system-ui,sans-serif;cursor:pointer;transition:border-color .15s}.picks button:hover{border-color:var(--line)}.picks button[aria-pressed=true]{border-color:var(--info)}
svg.i{width:20px;height:20px;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex:none}.warn svg.i{stroke:var(--warn)}.info svg.i{stroke:var(--info)}.urgent svg.i{stroke:var(--urgent)}
.phone{background:linear-gradient(#2c3b48,#1d2530 70%);border:6px solid #06070a;border-bottom:0;border-radius:38px 38px 0 0;padding:34px 14px 0;height:300px;margin:12px auto 0;width:min(100%,330px);overflow:hidden;-webkit-mask:linear-gradient(#000 76%,transparent);mask:linear-gradient(#000 76%,transparent)}.clock{text-align:center;font:700 54px/1 SG,system-ui,sans-serif;margin-bottom:28px}
.note{display:grid;grid-template-columns:38px 1fr;gap:2px 12px;background:rgba(244,241,234,.94);color:#1a1d23;border-radius:18px;padding:12px 14px;font-size:15px;line-height:1.35}.note svg{grid-row:1/3;border-radius:9px}.note b{display:flex;justify-content:space-between;gap:8px;font-size:14px}.note time{font-weight:400;color:#5c626d}.note.in{animation:in .32s cubic-bezier(.2,.9,.3,1.1)}@keyframes in{from{transform:translateY(-18px) scale(.97);opacity:0}}
section.band{background:var(--deep)}section>.w{padding-top:88px;padding-bottom:88px}
.how{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:72px;align-items:center}ol.steps{list-style:none;counter-reset:s;margin:40px 0 0;padding:0;display:grid;gap:36px}ol.steps li{counter-increment:s;display:grid;grid-template-columns:52px 1fr;column-gap:20px}ol.steps li::before{content:counter(s);grid-row:1/3;font:700 44px/1 SG,system-ui,sans-serif;color:var(--info)}ol.steps p{color:var(--muted);margin-top:6px;max-width:36em}
.shot{display:block;width:100%;height:auto;border:7px solid #06070a;border-radius:38px}
.what{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:56px;align-items:start}.what p{margin-top:16px;color:var(--muted)}ul.types{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;column-gap:32px}ul.types li{display:flex;align-items:center;gap:14px;padding:17px 0;border-bottom:1px solid var(--line);font-weight:600}ul.types svg.i{width:26px;height:26px}
.two{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:72px}ul.plain{list-style:none;padding:0;margin:28px 0;display:grid;gap:16px}ul.plain li{padding-left:32px;position:relative}ul.plain li::before{content:"";position:absolute;left:2px;top:.42em;width:14px;height:7px;border:solid var(--info);border-width:0 0 2.5px 2.5px;transform:rotate(-45deg)}.groups{align-self:start;border-left:3px solid var(--info);padding-left:28px}.groups h2{font-size:26px}.groups p{color:var(--muted);margin:14px 0 22px}
.faq{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:56px}details{border-bottom:1px solid var(--line)}summary{cursor:pointer;padding:18px 36px 18px 0;font-weight:600;list-style:none;position:relative}summary::-webkit-details-marker{display:none}summary::after{content:"+";position:absolute;right:6px;top:12px;font:400 26px/1.3 system-ui;color:var(--info)}details[open] summary::after{content:"\\2013"}details p{color:var(--muted);padding:0 36px 20px 0}
footer .w{display:flex;flex-wrap:wrap;gap:12px 28px;padding-top:32px;padding-bottom:40px;color:var(--muted);font-size:15px}footer span{margin-right:auto}footer a{color:var(--muted)}
@media (max-width:900px){.hero,.how,.what,.two,.faq{grid-template-columns:minmax(0,1fr);gap:40px}.hero{padding-top:24px;padding-bottom:64px}.shot{max-width:280px;margin:0 auto}section>.w{padding-top:64px;padding-bottom:64px}header a.n.h{display:none}header.w{gap:18px}}
@media (max-width:420px){.w{padding-left:18px;padding-right:18px}.demo{padding:22px 18px 0;border-radius:22px}.find form{flex-wrap:wrap}.find .btn{width:100%}ul.types{column-gap:18px;font-size:15px}.brand span{display:none}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{animation:none!important;transition:none!important}}
"""

SCRIPT = """
(function(){
var cfg=JSON.parse(document.getElementById('cfg').textContent),note=document.getElementById('note'),text=document.getElementById('note-text'),picks=document.querySelectorAll('.picks button');
picks.forEach(function(b){b.addEventListener('click',function(){
  picks.forEach(function(o){o.setAttribute('aria-pressed',String(o===b))});
  text.textContent=cfg[b.value];note.classList.remove('in');void note.offsetWidth;note.classList.add('in');
})});
})();
"""

DEMO = ("lights_on", "window_open", "towing_risk", "obstruction")


def _icon(kind: str) -> str:
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">{ICONS[kind]}</svg>'


def home_page(locale: str, nonce: str) -> str:
    t, labels, messages = COPY[locale], ALERT_LABELS[locale], ALERT_MESSAGES[locale]
    app = "/app/"
    picks = "".join(
        f'<button type="button" class="{ALERT_TONE[k]}" value="{k}" aria-pressed="{"true" if k == DEMO[0] else "false"}">{_icon(k)}{_e(labels[k])}</button>'
        for k in DEMO
    )
    steps = "".join(f"<li><h3>{_e(a)}</h3><p>{_e(b)}</p></li>" for a, b in t["steps"])
    types = "".join(f'<li class="{ALERT_TONE[k]}">{_icon(k)}{_e(labels[k])}</li>' for k in ALERT_ORDER)
    private = "".join(f"<li>{_e(item.format(days=ALERT_EXPIRY_DAYS))}</li>" for item in t["privacy_items"])
    questions = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in t["questions"])
    subject = t["groups_subject"].replace(" ", "%20")
    site = settings.QR_CODE_BASE_URL.rsplit("/", 1)[0]
    return (
        f'<!doctype html><html lang="{t["lang"]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{_e(t["title"])}</title><meta name="description" content="{_e(t["description"])}"><meta name="theme-color" content="#1a1d23">'
        f'<link rel="canonical" href="{site}/?lang={locale}"><link rel="alternate" hreflang="pt" href="{site}/?lang=pt"><link rel="alternate" hreflang="en" href="{site}/?lang=en">'
        f'<meta property="og:title" content="{_e(t["title"])}"><meta property="og:description" content="{_e(t["description"])}"><meta property="og:type" content="website">'
        f'<meta property="og:image" content="{site}/app/icon-512.png"><link rel="icon" href="/app/icon-192.png"><link rel="preload" href="/static/space-grotesk-700.woff2" as="font" type="font/woff2" crossorigin>'
        f'<style nonce="{nonce}">{CSS}</style></head><body>'
        f'<header class="w"><a class="brand" href="/?lang={locale}" aria-label="VizinhoAlert">{LOGO}<span>VizinhoAlert</span></a><a class="n h" href="#how">{_e(t["nav_how"])}</a>'
        f'<a class="n h" href="#faq">{_e(t["nav_faq"])}</a><a class="n" href="/?lang={t["other"]}" hreflang="{t["other"]}">{t["switch"]}</a><a class="btn s" href="{app}">{_e(t["open"])}</a></header><main>'
        f'<div class="w hero"><div><h1>{_e(t["h1"])}</h1><p class="lead">{_e(t["lead"])}</p><a class="btn" href="{app}">{_e(t["cta"])}</a>'
        f'<div class="find"><h3>{_e(t["find"])}</h3><p class="muted" id="find-help">{_e(t["find_help"])}</p><form action="/vehicle/find" method="get">'
        f'<input name="code" required maxlength="20" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="K7M 4QX" aria-label="{_e(t["find_label"])}" aria-describedby="find-help">'
        f'<input type="hidden" name="lang" value="{locale}"><button class="btn q">{_e(t["find_go"])}</button></form>'
        f'<p><a href="/vehicle/find?lang={locale}">{_e(t["find_plate"])}</a></p></div></div>'
        f'<div class="demo"><div><h3>{_e(t["demo_pick"])}</h3><div class="picks">{picks}</div></div><div><h3>{_e(t["demo_phone"])}</h3>'
        f'<div class="phone"><div class="clock" aria-hidden="true">18:42</div><div class="note" id="note" role="status">{LOGO}<b>VizinhoAlert · {_e(t["demo_car"])}<time>{_e(t["demo_now"])}</time></b>'
        f'<span id="note-text">{_e(messages[DEMO[0]])}</span></div></div></div></div></div>'
        f'<section class="band" id="how"><div class="w how"><div><h2>{_e(t["how"])}</h2><ol class="steps">{steps}</ol></div>'
        f'<img class="shot" src="/static/app-{locale}.webp" width="780" height="1400" loading="lazy" alt="{_e(t["shot"])}"></div></section>'
        f'<section><div class="w what"><div><h2>{_e(t["what"])}</h2><p>{_e(t["what_lead"])}</p></div><ul class="types">{types}</ul></div></section>'
        f'<section class="band"><div class="w two"><div><h2>{_e(t["privacy"])}</h2><ul class="plain">{private}</ul><a href="/privacy?lang={locale}">{_e(t["privacy_link"])}</a></div>'
        f'<div class="groups"><h2>{_e(t["groups"])}</h2><p>{_e(t["groups_body"])}</p><a class="btn q" href="mailto:{_e(settings.PRIVACY_EMAIL)}?subject={subject}">{_e(t["groups_cta"])}</a></div></div></section>'
        f'<section id="faq"><div class="w faq"><h2>{_e(t["faq"])}</h2><div>{questions}</div></div></section></main>'
        f'<footer><div class="w"><span>{_e(t["footer"])}</span><a href="/privacy?lang={locale}">{_e(t["privacy_short"])}</a><a href="mailto:{_e(settings.PRIVACY_EMAIL)}">{_e(settings.PRIVACY_EMAIL)}</a></div></footer>'
        f'<script type="application/json" id="cfg">{json.dumps({k: messages[k] for k in DEMO}, ensure_ascii=False)}</script><script nonce="{nonce}">{SCRIPT}</script></body></html>'
    )
