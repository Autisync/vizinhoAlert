"""The public home page at /, in Portuguese and English. What it promises must match what the code does."""
import json

from app.core.config import settings
from app.core.i18n import ALERT_LABELS, ALERT_MESSAGES
from app.models.alert import ALERT_EXPIRY_DAYS
from app.web.brand import LOGO, TILE
from app.web.flags import CSS as FLAGS_CSS, language_links
from app.web.page import ALERT_ORDER, ALERT_TONE, ICONS, _e
from app.web.static_files import static_url
from app.web.webapp import app_script

COPY = {
    "pt": {
        "lang": "pt-PT", "other": "en",
        "title": "VizinhoAlert: um vizinho avisa-o se algo se passar com o seu carro",
        "description": "Cole um autocolante no carro. Quem vir as luzes acesas, uma janela aberta ou risco de reboque avisa-o num toque, sem saber o seu nome nem o seu número.",
        "nav_how": "Como funciona", "nav_faq": "Perguntas", "open": "Abrir a app",
        "h1": "Deixou as luzes acesas?",
        "lead": "Com o autocolante VizinhoAlert no carro, quem vir um problema avisa-o num toque, sem saber o seu nome nem o seu número.",
        "scene2": "Um vizinho repara.", "scene3": "E avisa-o num toque.",
        "scene3_sub": "Lê o código com a câmara do telemóvel, sem instalar nada. O aviso chega ao seu.",
        "hint": "Deslize para se aproximar",
        "cta": "Adicionar o meu carro",
        "find": ("Viu um problema", "num carro?"), "find_short": "Viu um problema num carro?", "find_label": "Código do autocolante",
        "find_help": "Escreva as seis letras e números do autocolante. Não precisa da app.",
        "find_go": "Avisar o dono", "find_plate": "Só vê a matrícula?",
        "demo_now": "agora", "demo_car": "Clio azul",
        "how": ("Três passos.", "Está pronto."),
        "steps": [
            ("Adicione o carro", "Abra a app no browser e dê um nome ao carro. Não pedimos o seu nome, telefone nem email."),
            ("Cole o autocolante", "Imprima-o em casa ou ative um já impresso. Fica por dentro do para-brisas, legível de fora."),
            ("Receba o aviso e responda", "A notificação chega ao seu telemóvel. Toque em «Vou a caminho» e quem avisou fica a saber."),
        ],
        "shots": {"inbox": "Caixa de avisos, com dois avisos recebidos", "sticker": "Autocolante pronto a imprimir", "add": "Adicionar um veículo", "web": "Página que o vizinho vê ao ler o código"},
        "what": ("Oito avisos.", "Nenhum insulto."), "what_lead": "Quem avisa escolhe um aviso já pronto. Ninguém pode escrever mensagens.", "prev": "Avisos anteriores", "next": "Mais avisos",
        "privacy": ("Privado para", "os dois lados."),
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
        "close": ("Da próxima vez,", "fica a saber."), "footer": "Avisos entre vizinhos, sem trocar contactos.", "privacy_short": "Privacidade",
    },
    "en": {
        "lang": "en", "other": "pt",
        "title": "VizinhoAlert: a neighbour tells you when something's up with your car",
        "description": "Put a sticker on your car. Anyone who sees the lights on, a window open or a towing risk can tell you in one tap, without knowing your name or number.",
        "nav_how": "How it works", "nav_faq": "Questions", "open": "Open the app",
        "h1": "Left your lights on?",
        "lead": "With a VizinhoAlert sticker on your car, anyone who spots a problem can tell you in one tap, without knowing your name or number.",
        "scene2": "A neighbour notices.", "scene3": "And tells you in one tap.",
        "scene3_sub": "They scan the code with their phone's camera, with nothing to install. The alert reaches yours.",
        "hint": "Scroll to walk closer",
        "cta": "Add my car",
        "find": ("Seen a problem", "with a car?"), "find_short": "Seen a problem with a car?", "find_label": "Sticker code",
        "find_help": "Type the six letters and numbers on the sticker. You don't need the app.",
        "find_go": "Alert the owner", "find_plate": "Only see the plate?",
        "demo_now": "now", "demo_car": "Blue Clio",
        "how": ("Three steps.", "You're set."),
        "steps": [
            ("Add your car", "Open the app in your browser and give your car a nickname. We don't ask for your name, phone number or email."),
            ("Put the sticker on", "Print it at home or activate a pre-printed one. It goes inside the windscreen, readable from outside."),
            ("Get the alert and answer", "The notification reaches your phone. Tap “On my way” and the person who alerted you finds out."),
        ],
        "shots": {"inbox": "Inbox with two alerts received", "sticker": "Sticker ready to print", "add": "Adding a vehicle", "web": "The page a neighbour sees after scanning"},
        "what": ("Eight alerts.", "No insults."), "what_lead": "People pick a ready-made alert. Nobody can write messages.", "prev": "Previous alerts", "next": "More alerts",
        "privacy": ("Private for", "both sides."),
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
        "close": ("Next time,", "you'll know."), "footer": "Neighbours alerting each other, no contact details shared.", "privacy_short": "Privacy",
    },
}

