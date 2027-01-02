"""
HTML for /admin. Server-rendered and usable without JavaScript; the script refreshes the
marked regions (data-live) from the same pages, so there is no second copy of the figures.
Inline styles are blocked by the CSP: sizes that depend on data are SVG attributes.
"""
import math
from datetime import date
from typing import Iterable, Optional
from urllib.parse import urlencode

from app.core.i18n import ALERT_LABELS
from app.web.brand import LOGO
from app.web.page import _e

CSS = """
:root{--bg:#14161b;--side:#1a1d23;--card:#22262e;--hover:#2a2f39;--line:#343a45;--fg:#f4f1ea;--muted:#a3a8b3;--accent:#00d4ff;--a:#0aa5cc;--b:#d9731a;--track:#333945;--ok:#34c759;--danger:#ff6b62;color-scheme:dark}
*{box-sizing:border-box}html,body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:inherit}:focus-visible{outline:2px solid var(--accent);outline-offset:2px}[hidden]{display:none!important}
.app{display:grid;grid-template-columns:224px minmax(0,1fr);min-height:100vh}
.side{background:var(--side);border-right:1px solid var(--line);padding:20px 12px;display:flex;flex-direction:column;gap:24px;position:sticky;top:0;height:100vh}
.brand{display:flex;align-items:center;gap:10px;padding:0 8px;font-weight:650;text-decoration:none}.brand svg{height:36px;width:auto}
nav{display:grid;gap:4px}nav a{display:flex;align-items:center;gap:12px;padding:9px 12px;border-radius:8px;color:var(--muted);text-decoration:none;font-weight:500}
nav a:hover{background:var(--card);color:var(--fg)}nav a[aria-current]{background:var(--card);color:var(--fg)}nav a[aria-current] svg{stroke:var(--accent)}
nav svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.side form{margin-top:auto}.quiet{width:100%;text-align:left;background:none;border:0;color:var(--muted);font:inherit;padding:9px 12px;border-radius:8px;cursor:pointer}.quiet:hover{color:var(--fg);background:var(--card)}
main{padding:28px 32px 48px;max-width:1240px;width:100%;min-width:0}
.top{display:flex;flex-wrap:wrap;align-items:center;gap:12px 16px;margin-bottom:20px}h1{font-size:24px;line-height:1.25;margin:0;font-weight:650;letter-spacing:-.01em;overflow-wrap:anywhere}.top .end{margin-left:auto;display:flex;flex-wrap:wrap;gap:12px;align-items:center}
h2{font-size:15px;font-weight:600;margin:0}p{margin:0}.muted{color:var(--muted);font-size:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px;min-width:0}.head{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 16px;margin-bottom:16px}.head .end{margin-left:auto}
.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-bottom:16px}.tile{margin:0}.tile dt{color:var(--muted);font-size:14px}.tile dd{margin:4px 0 0}.tile dd.v{font-size:32px;line-height:1.2;font-weight:650;letter-spacing:-.02em}.tile dd.s{color:var(--muted);font-size:13px}
.cols{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,3fr);gap:16px;margin-bottom:16px}
.seg{display:flex;gap:2px;background:var(--side);border:1px solid var(--line);border-radius:9px;padding:3px}.seg a{padding:5px 12px;border-radius:6px;color:var(--muted);text-decoration:none;font-size:14px;font-weight:500;white-space:nowrap}.seg a:hover{color:var(--fg)}.seg a[aria-current]{background:var(--hover);color:var(--fg)}.seg i{font-style:normal;color:var(--muted);font-variant-numeric:tabular-nums;margin-left:4px}
.live{display:flex;align-items:center;gap:8px;color:var(--muted);font-size:13px;font-variant-numeric:tabular-nums}.live::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--ok)}.live.off::before{background:var(--b)}
.btn{display:inline-block;background:var(--accent);color:#08222a;border:1px solid transparent;border-radius:8px;padding:9px 16px;font-family:inherit;font-weight:600;font-size:15px;line-height:1.4;text-decoration:none;cursor:pointer;white-space:nowrap}.btn:hover{background:#4de1ff}.btn:disabled{opacity:.55;cursor:default}
.btn.plain{background:none;border-color:var(--line);color:var(--fg)}.btn.plain:hover{background:var(--hover)}.btn.danger{background:none;border-color:var(--danger);color:var(--danger)}.btn.danger:hover{background:rgba(255,107,98,.12)}
label{display:grid;gap:6px;font-size:14px;color:var(--muted)}input,select{width:100%;background:var(--side);border:1px solid var(--line);border-radius:8px;padding:9px 12px;color:var(--fg);font:inherit;font-size:16px;height:44px}input:hover,select:hover{border-color:#4a5261}
label.check{display:flex;align-items:center;gap:10px;color:var(--fg);margin:12px 0}label.check input{width:18px;height:18px;flex:none;accent-color:var(--accent)}
.row{display:grid;grid-template-columns:minmax(0,1fr) 120px auto;gap:12px;align-items:end;margin-top:16px}.filters{display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin-bottom:16px}.filters label{width:220px}
.msg{border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:8px;padding:10px 14px;margin-top:16px}.msg.bad{border-left-color:var(--danger)}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse}th{color:var(--muted);font-weight:500;font-size:13px;text-align:left}th,td{padding:10px 12px;border-bottom:1px solid var(--line);white-space:nowrap}th:first-child,td:first-child{padding-left:0}th:last-child,td:last-child{padding-right:0}tr:last-child td{border-bottom:0}
.n{text-align:right;font-variant-numeric:tabular-nums}td a{font-weight:600;text-decoration:none}td a:hover{text-decoration:underline}td.name{white-space:normal;overflow-wrap:anywhere;min-width:130px}.code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.04em}
.st{display:inline-flex;align-items:center;gap:8px}.st::before{content:"";width:8px;height:8px;border-radius:50%;border:2px solid var(--muted)}.st.use::before{background:var(--a);border-color:var(--a)}.st.cancelled::before{border-radius:2px;background:var(--danger);border-color:var(--danger)}
svg .a,.key.a{fill:var(--a);background:var(--a)}svg .b,.key.b{fill:var(--b);background:var(--b)}svg .t,.key.t{fill:var(--track);background:#555d6b}svg .o{fill:#555d6b}svg .x,.key.x{fill:var(--danger);background:var(--danger)}
.key{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:8px}.legend{display:flex;flex-wrap:wrap;gap:4px 16px;color:var(--muted);font-size:13px}
.chart{display:grid;grid-template-columns:36px minmax(0,1fr)}.chart{padding:6px 0 28px}.chart svg{display:block;width:100%;height:320px;overflow:visible}.chart text{fill:var(--muted);font-size:12px;font-variant-numeric:tabular-nums}.chart line{stroke:var(--line)}.chart svg svg{overflow:hidden;height:auto}.chart .plot svg.day{overflow:visible;height:100%}
.day rect.a,.day rect.b{x:max(14%,calc(50% - 12px));width:min(72%,24px);height:calc(100% + 4px)}.day rect.flat{height:100%}.day rect.gap{y:2px}.day .hit{fill:transparent}.day.on .hit{fill:rgba(255,255,255,.05)}
.fresh .day>svg{animation:up .2s ease-out}@keyframes up{from{opacity:0;transform:translateY(8px)}}
.bars{display:grid;gap:14px;list-style:none;margin:0;padding:0}.bars li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 12px;font-size:14px}.bars svg{grid-column:1/-1}.bars svg,.meter{display:block;width:100%;height:8px}.bars b{font-weight:600;font-variant-numeric:tabular-nums}td .meter{width:110px;height:6px}
details{margin-top:12px;font-size:14px}summary{color:var(--muted);cursor:pointer;width:max-content}summary:hover{color:var(--fg)}details .scroll{max-height:260px;margin-top:8px}
.tip{position:fixed;z-index:9;pointer-events:none;background:#0e1014;border:1px solid var(--line);border-radius:8px;padding:8px 12px;font-size:13px;color:var(--muted);left:0;top:0}.tip b{color:var(--fg);font-size:14px;margin-right:6px}.tip i{display:inline-block;width:12px;height:3px;border-radius:2px;margin-right:8px;vertical-align:middle}
.empty{padding:28px 0;text-align:center;color:var(--muted)}.empty .btn{margin-top:12px}.pages{display:flex;align-items:center;gap:12px;margin-top:16px}.pages span{margin-right:auto}
[data-live]{transition:opacity .15s}[data-live].busy{opacity:.6}
.stack{display:grid;gap:16px;max-width:680px}.facts{display:grid;grid-template-columns:auto 1fr;gap:10px 24px;margin:0}.facts dt{color:var(--muted)}.facts dd{margin:0;overflow-wrap:anywhere}.stack .card p{margin:6px 0 14px}.newcode{display:flex;flex-wrap:wrap;align-items:center;gap:16px}.big{font:650 26px/1.3 ui-monospace,SFMono-Regular,Menlo,monospace}
.login{max-width:none;min-height:100vh;display:grid;place-items:center;padding:16px}.login .card{width:100%;max-width:380px;padding:28px}.login .brand{padding:0;margin-bottom:24px}.login h1{margin-bottom:16px}.login form{display:grid;gap:16px}
@media (max-width:1000px){.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}.cols{grid-template-columns:minmax(0,1fr)}}
@media (max-width:760px){.app{display:block}.side{position:static;height:auto;flex-flow:row wrap;align-items:center;gap:12px;padding:12px 16px;border-right:0;border-bottom:1px solid var(--line)}.side .brand{padding:0}.side form{margin:0 0 0 auto}.side nav{order:3;width:100%;grid-template-columns:repeat(3,1fr)}nav a{justify-content:center;padding:10px 6px;gap:8px}main{padding:20px 16px 40px}.card{padding:16px}.tiles{gap:12px}.tile dd.v{font-size:26px}.chart svg{height:200px}.row{grid-template-columns:1fr 100px}.row .btn{grid-column:1/-1}.filters label{width:100%}.seg{overflow-x:auto;max-width:100%}.top .end{margin-left:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

SCRIPT = """
(function(){
var busy=0,at=Date.now(),timer,$=function(s,r){return (r||document).querySelector(s)};
function stamp(ok){var l=$('.live');if(!l)return;l.hidden=false;l.classList.toggle('off',!ok);
  l.textContent=ok?'Updated '+new Date(at).toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit',second:'2-digit'}):"Can't refresh. Trying again soon"}
function load(url,fresh){
  var id=++busy,now=document.querySelectorAll('[data-live]');if(fresh)now.forEach(function(n){n.classList.add('busy')});
  return fetch(url,{credentials:'same-origin'}).then(function(r){
    if(r.redirected&&/\\/login/.test(r.url)){location.href='/admin/login';return new Promise(function(){})}
    if(!r.ok)throw 0;return r.text()}).then(function(t){
    if(id!==busy)return;
    var doc=new DOMParser().parseFromString(t,'text/html'),f=document.activeElement,href=f&&f.getAttribute&&f.getAttribute('href'),plot=f&&f.classList.contains('plot');hide();
    now.forEach(function(old){
      var n=doc.getElementById(old.id);if(!n)return;n=document.importNode(n,true);
      var d=$('details',n),o=$('details',old);if(d&&o)d.open=o.open;
      if(fresh)n.classList.add('fresh');old.replaceWith(n)});
    if(!document.contains(f)){var again=plot?$('.plot'):href&&Array.from(document.querySelectorAll('[data-live] a')).find(function(a){return a.getAttribute('href')===href});if(again)again.focus({preventScroll:true})}
    at=Date.now();stamp(true);
  }).catch(function(){if(id===busy){now.forEach(function(n){n.classList.remove('busy')});stamp(false)}});
}
function go(url){history.replaceState(null,'',url);return load(url,true)}
if($('[data-live]')){
  document.querySelectorAll('[data-live]').forEach(function(n){n.classList.add('fresh')});stamp(true);
  setInterval(function(){if(!document.hidden&&Date.now()-at>29000)load(location.href)},30000);
  document.addEventListener('visibilitychange',function(){if(!document.hidden&&Date.now()-at>29000)load(location.href)});
}
document.addEventListener('click',function(e){
  var a=e.target.closest('a[data-swap]');if(a&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey){e.preventDefault();go(a.href)}
  var c=e.target.closest('[data-copy]');if(c)navigator.clipboard.writeText(c.dataset.copy).then(function(){c.textContent='Copied'},function(){c.textContent='Copy failed'});
});
var filter=$('form.filters');
if(filter){
  var run=function(){var p=new URLSearchParams(new FormData(filter)),cur=new URLSearchParams(location.search).get('status');if(cur)p.set('status',cur);
    Array.from(p.keys()).forEach(function(k){if(!p.get(k))p.delete(k)});go(location.pathname+(p.toString()?'?'+p:''))};
  $('button',filter).hidden=true;
  filter.addEventListener('input',function(){clearTimeout(timer);timer=setTimeout(run,220)});
  filter.addEventListener('submit',function(e){e.preventDefault();clearTimeout(timer);run()});
}
var make=$('#make');
if(make)make.addEventListener('submit',function(e){
  e.preventDefault();var b=$('button',make),m=$('#made'),name='';
  function say(t,bad){m.textContent=t;m.hidden=false;m.classList.toggle('bad',!!bad)}
  var data=new URLSearchParams(new FormData(make));b.disabled=true;say('Making the stickers. This can take a few seconds.');
  fetch(make.action,{method:'POST',body:data,credentials:'same-origin'}).then(function(r){
    if(r.redirected){location.href='/admin/login';return new Promise(function(){})}
    if(!r.ok)throw r.status;name=(/filename="([^"]+)"/.exec(r.headers.get('content-disposition'))||[])[1]||'stickers.pdf';return r.blob()
  }).then(function(f){
    var u=URL.createObjectURL(f),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(function(){URL.revokeObjectURL(u)},60000);
    say(name+' is in your downloads. Keep it until every sticker is handed out: the activation codes are only in that file.');
    b.disabled=false;make.reset();load(location.href,true);
  }).catch(function(s){b.disabled=false;say(s===429?'Too many batches in a row. Wait a minute and try again.':s===422?'Give the batch a name and a number from 1 to 100.':"Couldn't download the PDF. Check the list below before trying again: the batch may already exist.",true);load(location.href)});
});
var tip=document.createElement('div');tip.className='tip';tip.hidden=true;document.body.appendChild(tip);
function hide(){tip.hidden=true;document.querySelectorAll('.day.on').forEach(function(d){d.classList.remove('on')})}
function show(d){
  hide();d.classList.add('on');tip.textContent=d.dataset.day;
  [['a','sent to the owner'],['b','not sent']].forEach(function(k){var r=document.createElement('div'),i=document.createElement('i'),b=document.createElement('b');i.className='key '+k[0];b.textContent=d.dataset[k[0]];r.append(i,b,k[1]);tip.append(r)});
  tip.hidden=false;var q=d.getElementsByClassName('hit')[0].getBoundingClientRect(),w=tip.offsetWidth,x=q.right+8;if(x+w>innerWidth-8)x=q.left-w-8;
  tip.style.left=Math.max(8,x)+'px';tip.style.top=Math.max(8,q.top+8)+'px';
}
document.addEventListener('pointerover',function(e){var d=e.target.closest&&e.target.closest('.day');if(d)show(d);else if(!tip.hidden)hide()});
document.addEventListener('focusin',function(e){if(e.target.matches('.plot:focus-visible'))show(Array.from(e.target.querySelectorAll('.day')).pop())});
document.addEventListener('focusout',hide);window.addEventListener('scroll',hide,{passive:true});
document.addEventListener('keydown',function(e){
  if(!e.target.matches||!e.target.matches('.plot')||(e.key!=='ArrowLeft'&&e.key!=='ArrowRight'))return;
  e.preventDefault();var all=Array.from(e.target.querySelectorAll('.day')),i=all.findIndex(function(d){return d.classList.contains('on')});
  show(all[Math.max(0,Math.min(all.length-1,(i<0?all.length:i)+(e.key==='ArrowLeft'?-1:1)))]);
});
})();
"""

_NAV = (
    ("/admin", "Overview", '<path d="M4 20V11M10 20V4M16 20v-7M21 20H3"/>'),
    ("/admin/stickers", "Stickers", '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/>'
                                    '<rect x="4" y="14" width="6" height="6" rx="1"/><path d="M14 14h2v2M20 14v6h-6"/>'),
    ("/admin/batches", "Batches", '<path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5"/>'),
)
STATUS = {"use": "In use", "waiting": "Not activated", "cancelled": "Cancelled"}


def plural(count: int, one: str, many: Optional[str] = None) -> str:
    return f"{count:,} {one if count == 1 else many or one + 's'}"


def percent(part: int, whole: int) -> str:
    return f"{round(100 * part / whole)}%" if whole else "–"


def link(path: str, **params) -> str:
    query = urlencode({k: v for k, v in params.items() if v})
    return _e(f"{path}?{query}" if query else path)


def document(title: str, body: str, nonce: str, signed_in: bool = True, section: str = "") -> str:
    brand = f'<a class="brand" href="/admin">{LOGO}</a>'
    if signed_in:
        nav = "".join(
            f'<a href="{href}"{" aria-current=page" if href == section else ""}><svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg>{name}</a>'
            for href, name, icon in _NAV
        )
        body = (
            f'<div class="app"><div class="side">{brand}<nav aria-label="Admin">{nav}</nav><form method="post" action="/admin/logout">'
            f'<button class="quiet">Sign out</button></form></div><main>{body}</main></div>'
        )
    else:
        body = f'<main class="login"><div class="card">{brand}{body}</div></main>'
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
        f'<link rel="icon" href="/app/favicon.svg" type="image/svg+xml"><title>{_e(title)} · VizinhoAlert admin</title><style nonce="{nonce}">{CSS}</style></head><body>{body}'
        f'<script nonce="{nonce}">{SCRIPT}</script></body></html>'
    )


def heading(title: str, end: str = "") -> str:
    return f'<div class="top"><h1>{title}</h1><div class="end"><span class="live" hidden></span>{end}</div></div>'


def login(wrong: bool) -> str:
    error = '<p class="msg bad" role="alert">That password isn\'t right.</p>' if wrong else ""
    return (
        '<h1>Admin sign-in</h1><form method="post" action="/admin/login"><label>Password'
        '<input type="password" name="password" required autofocus autocomplete="current-password"></label>'
        f'<button class="btn">Sign in</button></form>{error}'
    )


def _top_tick(highest: int) -> tuple[int, int]:
    """A round axis top and step, with at most four steps."""
    size = 1
    while True:
        for step in (size, 2 * size, 5 * size):
            if highest <= 4 * step:
                return max(1, math.ceil(highest / step)) * step, step
        size *= 10


def _chart(days: list[tuple[date, int, int]]) -> str:
    top, step = _top_tick(max(sent + unsent for _, sent, unsent in days))
    ticks = range(0, top + 1, step)
    axis = "".join(f'<text x="28" y="{100 - 100 * t / top:.2f}%" dy="4" text-anchor="end">{t:,}</text>' for t in ticks)
    grid = "".join(f'<line x1="0" x2="100%" y1="{100 - 100 * t / top:.2f}%" y2="{100 - 100 * t / top:.2f}%"/>' for t in ticks)
    slot, every = 100 / len(days), {7: 1, 14: 2}.get(len(days), 7)
    marks = ""
    for i, (day, sent, unsent) in enumerate(days):
        bars = ""
        if sent:
            shape = ' class="a flat gap"' if unsent else ' class="a" rx="4"'
            bars += f'<svg y="{100 - 100 * sent / top:.2f}%" height="{100 * sent / top:.2f}%" width="100%"><rect{shape} x="14%" width="72%" height="100%"/></svg>'
        if unsent:
            bars += f'<svg y="{100 - 100 * (sent + unsent) / top:.2f}%" height="{100 * unsent / top:.2f}%" width="100%"><rect class="b" rx="4" x="14%" width="72%" height="100%"/></svg>'
        label = f'<text x="50%" y="100%" dy="22" text-anchor="middle">{day.day} {day:%b}</text>' if (len(days) - 1 - i) % every == 0 else ""
        marks += (
            f'<svg class="day" x="{slot * i:.3f}%" width="{slot:.3f}%" height="100%" data-day="{day:%A} {day.day} {day:%B}" data-a="{sent}" data-b="{unsent}">'
            f'<rect class="hit" width="100%" height="100%"/>{bars}{label}</svg>'
        )
    rows = "".join(
        f'<tr><td>{day.day} {day:%b}</td><td class="n">{sent}</td><td class="n">{unsent}</td></tr>' for day, sent, unsent in reversed(days)
    )
    return (
        f'<div class="chart"><svg aria-hidden="true">{axis}</svg><svg class="plot" tabindex="0" role="img" '
        f'aria-label="Alerts per day. Use the left and right arrows, or the table below, for the figures.">{grid}{marks}</svg></div>'
        '<details><summary>Show as a table</summary><div class="scroll" tabindex="0"><table><tr><th>Day</th><th class="n">Sent to the owner</th>'
        f'<th class="n">Not sent</th></tr>{rows}</table></div></details>'
    )


def _bar(parts: Iterable[tuple[str, int]], whole: int) -> str:
    """One thin bar split into parts, 2px apart."""
    parts = list(parts)
    room, out, x = 100 - 0.6 * (sum(1 for _, count in parts if count) - 1), "", 0.0
    for name, count in parts:
        if count:
            width = room * count / whole
            out += f'<svg x="{x:.2f}%" width="{width:.2f}%" height="100%"><rect class="{name}" width="100%" height="100%" rx="3"/></svg>'
            x += width + 0.6
    return out


def overview(days: int, daily, types, cars, alerts, previous, stock, batches) -> str:
    total, sent, answered, flagged, by_plate = alerts
    car_total, car_new, verified, plates = cars
    period = f"{days} days"
    if previous is None:
        change = f"in the last {period}"
    elif total == previous:
        change = f"same as the {period} before"
    else:
        change = f"{abs(total - previous):,} {'more' if total > previous else 'fewer'} than the {period} before"
    tiles = (
        ("Cars", f"{car_total:,}", f"{car_new:,} new · {plates:,} with a plate"),
        ("Verified cars", percent(verified, car_total), f"{verified:,} of {plural(car_total, 'car')}"),
        ("Alerts", f"{total:,}", change),
        ("Owner answered", percent(answered, total), f"{answered:,} of {plural(total, 'alert')}"),
    )
    tiles = "".join(f'<dl class="card tile"><dt>{a}</dt><dd class="v">{b}</dd><dd class="s">{c}</dd></dl>' for a, b, c in tiles)
    ranges = "".join(
        f'<a data-swap href="{link("/admin", days=d if d != 30 else None)}"{" aria-current=true" if d == days else ""}>{d} days</a>' for d in (7, 14, 30)
    )
    if total:
        chart = _chart(daily)
        most = max(count for _, count in types)
        kinds = "".join(
            f'<li><span>{_e(ALERT_LABELS["en"][kind])}</span><b>{count:,}</b><svg aria-hidden="true">{_bar([("a", count)], most)}</svg></li>'
            for kind, count in types
        )
        kinds = f'<ul class="bars">{kinds}</ul>'
    else:
        chart = f'<p class="empty">No alerts in the last {period}.</p>'
        kinds = '<p class="empty">Nothing to show yet.</p>'
    in_use, waiting, cancelled = stock
    printed = in_use + waiting + cancelled
    if printed:
        stock_body = (
            f'<svg class="meter" aria-hidden="true">{_bar([("a", in_use), ("o", waiting), ("x", cancelled)], printed)}</svg>'
            '<table><tr><th>Status</th><th class="n">Stickers</th></tr>' + "".join(
                f'<tr><td><span class="key {key}"></span><a href="{link("/admin/stickers", status=status)}">{STATUS[status]}</a></td><td class="n">{count:,}</td></tr>'
                for key, status, count in (("a", "use", in_use), ("t", "waiting", waiting), ("x", "cancelled", cancelled))
            ) + "</table>"
        )
    else:
        stock_body = '<p class="empty">No stickers made yet.</p>'
    return heading("Overview", '<a class="btn" href="/admin/batches">New batch</a>') + (
        f'<div id="overview" data-live><div class="top"><div class="seg" role="group" aria-label="Period">{ranges}</div></div>'
        f'<div class="tiles">{tiles}</div><div class="cols"><section class="card"><div class="head"><h2>Alerts per day</h2>'
        '<div class="legend end"><span><span class="key a"></span>Sent to the owner</span><span><span class="key b"></span>Not sent</span></div></div>'
        f'{chart}</section><section class="card"><div class="head"><h2>What people report</h2></div>{kinds}'
        f'<br><p class="muted">{by_plate:,} by plate · {flagged:,} reported as false</p></section></div>'
        f'<div class="cols"><section class="card"><div class="head"><h2>Latest batches</h2><a class="muted end" href="/admin/batches">All batches</a></div>{batch_table(batches)}</section>'
        f'<section class="card"><div class="head"><h2>Printed stickers</h2><span class="muted end">{printed:,} in total</span></div>{stock_body}</section></div></div>'
    )


def batch_table(batches) -> str:
    if not batches:
        return '<p class="empty">No batches yet. Make the first one to get a PDF you can print.</p>'
    rows = "".join(
        f'<tr><td class="name"><a href="{link("/admin/stickers", batch=name)}">{_e(name)}</a></td><td>{made.day} {made:%b %Y}</td><td class="n">{total:,}</td>'
        f'<td class="n">{used:,}</td><td><svg class="meter" role="img" aria-label="{percent(used, total)} in use"><rect class="t" width="100%" height="100%" rx="3"/>'
        f'{_bar([("a", used)], total)}</svg></td><td class="n">{cancelled:,}</td></tr>'
        for name, made, total, used, cancelled in batches
    )
    return (
        '<div class="scroll"><table><tr><th>Batch</th><th>Made</th><th class="n">Stickers</th><th class="n">In use</th><th></th>'
        f'<th class="n">Cancelled</th></tr>{rows}</table></div>'
    )


def batches(rows, most: int) -> str:
    return heading("Batches") + (
        '<section class="card"><h2>New batch</h2><p class="muted">Downloads a PDF with the stickers and their activation codes. '
        'The codes are only in that file, so keep it until every sticker is handed out.</p>'
        '<form id="make" class="row" method="post" action="/admin/batches"><label>Name, such as the car park'
        '<input name="name" required maxlength="50"></label><label>How many'
        f'<input name="count" type="number" min="1" max="{most}" value="40" required></label><button class="btn">Make PDF</button></form>'
        '<p id="made" class="msg" role="status" hidden></p></section><br>'
        f'<section class="card" id="batches" data-live><div class="head"><h2>All batches</h2></div>{batch_table(rows)}</section>'
    )


def status_of(sticker) -> str:
    return "cancelled" if sticker.cancelled_at else "use" if sticker.vehicle_id else "waiting"


def _badge(status: str) -> str:
    return f'<span class="st {status}">{STATUS[status]}</span>'


def _day(value) -> str:
    return f"{value.day} {value:%b %Y}" if value else "–"


def stickers(rows, counts: dict, q: str, batch: str, status: str, batch_names, page: int, size: int) -> str:
    tabs = "".join(
        f'<a data-swap href="{link("/admin/stickers", q=q, batch=batch, status=key)}"{" aria-current=true" if key == status else ""}>{name}<i>{count:,}</i></a>'
        for key, name, count in [("", "All", sum(counts.values()))] + [(k, STATUS[k], counts[k]) for k in STATUS]
    )
    options = "".join(f'<option value="{_e(n)}"{" selected" if n == batch else ""}>{_e(n)}</option>' for n in batch_names)
    total = counts[status] if status else sum(counts.values())
    if rows:
        body = "".join(
            f'<tr><td><a class="code" href="/admin/stickers/{s.id}">{_e(s.short_code or "No code")}</a></td><td>{_badge(status_of(s))}</td>'
            f'<td class="name">{_e(s.batch)}</td><td>{_day(s.created_at)}</td><td>{_day(s.cancelled_at or s.activated_at if s.cancelled_at or s.vehicle_id else None)}</td></tr>'
            for s in rows
        )
        first = (page - 1) * size + 1
        turn = "".join(
            f'<a class="btn plain" data-swap href="{link("/admin/stickers", q=q, batch=batch, status=status, page=to)}">{name}</a>'
            for name, to, ok in (("Previous", page - 1, page > 1), ("Next", page + 1, page * size < total)) if ok
        )
        table = (
            '<div class="scroll"><table><tr><th>Code</th><th>Status</th><th>Batch</th><th>Made</th><th>Last change</th></tr>'
            f'{body}</table></div><div class="pages"><span class="muted">{first:,} to {first + len(rows) - 1:,} of {total:,}</span>{turn}</div>'
        )
    elif q or batch or status:
        table = '<p class="empty">No sticker matches.<br><a class="btn plain" href="/admin/stickers">Clear filters</a></p>'
    else:
        table = '<p class="empty">No stickers made yet.<br><a class="btn" href="/admin/batches">New batch</a></p>'
    keep = f'<input type="hidden" name="status" value="{_e(status)}">' if status else ""
    return heading("Stickers") + (
        f'<form class="filters" method="get" action="/admin/stickers"><label>Code or batch<input type="search" name="q" value="{_e(q)}" maxlength="50" autocomplete="off"></label>'
        f'<label>Batch<select name="batch"><option value="">All batches</option>{options}</select></label><noscript>{keep}</noscript><button class="btn plain">Search</button></form>'
        f'<div id="results" data-live><div class="top"><div class="seg" role="group" aria-label="Status">{tabs}</div></div><section class="card">{table}</section></div>'
    )


def sticker(s, new_code: str = "") -> str:
    status, cards = status_of(s), ""
    if new_code:
        cards += (
            '<section class="card"><h2>New activation code</h2><p class="muted">Write it down now. It isn\'t shown again, and the old one no longer works.</p>'
            f'<div class="newcode"><span class="big">{_e(new_code)}</span><button class="btn plain" type="button" data-copy="{_e(new_code)}">Copy code</button></div></section>'
        )
    facts = [("Status", _badge(status)), ("Batch", f'<a href="{link("/admin/stickers", batch=s.batch)}">{_e(s.batch)}</a>'), ("Made", _day(s.created_at))]
    if s.activated_at and status != "waiting":
        facts.append(("Activated", _day(s.activated_at)))
    if s.cancelled_at:
        facts.append(("Cancelled", _day(s.cancelled_at)))
    cards += '<section class="card"><dl class="facts">' + "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in facts) + "</dl></section>"
    if status == "waiting":
        cards += (
            '<section class="card"><h2>Lost activation code</h2><p class="muted">Makes a new code. The old one stops working.</p>'
            f'<form method="post" action="/admin/stickers/{s.id}/code"><button class="btn plain">New activation code</button></form></section>'
        )
    if status != "cancelled":
        effect = (
            "The sticker on the car stops working. The owner keeps the car in the app, without the verified mark or plate, "
            "and can print a sticker at home or activate a new one as another car."
            if status == "use" else "Nobody will be able to activate it."
        )
        cards += (
            f'<section class="card"><h2>Lost or stolen sticker</h2><p class="muted">{effect} This can\'t be undone.</p>'
            f'<form method="post" action="/admin/stickers/{s.id}/cancel"><label class="check"><input type="checkbox" required> '
            'I want to cancel this sticker</label><button class="btn danger">Cancel sticker</button></form></section>'
        )
    return f'<div class="top"><h1>Sticker <span class="code">{_e(s.short_code)}</span></h1></div><div class="stack">{cards}</div>'
