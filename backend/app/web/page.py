"""
HTML for the web scan page. Plain server-rendered HTML with one small inline script
(under a CSP nonce): fast on a weak mobile connection, no framework, no trackers.
"""
import html
import json
from typing import Optional

from app.core.i18n import ALERT_LABELS, WEB
from app.web.privacy import privacy_body

ALERT_ORDER = [
    "lights_on", "window_open", "alarm_triggered", "towing_risk",
    "obstruction", "parking_issue", "damage_spotted", "general",
]
ALERT_TONE = {
    "lights_on": "warn", "window_open": "info", "alarm_triggered": "urgent", "towing_risk": "urgent",
    "obstruction": "warn", "parking_issue": "warn", "damage_spotted": "urgent", "general": "info",
}
# 24x24 stroke icons (drawn for this page).
ICONS = {
    "lights_on": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z"/>',
    "window_open": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 12h16M12 4v16"/>',
    "alarm_triggered": '<path d="M7 18v-6a5 5 0 0 1 10 0v6M5 18h14M12 3v1M4.2 7.2l.8.8M19.8 7.2l-.8.8M10 21h4"/>',
    "towing_risk": '<path d="M2 16V8h11v8M13 11h4l3 3v2h-2M9 16h5"/><circle cx="6.5" cy="17" r="2"/><circle cx="16.5" cy="17" r="2"/>',
    "obstruction": '<circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/>',
    "parking_issue": '<rect x="4" y="3" width="16" height="18" rx="3"/><path d="M10 17V7h3a3 3 0 0 1 0 6h-3"/>',
    "damage_spotted": '<path d="M12 3l9.5 17h-19z"/><path d="M12 10v4M12 17.5v.01"/>',
    "general": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 8 3 8H3s3-1 3-8M10 20a2 2 0 0 0 4 0"/>',
}
LOGO = (
    '<svg viewBox="0 0 64 64" width="40" height="40" aria-hidden="true">'
    '<rect width="64" height="64" rx="14" fill="#1a1d23"/>'
    '<path d="M23 20a13 13 0 0 1 18 0" fill="none" stroke="#00d4ff" stroke-width="3.5" stroke-linecap="round"/>'
    '<path d="M27 25a7 7 0 0 1 10 0" fill="none" stroke="#00d4ff" stroke-width="3.5" stroke-linecap="round"/>'
    '<rect x="17" y="33" width="30" height="12" rx="4" fill="#f4f1ea"/>'
    '<path d="M21 33l3-5h16l3 5" fill="none" stroke="#f4f1ea" stroke-width="2.5" stroke-linejoin="round"/>'
    '<circle cx="23" cy="39" r="2" fill="#ff9500"/><circle cx="41" cy="39" r="2" fill="#ff9500"/>'
    '<rect x="19" y="44" width="5" height="5" rx="1.5" fill="#f4f1ea"/><rect x="40" y="44" width="5" height="5" rx="1.5" fill="#f4f1ea"/>'
    '</svg>'
)