CSS = """
@font-face{font-family:SG;src:url(__FONT__) format("woff2");font-weight:700;font-display:swap}
:root{--bg:#1a1d23;--deep:#0d1016;--card:#22262e;--line:#3a414d;--fg:#f4f1ea;--muted:#b0b5bf;--info:#00d4ff;--warn:#ff9500;--urgent:#ff6b62;--ease:cubic-bezier(.2,0,0,1);color-scheme:dark}
*{box-sizing:border-box}@view-transition{navigation:auto}::view-transition-group(*){animation-duration:.32s;animation-timing-function:var(--ease)}html{scroll-behavior:smooth;interpolate-size:allow-keywords;scroll-padding-top:72px}body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-text-size-adjust:100%}
h1,h2,h3,.big{font-family:SG,system-ui,sans-serif;font-weight:700;margin:0}h1,h2,.big{font-size:clamp(46px,8vw,112px);line-height:.94;letter-spacing:-.045em}h2{font-size:clamp(40px,6vw,84px)}.close h2{font-size:clamp(46px,8vw,112px)}h2 span{display:block}h2 span+span{color:var(--info)}h3{font-size:20px;line-height:1.3;letter-spacing:-.01em}
p{margin:0}a{color:var(--info)}:focus-visible{outline:3px solid var(--info);outline-offset:3px;border-radius:6px}.w{max-width:1240px;margin:0 auto;padding:0 32px}.muted{color:var(--muted)}section>.w{padding-top:112px;padding-bottom:112px}section.what>.w{padding-bottom:0}section.what{padding-bottom:92px}section.band{background:var(--deep)}
header{position:fixed;z-index:5;inset:0 0 auto;background:linear-gradient(rgba(13,16,22,.88),rgba(13,16,22,.62) 62%,transparent)}header .w{display:flex;align-items:center;gap:28px;padding-top:14px;padding-bottom:22px}.brand{margin-right:auto}.logo{display:block;height:42px;width:auto}header a.n{color:var(--fg);text-decoration:none;font-size:16px;transition:color .2s}header a.n:hover{color:var(--info)}
.btn{display:inline-block;background:var(--info);color:#08222a;border:0;border-radius:12px;padding:15px 24px;font-family:inherit;font-weight:600;font-size:17px;line-height:1.3;text-decoration:none;cursor:pointer;transition:background .15s var(--ease),transform .15s var(--ease)}.btn:hover{background:#5ce3ff}.btn:active{transform:scale(.97)}.btn.s{padding:10px 16px;font-size:15px;white-space:nowrap}.btn.q{background:none;color:var(--fg);box-shadow:inset 0 0 0 1.5px var(--line)}.btn.q:hover{background:var(--card)}
.walk{position:relative;height:420vh;background:var(--deep)}.stage{position:sticky;top:0;height:100vh;height:100svh;overflow:hidden}.stage picture,.stage img,.stage canvas{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:80% 50%;display:block}
.shade{position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,11,16,.86),rgba(8,11,16,.5) 42%,transparent 68%),linear-gradient(transparent 70%,rgba(8,11,16,.5))}
.scene{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;padding-top:60px;padding-bottom:40px;will-change:opacity,transform}.scene .big,.scene h1{max-width:7.2em;text-wrap:balance}.scene p{font-size:20px;max-width:27em;margin:26px 0 30px}.js .scene+.scene{opacity:0;visibility:hidden}.acts{display:flex;flex-wrap:wrap;align-items:center;gap:14px 26px}.acts a:not(.btn){color:var(--fg);text-underline-offset:4px}
.hint{position:absolute;left:0;right:0;bottom:22px;text-align:center;font-size:15px;color:var(--fg);transition:opacity .3s}.hint::after{content:"";display:block;width:10px;height:10px;margin:6px auto 0;border:solid var(--info);border-width:0 2.5px 2.5px 0;transform:rotate(45deg)}html:not(.js) .hint{display:none}html:not(.js) .walk{height:auto}html:not(.js) .scene+.scene{display:none}
.note{display:grid;grid-template-columns:40px 1fr;gap:2px 12px;width:min(100%,370px);background:rgba(244,241,234,.96);color:#1a1d23;border-radius:20px;padding:13px 15px;font-size:16px;line-height:1.35;margin-bottom:28px;will-change:transform}.note svg{grid-row:1/3;border-radius:9px}.note b{display:flex;justify-content:space-between;gap:8px;font-size:14px}.note time{font-weight:400;color:#5c626d}
.find{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:64px;align-items:end}.find form{display:flex;gap:10px;margin:18px 0 14px}.find input{flex:1;min-width:0;background:var(--deep);border:1.5px solid var(--line);border-radius:12px;padding:12px 16px;color:var(--fg);font:700 22px/1.3 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.12em;text-transform:uppercase}.find input::placeholder{color:#767d89}
.head{display:flex;justify-content:space-between;align-items:flex-end;gap:24px 48px;flex-wrap:wrap}.head p{max-width:24em;font-size:19px}.arrows{display:flex;gap:10px;margin-top:18px}.arrows button{width:52px;height:52px;border-radius:50%;border:1.5px solid var(--line);background:none;color:var(--fg);cursor:pointer;transition:background .15s var(--ease),transform .15s var(--ease)}.arrows button:hover{background:var(--card)}.arrows button:active{transform:scale(.94)}.arrows svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round;display:block;margin:auto}html:not(.js) .arrows{display:none}
.cards{list-style:none;margin:52px 0 0;padding:4px max(32px,calc((100vw - 1176px)/2)) 20px;display:flex;gap:20px;overflow-x:auto;scroll-snap-type:x proximity;scroll-padding-left:max(32px,calc((100vw - 1176px)/2));scrollbar-width:thin;scrollbar-color:var(--line) transparent}.cards li{flex:0 0 min(300px,76vw);scroll-snap-align:start}.cards img{display:block;width:100%;height:auto;aspect-ratio:4/5;object-fit:cover;border-radius:20px;background:var(--card)}.cards picture{display:block;overflow:hidden;border-radius:20px}.cards img{transition:transform .6s var(--ease)}@media (hover:hover){.cards li:hover img{transform:scale(1.04)}}.cards h3{display:flex;align-items:center;gap:10px;margin:18px 0 4px}.cards p{color:var(--muted);font-size:16px}
svg.i{width:24px;height:24px;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex:none}.warn svg.i{stroke:var(--warn)}.info svg.i{stroke:var(--info)}.urgent svg.i{stroke:var(--urgent)}
.how{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:72px;align-items:center}ol.steps{list-style:none;counter-reset:s;margin:52px 0 40px;padding:0;display:grid;gap:30px}ol.steps li{counter-increment:s;display:grid;grid-template-columns:48px 1fr;column-gap:16px}ol.steps li::before{content:counter(s);grid-row:1/3;font:700 40px/1 SG,system-ui,sans-serif;color:var(--info)}ol.steps p{color:var(--muted);margin-top:4px;max-width:32em}
.mix{position:relative;height:760px}.mix img{position:absolute;background:var(--bg);width:46%;height:auto;border:7px solid var(--fg);border-radius:26px;will-change:transform}.mix img:nth-child(1){left:0;top:40px}.mix img:nth-child(2){right:0;top:0}.mix img:nth-child(3){left:6%;top:430px;width:40%}.mix img:nth-child(4){right:4%;top:400px;width:42%}
.two{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:72px;align-items:end}ul.plain{list-style:none;padding:0;margin:44px 0 28px;display:grid;gap:16px;max-width:36em}ul.plain li{padding-left:34px;position:relative}ul.plain li::before{content:"";position:absolute;left:2px;top:.42em;width:14px;height:7px;border:solid var(--info);border-width:0 0 2.5px 2.5px;transform:rotate(-45deg)}.groups h3{font-size:28px;line-height:1.15;letter-spacing:-.02em}.groups p{color:var(--muted);margin:14px 0 22px}
.faq{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:56px}.faq h2{font-size:clamp(36px,4.4vw,60px);line-height:1}details{border-bottom:1px solid var(--line)}details::details-content{height:0;overflow:clip;opacity:0;transition:height .32s var(--ease),opacity .32s var(--ease),content-visibility .32s allow-discrete}details[open]::details-content{height:auto;opacity:1}summary{cursor:pointer;padding:19px 36px 19px 0;font-weight:600;font-size:18px;list-style:none;position:relative}summary::-webkit-details-marker{display:none}summary::after{content:"+";position:absolute;right:6px;top:13px;font:400 26px/1.3 system-ui;color:var(--info);transition:transform .32s var(--ease)}details[open] summary::after{transform:rotate(45deg)}details p{color:var(--muted);padding:0 36px 20px 0}
.close .w{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:36px}
footer .w{display:flex;flex-wrap:wrap;gap:12px 28px;padding-top:32px;padding-bottom:40px;color:var(--muted);font-size:15px}footer span{margin-right:auto}footer a{color:var(--muted)}footer{background:var(--deep)}
@media (max-width:900px){.find,.how,.two,.faq{grid-template-columns:minmax(0,1fr);gap:44px}section>.w{padding-top:80px;padding-bottom:80px}header a.n.h{display:none}header .w{gap:18px}.mix{width:100%;max-width:520px}}
@media (max-aspect-ratio:4/5){.walk{height:360vh}.stage img{object-position:50% 50%}.shade{background:linear-gradient(rgba(8,11,16,.9),rgba(8,11,16,.62) 40%,transparent 60%,transparent 74%,rgba(8,11,16,.85))}.scene{justify-content:flex-start;padding-top:96px;padding-bottom:84px}.scene p{font-size:18px;margin:18px 0 22px}.scene .acts{margin-top:auto}.scene:has(.note){padding-bottom:36px}.scene .note{margin:auto 0 18px}.scene .note+.acts{margin-top:0}}
@media (max-aspect-ratio:4/5) and (max-height:740px){.scene:has(.note) p{display:none}}
@media (max-width:480px){.w{padding-left:20px;padding-right:20px}.cards{padding-left:20px;padding-right:20px;scroll-padding-left:20px}.find form{flex-wrap:wrap}.find .btn{width:100%}.logo{height:30px}header .w{gap:8px}header .langs>*{width:38px}.btn.s{padding:10px 12px}.mix{height:640px}.mix img{border-width:5px;border-radius:20px}.mix img:nth-child(3){top:345px}.mix img:nth-child(4){top:325px}}
@media (max-width:380px){.logo{height:25px}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{animation:none!important;transition:none!important}.walk{height:auto}.hint,.scene+.scene{display:none!important}@view-transition{navigation:none}}
"""

# The opening: pictures of scripts/landing-scene painted on a canvas as the visitor scrolls. They come in one file
# that says where the sticker is in each, so the page can move smoothly from one picture to the next.
SCRIPT = """
(function(){
var doc=document.documentElement,still=matchMedia('(prefers-reduced-motion:reduce)').matches,$=function(q){return document.querySelector(q)};
var row=$('.cards');
document.querySelectorAll('.arrows button').forEach(function(b){b.addEventListener('click',function(){row.scrollBy({left:Number(b.value)*row.clientWidth*.7,behavior:still?'auto':'smooth'})})});
// Fetch the app once someone reaches for it, so it opens sooner.
var app=__APP__,near=function(e){var a=e.target.closest&&e.target.closest('a[href="/app/"]');if(!a||!app)return;var l=document.createElement('link');l.rel='prefetch';l.as='script';l.href=app;document.head.appendChild(l);app=''};
addEventListener('pointerover',near,{passive:true});addEventListener('touchstart',near,{passive:true});addEventListener('focusin',near);
var poster=$('.stage img'),save=navigator.connection&&navigator.connection.saveData;
if(still||save||!window.createImageBitmap||!window.ReadableStream)return;
function begin(){
// The browser picks the .avif poster only if it can show that kind, and the walk is made of them.
if(!/\\.avif/.test(poster.currentSrc))return;
doc.classList.add('js');
var walk=$('.walk'),cv=$('#walk'),ctx=cv.getContext('2d',{alpha:false}),scenes=walk.querySelectorAll('.scene'),hint=walk.querySelector('.hint'),note=walk.querySelector('.note'),drift=document.querySelectorAll('.mix img'),mix=$('.mix');
var tall=/phone/.test(poster.currentSrc),about=null,blobs=[],maps=[],busy=0,at=0,mixAt=null,last=0,running=false,dirty=true,W=poster.naturalWidth,H=poster.naturalHeight;
function clamp(v){return v<0?0:v>1?1:v}
function size(){var d=Math.min(devicePixelRatio||1,tall?2:1.5),w=Math.round(cv.clientWidth*d),h=Math.round(cv.clientHeight*d);if(w!==cv.width||h!==cv.height){cv.width=w;cv.height=h;ctx.imageSmoothingQuality='high';dirty=true}}
function where(p){var a=about.at,i=0;while(i<a.length-2&&a[i+1]<=p)i++;var f=clamp((p-a[i])/(a[i+1]-a[i])),c=about.code[i],n=about.code[i+1],k=Math.pow((n[2]-n[0])/(c[2]-c[0]),f);
  // middle of the sticker and its size at this exact point of the walk
  var w=(c[2]-c[0])*k,h=(c[3]-c[1])*Math.pow((n[3]-n[1])/(c[3]-c[1]),f),x=(c[0]+c[2])/2*(1-f)+(n[0]+n[2])/2*f,y=(c[1]+c[3])/2*(1-f)+(n[1]+n[3])/2*f;
  return {i:i,f:f,x:x,y:y,w:w,h:h}}
function put(i,t,box,alpha){var c=about.code[i],k=t.w/(c[2]-c[0]),w=box.w*k,h=box.h*k;ctx.globalAlpha=alpha;ctx.drawImage(maps[i]||poster,box.x+t.x*box.w-(c[0]+c[2])/2*w,box.y+t.y*box.h-(c[1]+c[3])/2*h,w,h)}
function paint(p){
  if(!about)return;
  var t=where(p),s=Math.max(cv.width/W,cv.height/H),box={w:W*s,h:H*s};box.x=(cv.width-box.w)*(tall?.5:.8);box.y=(cv.height-box.h)/2;
  var i=t.i;while(i>0&&!maps[i])i--;
  put(i,t,box,1);if(i===t.i&&maps[i+1]&&t.f>.3)put(i+1,t,box,ease(clamp((t.f-.3)/.4))); // a short blend, so a picture at rest is sharp
  var b=clamp((p-.84)/.1);
  if(b>0){ // the phone's camera finds the code
    var e=1-Math.pow(1-b,3),g=(.012+(1-e)*.05)*box.w,l=box.x+(t.x-t.w/2)*box.w-g,o=box.x+(t.x+t.w/2)*box.w+g,u=box.y+(t.y-t.h/2)*box.h-g,d=box.y+(t.y+t.h/2)*box.h+g,c=(o-l)*.16;
    ctx.globalAlpha=e;ctx.strokeStyle='#00d4ff';ctx.lineWidth=Math.max(3,box.w*.0036);ctx.lineCap=ctx.lineJoin='round';ctx.beginPath();
    [[l,u,1,1],[o,u,-1,1],[o,d,-1,-1],[l,d,1,-1]].forEach(function(q){ctx.moveTo(q[0]+c*q[2],q[1]);ctx.lineTo(q[0],q[1]);ctx.lineTo(q[0],q[1]+c*q[3])});ctx.stroke();
  }
  ctx.globalAlpha=1;
}
// Only the pictures around the visitor are kept unpacked (and a few far apart, for fast scrolling).
function unpack(){
  if(!about)return;var t=where(at),want=[];
  for(var d=0;d<9;d++){want.push(t.i+1+d);if(d<7)want.push(t.i-d)}
  about.order.slice(0,7).forEach(function(i){want.push(i)});
  maps.forEach(function(m,i){if(m&&want.indexOf(i)<0){if(m.close)m.close();maps[i]=null}});
  for(var k=0;k<want.length&&busy<3;k++)(function(i){
    if(!blobs[i]||maps[i]||blobs[i].busy)return;var blob=blobs[i];blob.busy=true;busy++;
    createImageBitmap(blob).catch(function(){var im=new Image(),u=URL.createObjectURL(blob);im.src=u;return im.decode().then(function(){URL.revokeObjectURL(u);return im})})
      .then(function(m){maps[i]=m;dirty=true},function(){blobs[i]=null}).then(function(){blob.busy=false;busy--;run()});
  })(want[k]);
}
function load(){
  fetch(walk.dataset[tall?'phone':'wide'],{priority:'low'}).then(function(r){
    if(!r.ok)throw 0;
    var reader=r.body.getReader(),parts=[],have=0,next=0,start=0;
    function take(n){ // the first n bytes that have arrived
      var out=new Uint8Array(n),o=0;while(o<n){var p=parts[0],m=Math.min(p.length,n-o);out.set(p.subarray(0,m),o);o+=m;if(m===p.length)parts.shift();else parts[0]=p.subarray(m)}have-=n;return out}
    return (function pull(){return reader.read().then(function(x){
      if(x.value){parts.push(x.value);have+=x.value.length}
      if(!start&&have>=4)start=new DataView(take(4).buffer).getUint32(0,true);
      if(start&&!about&&have>=start)about=JSON.parse(new TextDecoder().decode(take(start)));
      while(about&&next<about.size.length&&have>=about.size[next]){blobs[about.order[next]]=new Blob([take(about.size[next])],{type:'image/avif'});next++}
      dirty=true;run();if(!x.done)return pull()})})()
  }).catch(function(){});
}
function band(p,a,b,c,d){return ease(p<a||p>d?0:p<b?(p-a)/(b-a):p>c?(d-p)/(d-c):1)}
function ease(v){return v*v*(3-2*v)}
function show(el,v,shift){el.style.opacity=v;el.style.visibility=v>.01?'visible':'hidden';el.style.transform='translate3d(0,'+shift.toFixed(2)+'px,0)'}
function frame(now){
  // Follow the scroll with the same feel on 60 and 120 Hz screens.
  var dt=Math.min(64,now-last||16),r=walk.getBoundingClientRect(),m=mix.getBoundingClientRect(),follow=1-Math.exp(-dt/85);last=now;
  var want=clamp(-r.top/(r.height-innerHeight)),moved=Math.abs(want-at)>.00005;
  at=moved?at+(want-at)*follow:want;
  if((moved||dirty)&&r.bottom>-50){
    dirty=false;paint(at);unpack();
    var a=band(at,-1,0,.2,.32),b=band(at,.36,.44,.6,.68),c=band(at,.78,.88,2,3),n=ease(clamp((at-.88)/.08));
    show(scenes[0],a,(a-1)*40);show(scenes[1],b,at<.52?(1-b)*40:(b-1)*40);show(scenes[2],c,(1-c)*40);
    hint.style.opacity=at<.04?1:0;note.style.opacity=n;note.style.transform='translate3d(0,'+((1-n)*-34).toFixed(2)+'px,0)';
  }
  var q=Math.max(-1.2,Math.min(1.2,(m.top+m.height/2-innerHeight/2)/innerHeight)),sway=false;
  if(mixAt===null)mixAt=q;sway=Math.abs(q-mixAt)>.0005;mixAt=sway?mixAt+(q-mixAt)*follow:q;
  if(sway||!drift[0].style.transform)drift.forEach(function(d){d.style.transform='translate3d(0,'+(mixAt*Number(d.dataset.drift)*Math.min(1,mix.clientWidth/540)).toFixed(2)+'px,0)'});
  if(moved||sway||dirty)requestAnimationFrame(frame);else running=false;
}
function run(){if(!running){running=true;last=performance.now();requestAnimationFrame(frame)}}
size();addEventListener('scroll',run,{passive:true});addEventListener('resize',function(){size();run()});run();
load();
}
// The page itself comes first; the walk loads after it.
function go(){poster.decode?poster.decode().then(begin,begin):begin()}
if(document.readyState==='complete')go();else addEventListener('load',go);
})();
"""
DRIFT = {"inbox": -50, "sticker": 70, "add": 90, "web": -80}