CSS = """
:root{--bg:#1a1d23;--card:#22262e;--line:#343a45;--fg:#f4f1ea;--muted:#a3a8b3;--info:#00d4ff;--warn:#ff9500;--urgent:#ff3b30;--ok:#34c759;color-scheme:dark}
*{box-sizing:border-box}html,body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:520px;margin:0 auto;padding:20px 16px 40px}
header{display:flex;align-items:center;gap:12px;margin-bottom:20px}
header .brand{font-weight:700;font-size:18px;letter-spacing:.2px}
header a.lang{margin-left:auto;color:var(--muted);font-size:14px;text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:6px 12px}
h1{font-size:26px;line-height:1.15;margin:0 0 8px;text-wrap:balance}
p.lead{color:var(--muted);margin:0 0 18px}
.car{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px;margin-bottom:16px}
.car b{display:block;font-size:13px;color:var(--muted);font-weight:500}
.note{border-left:3px solid var(--info);padding:10px 12px;background:rgba(0,212,255,.08);border-radius:8px;margin-bottom:16px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
button.alert{appearance:none;display:flex;flex-direction:column;align-items:flex-start;gap:10px;min-height:96px;padding:14px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--fg);font-family:inherit;font-weight:600;font-size:15px;line-height:1.2;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent}
button.alert svg{width:26px;height:26px;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
button.alert.warn svg{stroke:var(--warn)}button.alert.info svg{stroke:var(--info)}button.alert.urgent svg{stroke:var(--urgent)}
button.alert:active{transform:scale(.98)}button.alert:focus-visible{outline:2px solid var(--info);outline-offset:2px}
button.alert[disabled]{opacity:.5}
label.loc{display:flex;gap:10px;align-items:center;margin:16px 2px;color:var(--muted);font-size:15px}
label.loc input{width:20px;height:20px;accent-color:var(--info)}
.msg{border-radius:12px;padding:12px 14px;margin:14px 0;background:rgba(255,59,48,.12);border:1px solid rgba(255,59,48,.4)}
.done{text-align:left}.done .tick{width:56px;height:56px;border-radius:50%;background:rgba(52,199,89,.15);display:grid;place-items:center;margin-bottom:12px}
.done.failed .tick{display:none}
.status{display:flex;gap:10px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin-top:14px}
.dot{width:10px;height:10px;border-radius:50%;background:var(--muted);flex:none}.dot.live{animation:p 1.4s infinite}
.status.ok .dot{background:var(--ok);animation:none}
@keyframes p{50%{opacity:.25}}@media (prefers-reduced-motion:reduce){.dot.live{animation:none}}
footer{margin-top:28px;color:var(--muted);font-size:13px;display:grid;gap:8px}
footer a,p.hint a{color:var(--info)}
form.code{display:flex;gap:10px;margin:8px 0 0}input.text{flex:1;min-width:0;width:100%;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;color:var(--fg);font:600 18px/1.3 system-ui,sans-serif;text-transform:uppercase;letter-spacing:1px}
button.go{background:var(--info);color:#08222a;border:0;border-radius:12px;padding:12px 18px;font:600 16px/1.3 system-ui,sans-serif;cursor:pointer}
p.hint{color:var(--muted);font-size:14px;margin:8px 0 12px}
h2{font-size:18px;margin:24px 0 8px}ul{padding-left:20px;margin:0}ul li{margin:6px 0}
ol.steps{padding-left:20px;color:var(--fg)}ol.steps li{margin:6px 0}
[hidden]{display:none!important}
"""

SCRIPT = """
(function(){
var cfg=JSON.parse(document.getElementById('cfg').textContent);
var form=document.getElementById('pick'),msg=document.getElementById('msg'),done=document.getElementById('done'),st=document.getElementById('st'),stt=document.getElementById('st-text');
var KEY='va-alert-'+cfg.token;
function show(t){msg.textContent=t;msg.hidden=false}
function lock(on){form.querySelectorAll('button').forEach(function(b){b.disabled=on})}
function setStatus(s){
  var t=cfg.t[s]||cfg.t.waiting;stt.textContent=t;
  var final=(s==='acknowledged'||s==='resolved'||s==='flagged'||s==='expired');
  st.classList.toggle('ok',s==='acknowledged'||s==='resolved');
  st.querySelector('.dot').classList.toggle('live',!final);
  return s==='resolved'||s==='flagged'||s==='expired';
}
function setDelivery(d,s){
  var answered=(s==='acknowledged'||s==='resolved'||s==='flagged'),failed=(d==='failed'&&!answered);
  done.classList.toggle('failed',failed);
  document.getElementById('sent-title').textContent=failed?cfg.t.failed_title:(d==='sent'||d==='emailed'||answered?cfg.t.sent_title:cfg.t.pending_title);
  document.getElementById('sent-lead').textContent=answered?'':(cfg.t['delivery_'+d]||cfg.t.delivery_pending);
}
var polls=0;
function poll(key){
  fetch(cfg.statusUrl+key,{headers:{'Accept':'application/json'}}).then(function(r){return r.ok?r.json():null}).then(function(j){
    if(!j){return}
    setDelivery(j.delivery,j.status);remember(key,j.delivery,j.status);
    if(setStatus(j.status))return;
    if(++polls<180)setTimeout(function(){poll(key)},polls<12?5000:10000);
  }).catch(function(){setTimeout(function(){poll(key)},10000)});
}
var savedAt=Date.now();
function remember(key,d,s){try{localStorage.setItem(KEY,JSON.stringify({key:key,delivery:d,status:s,at:savedAt}))}catch(e){}}
function finished(key,delivery,status){form.hidden=true;done.hidden=false;setDelivery(delivery,status);if(status)setStatus(status);window.scrollTo(0,0);poll(key)}
try{var saved=JSON.parse(localStorage.getItem(KEY)||'null');if(saved&&Date.now()-saved.at<3*3600e3){savedAt=saved.at;finished(saved.key,saved.delivery,saved.status)}}catch(e){}
function send(type,coords){
  var body={alert_type:type};if(coords){body.latitude=+coords.latitude.toFixed(3);body.longitude=+coords.longitude.toFixed(3)}
  fetch(cfg.alertUrl,{method:'POST',headers:{'Content-Type':'application/json','Accept':'application/json'},credentials:'same-origin',body:JSON.stringify(body)})
  .then(function(r){return r.json().then(function(j){return{ok:r.ok,status:r.status,j:j}})})
  .then(function(res){
    lock(false);
    if(res.ok){savedAt=Date.now();remember(res.j.status_key,res.j.delivery,res.j.status);finished(res.j.status_key,res.j.delivery,res.j.status);return}
    var code=res.j&&res.j.code;show(cfg.t['err_'+code]||(res.status===429?cfg.t.err_rate:cfg.t.err_generic));
  }).catch(function(){lock(false);show(cfg.t.err_generic)});
}
form.addEventListener('click',function(e){
  var b=e.target.closest('button.alert');if(!b)return;
  msg.hidden=true;lock(true);
  var want=document.getElementById('loc').checked;
  if(want&&navigator.geolocation){
    navigator.geolocation.getCurrentPosition(function(p){send(b.value,p.coords)},function(){send(b.value,null)},{enableHighAccuracy:false,timeout:6000,maximumAge:120000});
  }else{send(b.value,null)}
});
})();
"""