def _icon(kind: str) -> str:
    return f'<svg class="i" viewBox="0 0 24 24" aria-hidden="true">{ICONS[kind]}</svg>'


def _picture(name: str, width: int, height: int, alt: str) -> str:
    return (f'<picture><source type="image/avif" srcset="{static_url(name + ".avif")}"><img src="{static_url(name + ".webp")}" '
            f'width="{width}" height="{height}" loading="lazy" decoding="async" alt="{_e(alt)}"></picture>')


def _two(lines: tuple) -> str:
    return "<h2>" + " ".join(f"<span>{_e(line)}</span>" for line in lines) + "</h2>"


def home_page(locale: str, nonce: str) -> str:
    t, labels, messages = COPY[locale], ALERT_LABELS[locale], ALERT_MESSAGES[locale]
    app = "/app/"
    steps = "".join(f"<li><h3>{_e(a)}</h3><p>{_e(b)}</p></li>" for a, b in t["steps"])
    cards = "".join(
        f'<li class="{ALERT_TONE[k]}">{_picture(f"alerts/{k}", 560, 700, "")}'
        f'<h3>{_icon(k)}{_e(labels[k])}</h3><p>{_e(messages[k])}</p></li>'
        for k in ALERT_ORDER
    )
    arrows = "".join(
        f'<button type="button" value="{v}" aria-label="{_e(t[name])}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg></button>'
        for v, name, d in ((-1, "prev", "M19 12H5M11 6l-6 6 6 6"), (1, "next", "M5 12h14M13 6l6 6-6 6"))
    )
    shots = "".join(
        f'<img src="{static_url(f"shots/{name}-{locale}.webp")}" width="520" height="933" loading="lazy" decoding="async" data-drift="{DRIFT[name]}" alt="{_e(alt)}">'
        for name, alt in t["shots"].items()
    )
    private = "".join(f"<li>{_e(item.format(days=ALERT_EXPIRY_DAYS))}</li>" for item in t["privacy_items"])
    questions = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a)}</p></details>" for q, a in t["questions"])
    subject = t["groups_subject"].replace(" ", "%20")
    site = settings.QR_CODE_BASE_URL.rsplit("/", 1)[0]
    script = SCRIPT.replace("__APP__", json.dumps(app_script()))
    css = CSS.replace("__FONT__", static_url("space-grotesk-700.woff2")) + FLAGS_CSS
    walk = {name: {kind: static_url(f"walk/{name}.{kind}") for kind in ("avif", "webp", "bin")} for name in ("wide", "phone")}
    return (
        f'<!doctype html><html lang="{t["lang"]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{_e(t["title"])}</title><meta name="description" content="{_e(t["description"])}"><meta name="theme-color" content="#0d1016">'
        f'<link rel="canonical" href="{site}/?lang={locale}"><link rel="alternate" hreflang="pt" href="{site}/?lang=pt"><link rel="alternate" hreflang="en" href="{site}/?lang=en">'
        f'<meta property="og:title" content="{_e(t["title"])}"><meta property="og:description" content="{_e(t["description"])}"><meta property="og:type" content="website">'
        f'<meta property="og:image" content="{site}/static/share.jpg"><meta name="twitter:card" content="summary_large_image"><link rel="icon" href="/app/favicon.svg" type="image/svg+xml"><link rel="alternate icon" href="/app/favicon.ico"><link rel="apple-touch-icon" href="/app/icon-180.png"><link rel="preload" href="{static_url("space-grotesk-700.woff2")}" as="font" type="font/woff2" crossorigin>'
        f'<style nonce="{nonce}">{css}</style></head><body>'
        f'<header><div class="w"><a class="brand" href="/?lang={locale}">{LOGO}</a><a class="n h" href="#how">{_e(t["nav_how"])}</a>'
        f'<a class="n h" href="#faq">{_e(t["nav_faq"])}</a>{language_links(locale, "/?lang=" + t["other"])}<a class="btn s" href="{app}">{_e(t["open"])}</a></div></header><main>'
        f'<div class="walk" data-wide="{walk["wide"]["bin"]}" data-phone="{walk["phone"]["bin"]}"><div class="stage"><picture><source media="(max-aspect-ratio:4/5)" type="image/avif" srcset="{walk["phone"]["avif"]}"><source media="(max-aspect-ratio:4/5)" srcset="{walk["phone"]["webp"]}">'
        f'<source type="image/avif" srcset="{walk["wide"]["avif"]}"><img src="{walk["wide"]["webp"]}" alt="" fetchpriority="high"></picture>'
        f'<canvas id="walk" aria-hidden="true"></canvas><div class="shade"></div>'
        f'<div class="scene w"><h1>{_e(t["h1"])}</h1><p>{_e(t["lead"])}</p><div class="acts"><a class="btn" href="{app}">{_e(t["cta"])}</a><a href="#find">{_e(t["find_short"])}</a></div></div>'
        f'<div class="scene w"><div class="big">{_e(t["scene2"])}</div></div>'
        f'<div class="scene w"><div class="big">{_e(t["scene3"])}</div><p>{_e(t["scene3_sub"])}</p>'
        f'<div class="note">{TILE}<b>VizinhoAlert · {_e(t["demo_car"])}<time>{_e(t["demo_now"])}</time></b><span>{_e(messages["lights_on"])}</span></div>'
        f'<div class="acts"><a class="btn" href="{app}">{_e(t["cta"])}</a></div></div>'
        f'<div class="hint" aria-hidden="true">{_e(t["hint"])}</div></div></div>'
        f'<section id="find"><div class="w find">{_two(t["find"])}<div><p class="muted" id="find-help">{_e(t["find_help"])}</p><form action="/vehicle/find" method="get">'
        f'<input name="code" required maxlength="20" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="K7M 4QX" aria-label="{_e(t["find_label"])}" aria-describedby="find-help">'
        f'<input type="hidden" name="lang" value="{locale}"><button class="btn">{_e(t["find_go"])}</button></form>'
        f'<a href="/vehicle/find?lang={locale}">{_e(t["find_plate"])}</a></div></div></section>'
        f'<section class="band what"><div class="w head">{_two(t["what"])}<div><p>{_e(t["what_lead"])}</p><div class="arrows">{arrows}</div></div></div><ul class="cards" tabindex="0" aria-label="{_e(" ".join(t["what"]))}">{cards}</ul></section>'
        f'<section id="how"><div class="w how"><div>{_two(t["how"])}<ol class="steps">{steps}</ol><a class="btn" href="{app}">{_e(t["cta"])}</a></div><div class="mix">{shots}</div></div></section>'
        f'<section class="band"><div class="w two"><div>{_two(t["privacy"])}<ul class="plain">{private}</ul><a href="/privacy?lang={locale}">{_e(t["privacy_link"])}</a></div>'
        f'<div class="groups"><h3>{_e(t["groups"])}</h3><p>{_e(t["groups_body"])}</p><a class="btn q" href="mailto:{_e(settings.PRIVACY_EMAIL)}?subject={subject}">{_e(t["groups_cta"])}</a></div></div></section>'
        f'<section id="faq"><div class="w faq"><h2>{_e(t["faq"])}</h2><div>{questions}</div></div></section>'
        f'<section class="band close"><div class="w">{_two(t["close"])}<a class="btn" href="{app}">{_e(t["cta"])}</a></div></section></main>'
        f'<footer><div class="w"><span>{_e(t["footer"])}</span><a href="/privacy?lang={locale}">{_e(t["privacy_short"])}</a><a href="mailto:{_e(settings.PRIVACY_EMAIL)}">{_e(settings.PRIVACY_EMAIL)}</a></div></footer>'
        f'<script nonce="{nonce}">{script}</script></body></html>'
    )