def _e(text: Optional[str]) -> str:
    return html.escape(text or "", quote=True)


def _shell(t: dict, title: str, body: str, nonce: str, switch_href: str) -> str:
    return (
        f'<!doctype html><html lang="{t["lang"]}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<meta name="robots" content="noindex"><meta name="theme-color" content="#1a1d23">'
        f'<title>{_e(title)} · VizinhoAlert</title><style nonce="{nonce}">{CSS}</style></head><body><main>'
        f'<header>{LOGO}<span class="brand">VizinhoAlert</span>'
        f'<a class="lang" href="{_e(switch_href)}">{_e(t["switch"])}</a></header>'
        f'{body}'
        f'<footer><span>{_e(t["footer"])}</span><a href="/">{_e(t["get_sticker"])}</a>'
        f'<a href="/privacy?lang={"pt" if t["lang"].startswith("pt") else "en"}">{_e(t["privacy"])}</a></footer>'
        '</main></body></html>'
    )


def _alert_buttons(locale: str) -> str:
    labels = ALERT_LABELS[locale]
    return "".join(
        f'<button class="alert {ALERT_TONE[k]}" type="button" value="{k}">'
        f'<svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[k]}</svg>{_e(labels[k])}</button>'
        for k in ALERT_ORDER
    )


def vehicle_page(locale: str, token: str, nickname: Optional[str], driver_note: Optional[str], nonce: str) -> str:
    t = WEB[locale]
    buttons = _alert_buttons(locale)
    car = f'<div class="car"><b>{_e(t["vehicle"])}</b>{_e(nickname)}</div>' if nickname else ""
    note = f'<div class="note"><b>{_e(t["note"])}:</b> {_e(driver_note)}</div>' if driver_note else ""
    cfg = {
        "token": token,
        "alertUrl": f"/vehicle/{token}/alert",
        "statusUrl": "/vehicle/status/",
        "t": {k: t[k] for k in (
            "waiting", "acknowledged", "resolved", "flagged", "expired",
            "sent_title", "pending_title", "failed_title", "delivery_pending", "delivery_sent", "delivery_emailed",
            "delivery_failed",
            "err_cooldown", "err_hourly_limit", "err_blocked", "err_rate", "err_generic",
        )},
    }
    cfg_json = json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")
    other = "en" if locale == "pt" else "pt"
    body = (
        f'<div id="pick"><h1>{_e(t["title"])}</h1><p class="lead">{_e(t["lead"])}</p>'
        f'{car}{note}<div class="grid">{buttons}</div>'
        f'<label class="loc"><input type="checkbox" id="loc"> {_e(t["share_location"])}</label>'
        '<div class="msg" id="msg" role="alert" hidden></div></div>'
        '<section class="done" id="done" hidden><div class="tick"><svg viewBox="0 0 24 24" width="30" height="30" '
        'fill="none" stroke="#34c759" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f'<path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div><h1 id="sent-title">{_e(t["pending_title"])}</h1><p class="lead" id="sent-lead">{_e(t["delivery_pending"])}</p>'
        f'<div class="status" id="st" aria-live="polite"><span class="dot live"></span><span id="st-text">{_e(t["waiting"])}</span></div></section>'
        f'<script type="application/json" id="cfg">{cfg_json}</script><script nonce="{nonce}">{SCRIPT}</script>'
    )
    return _shell(t, t["title"], body, nonce, f"/vehicle/{token}?lang={other}")


PLATE_SCRIPT = """
(function(){
var cfg=JSON.parse(document.getElementById('cfg').textContent);
var form=document.getElementById('pick'),plate=document.getElementById('plate'),msg=document.getElementById('msg');
function lock(on){form.querySelectorAll('button.alert').forEach(function(b){b.disabled=on})}
form.addEventListener('click',function(e){
  var b=e.target.closest('button.alert');if(!b)return;
  msg.hidden=true;
  if(plate.value.replace(/[^a-z0-9]/gi,'').length<4){msg.textContent=cfg.t.plate_short;msg.hidden=false;plate.focus();return}
  lock(true);
  fetch('/vehicle/find/alert',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify({plate:plate.value,alert_type:b.value})})
  .then(function(r){
    lock(false);
    if(r.ok){form.hidden=true;document.getElementById('done').hidden=false;window.scrollTo(0,0);return}
    msg.textContent=r.status===429?cfg.t.err_rate:r.status===403?cfg.t.err_blocked:r.status===422?cfg.t.plate_short:cfg.t.err_generic;msg.hidden=false;
  }).catch(function(){lock(false);msg.textContent=cfg.t.err_generic;msg.hidden=false});
});
})();
"""


def _code_form(t: dict) -> str:
    return (
        f'<form class="code" action="/vehicle/find" method="get"><input class="text" name="code" required maxlength="20" '
        f'autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="K7M 4QX" aria-label="{_e(t["find_code"])}">'
        f'<input type="hidden" name="lang" value="{"pt" if t["lang"].startswith("pt") else "en"}">'
        f'<button class="go">{_e(t["find_go"])}</button></form>'
    )


def find_page(locale: str, nonce: str, wrong_code: Optional[str]) -> str:
    """Type the sticker's short code, or report by plate."""
    t = WEB[locale]
    cfg = json.dumps({"t": {k: t[k] for k in ("plate_short", "err_rate", "err_blocked", "err_generic")}}, ensure_ascii=False)
    wrong = f'<div class="msg" role="alert">{_e(t["find_wrong"])}</div>' if wrong_code else ""
    body = (
        f'<div id="pick"><h1>{_e(t["find_title"])}</h1><h2>{_e(t["find_code"])}</h2>'
        f'<p class="hint">{_e(t["find_code_help"])}</p>{_code_form(t)}{wrong}'
        f'<h2>{_e(t["plate"])}</h2><p class="hint">{_e(t["plate_help"])}</p>'
        f'<input class="text" id="plate" maxlength="20" autocomplete="off" autocapitalize="characters" spellcheck="false" '
        f'placeholder="AA-00-AA" aria-label="{_e(t["plate"])}"><div class="msg" id="msg" role="alert" hidden></div>'
        f'<p class="hint">{_e(t["title"])}</p><div class="grid">{_alert_buttons(locale)}</div></div>'
        f'<section id="done" hidden><h1>{_e(t["plate_done_title"])}</h1><p class="lead">{_e(t["plate_done"])}</p></section>'
        f'<script type="application/json" id="cfg">{cfg}</script><script nonce="{nonce}">{PLATE_SCRIPT}</script>'
    )
    other = "en" if locale == "pt" else "pt"
    return _shell(t, t["find_title"], body, nonce, f"/vehicle/find?lang={other}")


def not_found_page(locale: str, nonce: str, switch_href: str) -> str:
    t = WEB[locale]
    body = f'<h1>{_e(t["not_found_title"])}</h1><p class="lead">{_e(t["not_found_lead"])}</p>'
    return _shell(t, t["not_found_title"], body, nonce, switch_href)


def inactive_page(locale: str, nonce: str, switch_href: str) -> str:
    """A pre-printed sticker nobody has activated yet."""
    t = WEB[locale]
    body = f'<h1>{_e(t["inactive_title"])}</h1><p class="lead">{_e(t["inactive_lead"])}</p>'
    return _shell(t, t["inactive_title"], body, nonce, switch_href)


def privacy_page(locale: str, nonce: str) -> str:
    t = WEB[locale]
    other = "en" if locale == "pt" else "pt"
    return _shell(t, t["privacy"], privacy_body(locale), nonce, f"/privacy?lang={other}")


def home_page(locale: str, nonce: str) -> str:
    t = WEB[locale]
    steps = "".join(f"<li>{_e(s)}</li>" for s in t["home_steps"])
    body = f'<h1>{_e(t["home_title"])}</h1><p class="lead">{_e(t["home_lead"])}</p><ol class="steps">{steps}</ol>'
    body += (
        f'<h2>{_e(t["find_title"])}</h2><p class="hint">{_e(t["find_code_help"])}</p>{_code_form(t)}'
        f'<p class="hint"><a href="/vehicle/find?lang={locale}">{_e(t["find_plate_link"])}</a></p>'
    )
    other = "en" if locale == "pt" else "pt"
    return _shell(t, t["home_title"], body, nonce, f"/?lang={other}")
