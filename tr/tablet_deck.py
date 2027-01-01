"""Tablet Deck: tabletten bilgisayarı kontrol et.
Kurulum:  pip install pyautogui
Çalıştır: python tablet_deck.py
"""
from types import SimpleNamespace
import base64, functools, json, os, re, secrets, shutil, socket, subprocess, sys, threading, time, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote
import pyautogui

PORT = 8765
PIN = str(secrets.randbelow(900000) + 100000)
# .exe olarak çalışırken ayarlar exe'nin yanında dursun
BASE = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
CONFIG = os.path.join(BASE, "buttons.json")

# type: key (tek tuş), hotkey (kombinasyon), url, run (program), text (yazı yaz)
DEFAULTS = [
    {"label": "Oynat / Durdur", "icon": "⏯️", "type": "key", "value": "playpause"},
    {"label": "Sonraki", "icon": "⏭️", "type": "key", "value": "nexttrack"},
    {"label": "Sesi aç", "icon": "🔊", "type": "key", "value": "volumeup"},
    {"label": "Sesi kıs", "icon": "🔉", "type": "key", "value": "volumedown"},
    {"label": "Sessiz", "icon": "🔇", "type": "key", "value": "volumemute"},
    {"label": "Kopyala", "icon": "📄", "type": "hotkey", "value": ["ctrl", "c"]},
    {"label": "Yapıştır", "icon": "📋", "type": "hotkey", "value": ["ctrl", "v"]},
    {"label": "Ekran alıntısı", "icon": "✂️", "type": "hotkey", "value": ["win", "shift", "s"]},
    {"label": "Masaüstü", "icon": "🖥️", "type": "hotkey", "value": ["win", "d"]},
    {"label": "YouTube", "icon": "📺", "type": "url", "value": "https://youtube.com"},
    {"label": "Not Defteri", "icon": "📝", "type": "run", "value": "notepad"},
    {"label": "Hesap makinesi", "icon": "🧮", "type": "run", "value": "calc"},
]

def load():
    if not os.path.exists(CONFIG):
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump(DEFAULTS, f, ensure_ascii=False, indent=2)
    with open(CONFIG, encoding="utf-8-sig") as f:
        return json.load(f)

def act(b):
    t, v = b["type"], b["value"]
    if t == "key": pyautogui.press(v)
    elif t == "hotkey": pyautogui.hotkey(*v)
    elif t == "url": webbrowser.open(v)
    elif t == "run": subprocess.Popen(v, shell=True)
    elif t == "text": pyautogui.write(v, interval=0.01)
    elif t == "volume": endpoint().SetMasterVolumeLevelScalar(v / 100, None)
    elif t == "output": next_output()
    elif t == "power": power(v)
    elif t == "boost": boost()
    elif t == "multi":
        for step in v:
            act(step)
            time.sleep(1)
    else: raise ValueError("Bilinmeyen tür: " + t)

PAGE = r"""<!doctype html><html lang="tr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tablet Deck</title><style>
html{color-scheme:dark}*{box-sizing:border-box;scrollbar-width:none}
:root{--bg:#0b0c0f;--panel:#15171c;--card:#1e2128;--text:#f2f3f5;--dim:#aeb2bb;--on:#3ddc84;--danger:#e5484d;--blue:#7fb4ff;--purple:#c49bff}
html,body{margin:0;height:100%;background:var(--bg);color:var(--text);font:14px system-ui,sans-serif;-webkit-user-select:none;user-select:none}
button{font:inherit;color:inherit;cursor:pointer;touch-action:manipulation;border:0;background:var(--card);border-radius:18px;padding:0}
button:active{transform:scale(.96)}button:disabled{opacity:.5}
svg.i{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}
#app{display:flex;flex-direction:column;gap:12px;height:100vh;height:100dvh;padding:14px}
header{display:flex;align-items:center;gap:16px;color:var(--dim);height:28px;flex:none;white-space:nowrap;overflow:hidden}
#clock{font-size:23px;font-weight:700;color:var(--text)}
#host{margin-left:auto;font-weight:600}#host::before{content:"";display:inline-block;width:10px;height:10px;border-radius:5px;background:var(--on);margin-right:8px}
#host.off::before{background:var(--danger)}
#body{flex:1;min-height:0;display:flex;gap:12px}
#offline{position:sticky;top:0;z-index:5;flex:none;background:#8f1d22;color:#fff;border-radius:16px;padding:12px 18px;display:flex;flex-wrap:wrap;gap:2px 16px;align-items:center;justify-content:space-between}
#offline strong{font-size:16px}
.stale #body{opacity:.35;filter:grayscale(1);pointer-events:none}
nav,#quick,main,aside{min-height:0;overflow-y:auto}
nav,#quick,.card{background:var(--panel);border-radius:24px}
nav{width:80px;flex:none;display:flex;flex-direction:column;gap:6px;padding:8px}
nav button{flex:1;min-height:48px;max-height:80px;background:none;color:var(--dim);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:5px;font-size:11px;font-weight:600}
nav button.on{background:#2a2e37;color:#fff}
#quick{width:216px;flex:none;display:flex;flex-direction:column;gap:8px;padding:10px}
#quick button{flex:1;min-height:58px;display:flex;align-items:center;gap:12px;padding:0 12px;text-align:left;font-weight:600}
#quick button b{width:42px;height:42px;flex:none;border-radius:21px;color:#0b0c0f;display:flex;align-items:center;justify-content:center}
#quick button.on{outline:2px solid var(--on)}
main{flex:1;min-width:0;display:flex;flex-direction:column;gap:12px}
main>*,#dash>*{flex:none}
#msg{text-align:center;color:#ff9b9b}#msg:empty{display:none}
.duo{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.card{padding:14px 18px;display:flex;flex-direction:column;gap:8px;min-width:0}
h2{margin:0;font-size:15px;font-weight:700}
#weather{background:#cfd4dd;color:#14161b;justify-content:space-between}
#wtemp{font-size:54px;line-height:1}
#micCard{justify-content:space-between}
#micRow{display:flex;justify-content:space-between;align-items:center;color:var(--on)}
#micRow svg{width:40px;height:40px}
#mic{width:100px;height:54px;border-radius:27px;background:var(--on);padding:5px;display:flex;justify-content:flex-end}
#mic i{width:44px;height:44px;border-radius:22px;background:#fff}
.muted #micRow{color:var(--danger)}.muted #mic{background:#4a4f5a;justify-content:flex-start}
#tabs{display:flex;gap:8px;flex-wrap:wrap}
#tabs button{padding:12px 20px;font-weight:600}#tabs button.on{background:#f2f3f5;color:#14161b}
#grid,#extra{display:grid;gap:10px}
#grid:empty,#extra:empty,#tabs:empty{display:none}
#grid{grid-template-columns:repeat(auto-fill,minmax(96px,1fr))}
#grid button{height:96px;background:var(--panel);font-weight:600;font-size:12px;overflow:hidden;padding:0 4px}
#grid span{display:block;font-size:32px;margin-bottom:6px}
#grid img{display:block;width:40px;height:40px;object-fit:contain;margin:0 auto 8px;border-radius:9px}
#grid button.muted{background:#6e1d26}
#dash{display:flex;flex-direction:column;gap:12px}
.nums{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.nums strong{display:block;font-size:34px;font-weight:400;white-space:nowrap}
.nums small{font-size:13px;color:var(--dim)}
#chart{width:100%;height:96px}
polyline{fill:none;stroke-width:2;vector-effect:non-scaling-stroke;stroke:var(--blue)}
.media{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.media button{height:86px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px}
.media svg{width:34px;height:34px}
aside{width:286px;flex:none;display:flex;flex-direction:column;gap:12px}
aside .card{flex:none}
#dial{width:200px;height:200px;align-self:center;touch-action:none;cursor:pointer}
#dial text{fill:var(--text)}
#speaker{height:50px;font-weight:600}#speaker.muted{background:var(--danger)}
#devices{display:flex;flex-direction:column;gap:6px}
#devices button{text-align:left;padding:11px 12px;font-size:12px}
#devices button.on{background:#f2f3f5;color:#14161b;font-weight:600}
#apps{display:flex;gap:10px;overflow-x:auto;min-height:170px}
.col{display:flex;flex-direction:column;align-items:center;gap:6px;font-size:11px;flex:1 0 64px}
.bar{position:relative;width:60px;height:140px;border-radius:18px;background:#2a2e37;overflow:hidden;touch-action:none;cursor:pointer}
.bar div{position:absolute;left:0;right:0;bottom:0;background:#e8eaee}
.bar span{position:absolute;left:0;right:0;bottom:8px;text-align:center;font-weight:700;color:#fff;mix-blend-mode:difference}
.col>span{max-width:72px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#extra.games{grid-template-columns:repeat(auto-fill,minmax(130px,1fr))}
#extra.games button{padding:0 0 8px;overflow:hidden;font-weight:600;font-size:12px}
#extra.games img{display:block;width:100%;aspect-ratio:2/3;object-fit:cover;margin-bottom:8px}
#extra .wide{padding:18px;font-weight:700;background:var(--panel)}
#extra.omen{grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
#extra.omen .wide{min-height:130px;font-size:17px}
#extra.screens{grid-template-columns:repeat(2,minmax(0,1fr));align-content:start}
#extra.screens h2{grid-column:1/-1}
.screenrow span{font-size:13px;color:var(--dim)}
#extra.screens .wide{min-height:90px}
#extra.screens .wide.on{background:#f2f3f5;color:#14161b}
#extra .row{text-align:left;padding:15px;background:var(--panel)}
#extra.system{grid-template-columns:repeat(auto-fit,minmax(210px,1fr));align-items:start}
.head{display:flex;justify-content:space-between;gap:8px;font-size:12px}
.head span:first-child{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.card b{font-size:18px}
.card .spark{width:100%;height:80px}
.track{height:6px;background:var(--card);border-radius:3px;overflow:hidden;margin-top:4px}
.track div{height:100%;background:var(--blue)}.track div.full{background:var(--danger)}
#pick{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;min-height:170px;border-radius:20px;background:#f2f3f5;color:#14161b;font-size:18px;font-weight:700;cursor:pointer;text-align:center;padding:16px}
#pick svg{width:46px;height:46px}#files{display:none}
#uploads{display:flex;flex-direction:column;gap:10px}
#openInbox{height:52px;font-weight:600}
#pad{flex:1!important;min-height:360px;display:flex;flex-direction:column;gap:10px;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
#surface{flex:1;min-height:220px;border-radius:24px;background:var(--panel);border:2px dashed #2f343e;touch-action:none;display:flex;align-items:center;justify-content:center;text-align:center;padding:20px;color:var(--dim);line-height:1.8}
#surface.touch{border-color:var(--blue)}
#clicks{display:grid;grid-template-columns:1fr 1fr;gap:10px}
#clicks button{height:84px;font-size:17px;font-weight:700;touch-action:none}
#clicks button.down{background:#f2f3f5;color:#14161b}
#speed{display:flex;align-items:center;gap:12px;font-size:13px;color:var(--dim)}
#speed input{flex:1;height:34px}
#typing{display:flex;gap:10px}
#typing input{flex:1;min-width:0;height:52px;border-radius:18px;border:0;background:var(--card);color:var(--text);font:16px system-ui,sans-serif;padding:0 16px;-webkit-user-select:text;user-select:text}
#typing button{height:52px;padding:0 26px;font-weight:700;background:#f2f3f5;color:#14161b}
#keys{display:flex;gap:8px}#keys button{flex:1;height:46px;font-weight:600}
#fetched{display:flex;flex-direction:column;gap:10px}
#fetched textarea{width:100%;height:110px;border-radius:14px;border:0;background:var(--card);color:var(--text);font:14px system-ui,sans-serif;padding:12px;-webkit-user-select:text;user-select:text}
#receive button{min-height:52px;font-weight:600}
.pair{display:flex;gap:10px}.pair>*{flex:1;display:flex;align-items:center;justify-content:center}
a.link{min-height:52px;border-radius:18px;background:var(--card);color:var(--text);text-decoration:none;font-weight:600}
#outfiles{display:flex;flex-direction:column;gap:8px}
#outfiles button{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:0 16px;text-align:left}
#outfiles button span:first-child{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
#sheet{position:fixed;inset:0;background:#000b;display:flex;align-items:center;justify-content:center;z-index:10;padding:20px}
#sheet .card{width:min(340px,100%);gap:10px}#sheet button{height:58px;font-weight:700}
#wtop{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
#gear{display:flex;flex-direction:column;gap:6px;flex:1;max-width:170px;min-width:0}
#gear div{background:#14161b;color:#f2f3f5;border-radius:12px;padding:5px 10px 7px;font-size:11px;font-weight:600}
#gear p{margin:0;display:flex;justify-content:space-between;gap:6px;white-space:nowrap}
#gear p span:first-child{overflow:hidden;text-overflow:ellipsis}
#gear u{display:block;height:4px;border-radius:2px;background:#353a45;margin-top:4px;overflow:hidden}
#gear i{display:block;height:4px;background:var(--on)}
#gear div.low{background:#5c1a1e}#gear div.low i{background:#ff5a60}#gear div.low p span:last-child{color:#ff8a8f}
#quick:empty{display:none}
#edit{position:fixed;inset:0;background:#000b;display:flex;align-items:center;justify-content:center;z-index:10;padding:20px}
#edit .card{width:min(560px,100%);max-height:100%;overflow-y:auto;gap:10px}#edit strong{font-size:18px}
.choices{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.choices button{min-height:46px;font-weight:600;color:var(--dim);background:none;border:2px solid #2a2e37}
.choices button.on{background:#2a2e37;color:#fff}.choices button.on::before{content:"✓ "}
#edit button.ok{min-height:52px;background:#f2f3f5;color:#14161b;font-weight:700}#edit .card>button{min-height:46px;flex:none}
.hide{display:none!important}
@media(max-width:1100px){#quick{width:74px;padding:8px}#quick button{justify-content:center;padding:0}#quick span{display:none}
aside{width:250px}#dial{width:180px;height:180px}}
@media(max-width:760px){#app{height:auto}#body{flex-wrap:wrap}#quick{width:auto;flex:1;flex-direction:row;flex-wrap:wrap}
#quick button{flex:1 0 56px}nav{width:100%;flex-direction:row;overflow-x:auto}nav button{min-width:60px}
main,aside{flex:1 0 100%;width:auto}.duo{grid-template-columns:1fr}}
</style>
<div id="app">
<header><span id="clock">–</span><span id="date"></span><span id="wshort"></span><span id="host">bağlanıyor</span></header>
<div id="offline" class="hide" role="alert"><strong>Bağlantı kesildi. Bilgisayar uykuda veya kapalı olabilir.</strong><span id="since"></span></div>
<div id="body">
<nav id="nav"></nav>
<section id="quick"></section>
<main>
<div id="msg"></div>
<div class="duo" id="cards">
<section class="card" id="weather"><div id="wtop"><div><h2 id="city">Hava durumu</h2><div id="wtemp">–</div></div><div id="gear" class="hide"></div></div><div id="wtext">yükleniyor</div></section>
<section class="card" id="micCard"><div><h2>Mikrofon</h2><div id="micText">–</div></div>
<div id="micRow"><span data-icon="mic"></span><button id="mic" aria-label="Mikrofon aç / kapat"><i></i></button></div></section>
</div>
<div id="tabs"></div><div id="grid"></div><div id="extra"></div>
<section class="card hide" id="send">
<h2>Bilgisayara gönder</h2>
<label id="pick"><span data-icon="up"></span>Video, ekran kaydı ya da fotoğraf seç<input id="files" type="file" multiple></label>
<div>Dosyalar bilgisayarda TabletDeck › Gelenler klasörüne kaydedilir. Gönderim bitene kadar bu sayfayı açık tut.</div>
<div id="uploads"></div>
<button id="openInbox">Klasörü bilgisayarda aç</button></section>
<section class="card hide" id="receive">
<h2>Bilgisayardan al</h2>
<button id="getClip">Panodaki metni al</button>
<div id="fetched"></div>
<div>Bilgisayarda TabletDeck › Gidenler klasörüne koyduğun dosyalar burada görünür.</div>
<div id="outfiles"></div>
<button id="openOutbox">Gidenler klasörünü bilgisayarda aç</button></section>
<div id="pad" class="hide">
<div id="typing"><input id="typed" type="text" autocomplete="off" placeholder="Bilgisayara yazılacak metin" aria-label="Bilgisayara yazılacak metin"><button id="typeIt">Yaz</button></div>
<div id="keys"><button data-k="backspace">⌫ Sil</button><button data-k="enter">Enter</button><button data-k="esc">Esc</button><button data-k="tab">Tab</button><button data-k="left" aria-label="Sol ok">←</button><button data-k="up" aria-label="Yukarı ok">↑</button><button data-k="down" aria-label="Aşağı ok">↓</button><button data-k="right" aria-label="Sağ ok">→</button></div>
<div id="surface">Parmağını kaydır: imleç hareket eder<br>Dokun: sol tık · İki parmakla dokun: sağ tık<br>İki parmakla kaydır: sayfayı kaydırır<br>Sürüklemek için Sol tık'ı basılı tutup burada kaydır</div>
<div id="clicks"><button data-b="left">Sol tık</button><button data-b="right">Sağ tık</button></div>
<label id="speed">İmleç hızı<input type="range" min="0.6" max="3.6" step="0.2"></label></div>
<div id="dash">
<section class="card">
<div class="nums">
<div><h2>İşlemci</h2><strong id="cpu">–</strong><small id="cputemp">–</small></div>
<div><h2>Ekran kartı</h2><strong id="gpu">–</strong><small id="gputemp">–</small></div>
<div><h2>RAM</h2><strong id="ram">–</strong><small id="ramtext">–</small></div></div>
<svg id="chart" viewBox="0 0 300 80" preserveAspectRatio="none" role="img" aria-label="İşlemci ve ekran kartı grafiği"><polyline id="lineCpu"/><polyline id="lineGpu" style="stroke:var(--purple)"/></svg>
</section>
<section class="card"><h2>Müzik ve video</h2><div class="media">
<button data-act="prev"><span data-icon="prev"></span>Geri</button>
<button data-act="play"><span data-icon="play"></span>Oynat, durdur</button>
<button data-act="next"><span data-icon="next"></span>İleri</button></div></section>
</div>
</main>
<aside>
<section class="card"><h2>Ses</h2>
<svg id="dial" viewBox="0 0 220 220" role="slider" aria-label="Genel ses" aria-valuemin="0" aria-valuemax="100">
<circle cx="110" cy="110" r="102" fill="none" stroke="#2a2e37" stroke-width="12"/>
<circle id="arc" cx="110" cy="110" r="102" fill="none" stroke="#f2f3f5" stroke-width="12" stroke-linecap="round" stroke-dasharray="0 641" transform="rotate(-90 110 110)"/>
<circle cx="110" cy="110" r="80" fill="none" stroke="#565b66" stroke-width="14" stroke-dasharray="2 8.47"/>
<circle cx="110" cy="110" r="66" fill="#1e2128"/>
<text id="volText" x="110" y="128" text-anchor="middle" font-size="52">–</text></svg>
<button id="speaker">Hoparlör</button>
<div id="devices"></div></section>
<section class="card"><h2>Uygulama sesleri</h2><div id="apps"></div></section>
</aside>
</div></div>
<div id="sheet" class="hide"><section class="card"><h2>Bilgisayar ne zaman kapansın?</h2>
<button data-delay="later30">30 dakika sonra</button><button data-delay="later">1 saat sonra</button><button data-delay="later120">2 saat sonra</button>
<button data-delay="">Vazgeç</button></section></div>
<script>
const code=location.hash.slice(1);
if(code)history.replaceState(null,"","/");
const store=(k,v)=>{try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}};
let pin=code||store("pin")||prompt("Bilgisayarda görünen PIN:"),list=[],page="\u0001home",sub="Genel";
const $=id=>document.getElementById(id);
// a wrong PIN stops all requests, so a stale tab cannot lock this device out
let halted="";
window.onhashchange=()=>location.reload();
// Bilgisayardan 6 saniye ses gelmezse haber ver, düğmeleri kapat ve bekleyen istekleri
// iptal et; şimdi basılan bir düğme bilgisayar uyanınca çalışmasın.
const SILENCE=6000,LOST="Bağlantı kesildi",waiting=new Set();
let heard=Date.now(),fresh=0,offline=false,tick=Date.now();
async function request(path,options={}){
  if(offline&&path!="/state")throw LOST;
  const stop=new AbortController();waiting.add(stop);
  const limit=path=="/state"&&setTimeout(()=>stop.abort(),SILENCE);
  try{
    const r=await fetch(path,{...options,headers:{"X-Pin":pin},signal:stop.signal});
    const body=await r.text();heard=Date.now();
    return {ok:r.ok,status:r.status,json:()=>JSON.parse(body)}
  }catch(e){throw LOST}
  finally{clearTimeout(limit);waiting.delete(stop)}
}
function connection(lost){
  if(lost==offline)return;
  offline=lost;
  $("app").classList.toggle("stale",lost);$("body").inert=lost;$("offline").classList.toggle("hide",!lost);
  if(lost){
    $("since").textContent=fresh?"Son güncelleme: "+new Date(fresh).toLocaleTimeString("tr-TR"):"";
    $("host").textContent="bağlantı yok";$("host").classList.add("off");
    $("sheet").classList.add("hide");fail("");
    waiting.forEach(x=>x.abort());
    document.querySelectorAll("#clicks button").forEach(e=>letGo(e.dataset.b,e))
  }else{fail("");weather();gearList()}
}
function watch(){
  const now=Date.now();
  // tabletin kendisi uyumuş: önce bilgisayara cevap için süre tanı
  if(now-tick>3000&&!offline)heard=now;
  tick=now;
  if(!halted&&now-heard>SILENCE)connection(true)
}
async function api(path,post){
  if(halted){fail(halted);throw halted}
  const r=await request(path,{method:post?"POST":"GET"});
  if(r.status==403){try{delete localStorage.pin}catch(e){}halted="PIN yanlış, sayfayı yenile.";fail(halted);throw halted}
  if(r.status==429){if(!halted){halted="Çok fazla yanlış PIN denendi. 1 dakika bekleyip sayfayı yenile.";setTimeout(()=>{if(halted=="Çok fazla yanlış PIN denendi. 1 dakika bekleyip sayfayı yenile.")halted=""},61000)}throw halted}
  if(!r.ok)throw "Hata (sürüm 4): "+(r.json().error||r.status);
  return r.json()
}
const fail=x=>$("msg").textContent=x;
const make=(tag,text,cls)=>{const e=document.createElement(tag);if(text)e.textContent=text;if(cls)e.className=cls;return e};
const buzz=()=>navigator.vibrate&&navigator.vibrate(30);
const send=path=>{buzz();return api(path,true).then(()=>{fail("");state();return true}).catch(x=>{fail(x);return false})};
const PATHS={home:"M3 11l9-8 9 8M5 10v10h14V10",grid:"M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
pad:"M6 7h12a4 4 0 014 4l-1 6a2 2 0 01-3.5 1L15 15H9l-2.5 3A2 2 0 013 17l-1-6a4 4 0 014-4z",chart:"M4 20V10M10 20V4M16 20v-7M22 20H2",
bolt:"M13 2L4 14h7l-1 8 9-12h-7z",win:"M3 4h18v16H3zM3 9h18",full:"M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5",
eye:"M3 3l18 18M10 6h1c6 0 10 6 10 6a17 17 0 01-3 3.5M6 7.5C3.500 9.500 2 12 2 12s4 6 10 6h2",timer:"M12 7v6l4 2M12 4a9 9 0 100 18 9 9 0 000-18z",
moon:"M20 14A8 8 0 1110 4a6 6 0 0010 10z",screen:"M3 5h18v12H3zM8 21h8",cut:"M4 4h6M4 4v6M20 4h-6M20 4v6M4 20h6M4 20v-6M20 20h-6M20 20v-6",
rocket:"M12 3c4 2 5 7 3 12H9C7 10 8 5 12 3zM9 15l-3 4M15 15l3 4",
fan:"M12 12c0-8 7-8 6-3-1 2-3 3-6 3zM12 12c7 4 3 10 0 6-1-2-1-4 0-6zM12 12c-7 4-10-2-5-3 2 0 4 1 5 3z",
mic:"M9 6a3 3 0 016 0v5a3 3 0 01-6 0zM5 11a7 7 0 0014 0M12 18v3",prev:"M19 5l-9 7 9 7zM6 5v14",play:"M8 5l11 7-11 7z",next:"M5 5l9 7-9 7zM18 5v14",up:"M12 16V4M7 9l5-5 5 5M4 16v4h16v-4",
edit:"M4 20h4L19 9l-4-4L4 16zM13 7l4 4",
mouse:"M12 3a6 6 0 016 6v6a6 6 0 01-12 0V9a6 6 0 016-6zM12 3v7M6 10h12"};
const svg=name=>'<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="'+PATHS[name]+'"/></svg>';
document.querySelectorAll("[data-icon]").forEach(e=>e.innerHTML=svg(e.dataset.icon));
const HOME="\u0001home",BTN="\u0001btn",STEAM="\u0001steam",OMEN="\u0001omen",OPEN="\u0001open",SYS="\u0001sys",SEND="\u0001send",MOUSE="\u0001mouse",SCREEN="\u0001screen";
const NAV=[[HOME,"home","Ana"],[BTN,"grid","Düğmeler"],[MOUSE,"mouse","Fare"],[STEAM,"pad","Steam"],[SYS,"chart","Sistem"],[OMEN,"bolt","OMEN"],[OPEN,"win","Açık"],[SCREEN,"screen","Ekran"],[SEND,"up","Gönder"]];
let shown="",running=0,before=null,flags={};
const QUICK=["boss","later","dark","screenoff","shot","boost","fan"];
let hidden=new Set((store("hidden")||"").split(",").filter(Boolean));
const pageNames=()=>[...new Set(list.map(b=>b.page||"Genel"))];
function navigate(id){page=id;fail("");draw();state()}
function menu(){
  const items=NAV.filter(([id])=>!hidden.has(id.slice(1))).map(([id,icon,label])=>{
    const e=make("button","",id==page?"on":"");e.innerHTML=svg(icon);e.append(label);e.title=label;e.onclick=()=>navigate(id);return e});
  const f=make("button");f.innerHTML=svg("full");f.append("Tam ekran");
  f.onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
  const ed=make("button");ed.innerHTML=svg("edit");ed.append("Düzenle");ed.title=ed.textContent;ed.onclick=editMenu;
  $("nav").replaceChildren(...items,ed,f)
}
function quick(){
  const items=[[flags.boss?"Geri getir":"Patron geldi","eye","#ff7a70",()=>send("/action?name=boss"),flags.boss],
    [flags.later?"İptal et · "+flags.left+" dk kaldı":"Zamanlı kapat","timer","#ffb35c",()=>{
      if(flags.later)return send("/action?name=cancel");
      $("sheet").classList.remove("hide")},flags.later],
    ["Karanlık mod","moon","#b7a1ff",()=>send("/action?name=dark"),flags.dark],
    ["Ekranı kapat","screen","#7fb4ff",()=>{if(confirm("Bilgisayarın ekranı kapatılsın mı?"))send("/action?name=screenoff")}],
    ["Ekran görüntüsü","cut","#5fd9c4",()=>send("/action?name=shot").then(ok=>ok&&fail("Resimler klasörüne kaydedildi."))],
    ["RAM temizle","rocket","#e6e8ec",()=>{fail("Temizleniyor…");send("/action?name=boost")}],
    ["Fan MAX","fan","#ff8fb8",()=>{fail("Uygulanıyor…");send("/omen?mode=max")}]];
  const key=JSON.stringify([flags.boss,flags.later,flags.dark,flags.left,[...hidden]]);
  if($("quick").dataset.key==key)return;$("quick").dataset.key=key;
  $("quick").replaceChildren(...items.filter((x,i)=>!hidden.has(QUICK[i])).map(([label,icon,color,run,on])=>{
    const e=make("button","",on?"on":""),b=make("b");b.style.background=color;b.innerHTML=svg(icon);
    e.title=label;e.append(b,make("span",label));e.onclick=()=>{buzz();run()};return e}))
}
function editMenu(){
  const veil=make("div");veil.id="edit";
  const card=make("section",null,"card");
  const apply=()=>{store("hidden",[...hidden].join(","));menu();quick()};
  const group=(title,entries)=>{
    const box=make("div",null,"choices");
    box.append(...entries.map(([key,label])=>{
      const e=make("button",label,hidden.has(key)?"":"on");
      e.onclick=()=>{hidden.has(key)?hidden.delete(key):hidden.add(key);e.className=hidden.has(key)?"":"on";
        if(page.slice(1)==key)navigate(HOME);apply()};
      return e}));
    return [make("h2",title),box]};
  const all=make("button","Hepsini göster");
  all.onclick=()=>{hidden.clear();apply();veil.remove();editMenu()};
  const ok=make("button","Tamam","ok");ok.onclick=()=>veil.remove();
  const names=["Patron geldi", "Zamanlı kapat", "Karanlık mod", "Ekranı kapat", "Ekran görüntüsü", "RAM temizle", "Fan MAX"];
  card.append(make("strong","Göster veya gizle"),
    ...group("Menü",NAV.slice(1).map(([id,,label])=>[id.slice(1),label])),
    ...group("Hızlı işlemler",QUICK.map((key,i)=>[key,names[i]])),all,ok);
  veil.append(card);document.body.append(veil)
}
function buttons(name){
  list.forEach((b,i)=>{
    if((b.page||"Genel")!=name)return;
    const e=make("button"),s=make(b.image?"img":"span");
    if(b.image){s.src=b.image;s.alt=""}else s.textContent=b.icon;
    e.append(s,b.label);e.dataset.type=b.type;
    e.onclick=()=>{
      if(b.type=="power"&&b.value!="cancel"&&!confirm(b.label+": emin misin?"))return;
      send("/press?i="+i)};
    $("grid").append(e)})
}
function draw(){
  menu();
  const home=page==HOME;
  for(const id of ["quick","cards","dash"])$(id).classList.toggle("hide",!home);
  $("tabs").replaceChildren();$("grid").replaceChildren();$("extra").replaceChildren();$("extra").className="";shown="";
  $("send").classList.toggle("hide",page!=SEND);
  $("receive").classList.toggle("hide",page!=SEND);
  outKey="";
  $("pad").classList.toggle("hide",page!=MOUSE);
  document.querySelector("aside").classList.toggle("hide",page==MOUSE);
  if(page==SEND)return outgoing();
  if(page==MOUSE)return;
  if(home)return buttons(pageNames()[0]);
  if(page==STEAM)return library();
  if(page==OMEN)return omen();
  if(page==OPEN)return opened();
  if(page==SYS)return system();
  if(page==SCREEN)return screens();
  const names=pageNames();if(!names.includes(sub))sub=names[0];
  $("tabs").replaceChildren(...names.map(n=>{
    const e=make("button",n,n==sub?"on":"");e.onclick=()=>{sub=n;draw();state()};return e}));
  buttons(sub)
}
function omen(){
  const box=$("extra");box.className="omen";
  box.replaceChildren(...[["max","🔥 Performans + Fan MAX"],["perfauto","⚡ Performans + Fan Auto"],
    ["default","🍃 Default + Fan Auto"]].map(([mode,label])=>{
    const e=make("button",label,"wide");
    e.onclick=()=>{buzz();e.disabled=true;fail("Uygulanıyor…");
      api("/omen?mode="+mode,true).then(()=>fail("Tamam: "+label)).catch(fail).finally(()=>e.disabled=false)};
    return e}))
}
function screens(){
  api("/displays").then(x=>{
    if(page!=SCREEN)return;
    const box=$("extra");box.className="screens";
    const modes=[["internal","Sadece bilgisayar ekranı"],["clone","Yinele"],["extend","Uzat"],["external","Sadece ikinci ekran"]];
    const buttons=modes.map(([mode,label])=>{
      const e=make("button",label,"wide"+(x.mode==mode?" on":""));
      e.onclick=()=>{buzz();
        if((mode=="internal"||mode=="external")&&!confirm(label+": bilgisayarın ekranları değiştirilsin mi?"))return;
        fail("Değiştiriliyor…");
        api("/display?mode="+mode,true).then(()=>{fail("");setTimeout(screens,2500)}).catch(fail)};
      return e});
    const list=x.screens.map(m=>{
      const e=make("div",null,"card screenrow");
      e.append(make("b",m.name||(m.internal?"Bilgisayar ekranı":"Harici ekran")),make("span",m.kind+" · "+(m.active?"açık":"kapalı")));
      return e});
    box.replaceChildren(make("h2","Bağlı ekranlar"),...list,make("h2","Yansıtma modu"),...buttons)
  }).catch(fail)
}
function opened(){
  Promise.all([api("/windows"),api("/tray").catch(()=>[])]).then(([all,tray])=>{
    if(page!=OPEN)return;
    const key=JSON.stringify([all,tray]);if(key==shown)return;shown=key;
    const close=(path,question)=>{if(!confirm(question))return;
      send(path).then(()=>setTimeout(opened,1000))};
    const every=make("button","✖ Tüm pencereleri kapat","wide");
    every.onclick=()=>close("/closeall","Açık pencerelerin hepsi kapatılsın mı?");
    const row=(text,run)=>{const e=make("button",text,"row");e.onclick=run;return e};
    const short=a=>a.replace(/\.exe$/i,"");
    $("extra").replaceChildren(every,
      ...all.map(w=>row(short(w.app)+"  —  "+w.title+"   ✕",
        ()=>close("/closewin?id="+w.id,w.title+" kapatılsın mı?"))),
      ...(tray.length?[make("h2","Saatin yanında simge olarak çalışanlar")]:[]),
      ...tray.map(t=>row(short(t.app)+"   ✕",
        ()=>close("/closetray?app="+encodeURIComponent(t.app),short(t.app)+" tamamen kapatılsın mı?"))))
  }).catch(fail)
}
function library(){
  api("/games").then(all=>{
    if(page!=STEAM)return;
    const box=$("extra");box.className="games";
    if(!all.length)return fail("Kurulu Steam oyunu bulunamadı.");
    box.replaceChildren(...all.map(g=>{
      const e=make("button"),img=make("img"),base="https://cdn.cloudflare.steamstatic.com/steam/apps/"+g.id+"/";
      img.src=base+"library_600x900.jpg";img.alt="";
      img.onerror=()=>{img.onerror=()=>img.remove();img.src=base+"header.jpg"};
      e.append(img,g.name);e.onclick=()=>send("/game?id="+g.id);
      return e}))
  }).catch(fail)
}
// ---- geçmiş ve grafikler ----
const GRAPHS=[["cpu","İşlemci","%",100],["cputemp","İşlemci ısısı"," °C",100],
  ["ram","RAM","%",100],["gpu","Ekran kartı","%",100],["gputemp","GPU ısısı"," °C",100]];
const history_={cpu:[],cputemp:[],ram:[],gpu:[],gputemp:[]};
const number=(x,key)=>{
  if(key=="ram"){if(!x.ram)return NaN;const [a,b]=x.ram.split("/").map(parseFloat);return Math.round(a/b*100)}
  return parseFloat(String(x[key]||"").replace("%",""))};
function record(x){
  for(const [key] of GRAPHS){const v=number(x,key),h=history_[key];h.push(isNaN(v)?null:v);if(h.length>60)h.shift()}
}
const points=(h,max)=>h.map((v,i)=>v==null?null:(i+60-h.length)*(300/59)+","+(78-Math.min(v,max)/max*76))
  .filter(Boolean).join(" ");
function graph([key,title,unit,max]){
  const h=history_[key],last=h[h.length-1],card=make("div","","card"),head=make("div","","head");
  head.append(make("span",title),make("b",last==null?"–":Math.round(last)+unit));card.append(head);
  card.insertAdjacentHTML("beforeend",'<svg class="spark" viewBox="0 0 300 80" preserveAspectRatio="none"><polyline points="'+points(h,max)+'"/></svg>');
  return card
}
function bar(label,value,percent){
  const row=make("div"),head=make("div","","head"),track=make("div","","track"),fill=make("div");
  head.append(make("span",label),make("span",value));
  fill.style.width=percent+"%";if(percent>90)fill.className="full";
  track.append(fill);row.append(head,track);return row
}
function card(title,...rows){const c=make("div","","card");c.append(make("h2",title),...rows);return c}
function system(){
  api("/system").then(x=>{
    if(page!=SYS)return;
    const box=$("extra");box.className="system";
    const most=x.top.length?x.top[0].mb:1,hours=Math.floor(x.uptime/3600),mins=Math.floor(x.uptime%3600/60);
    box.replaceChildren(...GRAPHS.map(graph),
      card("En çok RAM kullananlar",...x.top.map(t=>bar(t.name.replace(/\.exe$/i,""),
        t.mb>1024?(t.mb/1024).toFixed(1)+" GB":t.mb+" MB",t.mb/most*90))),
      card("Diskler",...x.disks.map(d=>bar(d.name,d.free+" GB boş / "+d.total+" GB",d.percent))),
      card("Ağ",make("div","⬇ İndirme: "+x.down+" MB/sn"),make("div","⬆ Yükleme: "+x.up+" MB/sn")),
      card("Açık kalma süresi",make("div",hours+" saat "+mins+" dakika")))
  }).catch(fail)
}
// ---- ses ----
let level=0,dragging=false,lastSent=0;
function showVolume(v){level=v;$("volText").textContent=v;$("arc").setAttribute("stroke-dasharray",(v*6.41)+" 641");
  $("arc").style.opacity=v?1:0;$("dial").setAttribute("aria-valuenow",v)}
function turn(e,done){
  const r=$("dial").getBoundingClientRect();
  let angle=Math.atan2(e.clientX-r.left-r.width/2,-(e.clientY-r.top-r.height/2))/(2*Math.PI);
  let v=Math.round((angle<0?angle+1:angle)*100);
  if(dragging&&Math.abs(v-level)>50)v=level>50?100:0;  // tepeden öbür uca atlamasın
  showVolume(v);
  if(done||Date.now()-lastSent>150){lastSent=Date.now();api("/volume?v="+v,true).catch(fail)}
}
$("dial").onpointerdown=e=>{$("dial").setPointerCapture(e.pointerId);turn(e);dragging=true};
$("dial").onpointermove=e=>{if(dragging)turn(e)};
$("dial").onpointerup=e=>{if(dragging){turn(e,true);dragging=false;buzz()}};
$("dial").onpointercancel=()=>dragging=false;
let appNames="",deviceKey="";
const NAMES={chrome:"Chrome",msedge:"Edge",steam:"Steam"};
function column(a){
  const col=make("div","","col"),track=make("div","","bar"),fill=make("div"),value=make("span");
  const short=a.name.replace(/\.exe$/i,""),label=NAMES[short.toLowerCase()]||short;
  let held=false,sent=0,v=0;
  const paint=n=>{v=n;fill.style.height=n+"%";value.textContent=n};
  col.set=n=>{if(!held)paint(n)};
  const slide=(e,done)=>{
    const r=track.getBoundingClientRect();
    paint(Math.max(0,Math.min(100,Math.round((r.bottom-e.clientY)/r.height*100))));
    if(done||Date.now()-sent>200){sent=Date.now();api("/appvolume?name="+encodeURIComponent(a.name)+"&v="+v,true).catch(fail)}};
  track.onpointerdown=e=>{track.setPointerCapture(e.pointerId);held=true;slide(e)};
  track.onpointermove=e=>{if(held)slide(e)};
  track.onpointerup=e=>{if(held){slide(e,true);held=false}};
  track.onpointercancel=()=>held=false;
  track.setAttribute("aria-label",label);col.title=label;
  track.append(fill,value);col.append(track,make("span",label));paint(a.volume);return col
}
function appVolumes(){
  api("/apps").then(apps=>{
    const names=JSON.stringify(apps.map(a=>a.name));
    if(names!=appNames){appNames=names;$("apps").replaceChildren(...apps.map(column));
      if(!apps.length)$("apps").textContent="Ses çalan uygulama yok"}
    else apps.forEach((a,i)=>$("apps").children[i].set(a.volume))
  }).catch(()=>{})
}
function devices(){
  api("/outputs").then(outs=>{
    const key=JSON.stringify(outs);if(key==deviceKey)return;deviceKey=key;
    $("devices").replaceChildren(...outs.map(d=>{
      const e=make("button",d.name,d.active?"on":"");
      e.onclick=()=>send("/output?id="+encodeURIComponent(d.id)).then(devices);
      return e}))
  }).catch(()=>{})
}
function marks(x){
  $("speaker").classList.toggle("muted",x.speaker===true);
  $("speaker").textContent=x.speaker===true?"Hoparlör kapalı · aç":"Hoparlör açık · sustur";
  $("micCard").classList.toggle("muted",x.muted===true);
  $("micText").textContent=x.muted===true?"Kapalı · seni kimse duymuyor":x.muted===false?"Açık · seni duyuyorlar":"Mikrofon bulunamadı";
  document.querySelectorAll('[data-type="mic"]').forEach(e=>e.classList.toggle("muted",x.muted===true))
}
// oyun açılınca Oyun sayfasına (yoksa Steam'e) geç, kapanınca geri dön
function follow(game){
  if(game&&!running&&page!=MOUSE){before=page;if(pageNames().includes("Oyun")){sub="Oyun";page=BTN}else page=STEAM;draw()}
  else if(!game&&running&&before){page=before;draw()}
  running=game
}
function state(){
  api("/state").then(x=>{
    fresh=Date.now();connection(false);
    $("host").textContent=(x.host||"bilgisayar")+" bağlı";$("host").classList.remove("off");
    follow(x.game||0);record(x);
    flags={boss:x.boss,later:x.later,dark:x.dark,left:x.left};quick();
    if(page==SEND)outgoing();
    if(page==OPEN)opened();
    if(page==SYS)system();
    marks(x);
    for(const k of ["cpu","gpu","cputemp","gputemp"])$(k).textContent=x[k]||"–";
    const ram=number(x,"ram");$("ram").textContent=isNaN(ram)?"–":"%"+ram;$("ramtext").textContent=x.ram||"–";
    $("lineCpu").setAttribute("points",points(history_.cpu,100));$("lineGpu").setAttribute("points",points(history_.gpu,100));
    if(!dragging&&x.volume!=null)showVolume(x.volume)
  }).catch(()=>{$("host").textContent="bağlantı yok";$("host").classList.add("off")});
  if(offline)return;
  appVolumes();devices()
}
// ---- G HUB cihazları ----
function gearList(){
  api("/gear").then(all=>{
    $("gear").classList.toggle("hide",!all.length);
    $("gear").replaceChildren(...all.map(d=>{
      const low=d.percent!=null&&d.percent<20&&!d.charging;
      const box=make("div","",low?"low":""),line=make("p");
      line.append(make("span",d.name+(d.kind?" · "+d.kind:"")),
        make("span",d.percent!=null?(d.charging?"⚡":"")+"%"+d.percent:d.wireless?"–":"USB"));
      box.append(line);
      if(d.percent!=null){const u=make("u"),i=make("i");i.style.width=d.percent+"%";u.append(i);box.append(u)}
      return box}))
  }).catch(()=>$("gear").classList.add("hide"))
}
// ---- kapatma süresi ----
document.querySelectorAll("#sheet button").forEach(e=>e.onclick=()=>{
  $("sheet").classList.add("hide");if(e.dataset.delay)send("/action?name="+e.dataset.delay)});
// ---- klavye (sırayla gider) ----
let kq=Promise.resolve();
function kpost(path,body){
  kq=kq.then(async()=>{
    if(halted)throw halted;
    const r=await request(path,{method:"POST",body});
    if(!r.ok)throw "Yazılamadı ("+r.status+")";
    fail("")
  }).catch(x=>fail(String(x)));
  return kq
}
function typeText(){
  const text=$("typed").value;if(!text)return false;
  buzz();$("typed").value="";kpost("/type",text);return true
}
$("typeIt").onclick=typeText;
$("typed").onkeydown=e=>{if(e.key=="Enter"&&!e.isComposing){e.preventDefault();if(!typeText())kpost("/key?k=enter")}};
document.querySelectorAll("#keys button").forEach(e=>e.onclick=()=>{buzz();kpost("/key?k="+e.dataset.k)});
// ---- bilgisayardan alma ----
let outKey="";
const sizeText=n=>n>=2**30?(n/2**30).toFixed(1)+" GB":n>=2**20?(n/2**20).toFixed(1)+" MB":Math.ceil(n/1024)+" KB";
function outgoing(){
  api("/outbox").then(all=>{
    if(page!=SEND)return;
    const key=JSON.stringify(all);if(key==outKey)return;outKey=key;
    $("outfiles").replaceChildren(...all.map(f=>{
      const e=make("button");e.append(make("span",f.name),make("span",sizeText(f.size)+"  ⬇"));
      e.onclick=()=>{buzz();api("/dllink?name="+encodeURIComponent(f.name),true).then(x=>{
        const a=make("a");a.href=x.url;a.download=f.name;document.body.append(a);a.click();a.remove();fail("")}).catch(fail)};
      return e}));
    if(!all.length)$("outfiles").textContent="Klasör şu an boş."
  }).catch(fail)
}
$("getClip").onclick=()=>{buzz();api("/clipboard").then(x=>{
  fail("");
  if(!x.text){$("fetched").textContent="Panoda metin yok.";return}
  const area=make("textarea");area.value=x.text;area.readOnly=true;
  const row=make("div","","pair"),copy=make("button","Kopyala");
  copy.onclick=()=>{area.select();area.setSelectionRange(0,area.value.length);
    copy.textContent=document.execCommand("copy")?"Kopyalandı ✓":"Basılı tutup kopyala"};
  row.append(copy);
  const address=x.text.trim();
  if(/^https?:\/\/\S+$/i.test(address)){const a=make("a","Bağlantıyı aç","link");a.href=address;a.target="_blank";a.rel="noopener noreferrer";row.append(a)}
  $("fetched").replaceChildren(area,row)}).catch(fail)};
$("openOutbox").onclick=()=>send("/openoutbox");
// ---- tabletten fare ----
const mq=[];let mbusy=false;
function mpost(a,x=0,y=0,b="left"){
  const last=mq[mq.length-1];
  if((a=="move"||a=="scroll")&&last&&last.a==a){last.x+=x;last.y+=y}else mq.push({a,x,y,b});
  pump()
}
function pump(){
  if(mbusy||!mq.length)return;
  mbusy=true;const m=mq.shift();
  api("/mouse?a="+m.a+"&x="+m.x+"&y="+m.y+"&b="+m.b,true).then(()=>fail("")).catch(x=>{mq.length=0;fail(x)})
    .finally(()=>{mbusy=false;pump()})
}
const fingers=new Map();let most=0,moved=false,began=0,restX=0,restY=0,wheelX=0,wheelY=0;
const speed=document.querySelector("#speed input");
speed.value=store("speed")||1.6;speed.oninput=()=>store("speed",speed.value);
const surface=$("surface");
surface.onpointerdown=e=>{
  e.preventDefault();surface.setPointerCapture(e.pointerId);
  if(!fingers.size){most=0;moved=false;began=Date.now();restX=restY=wheelX=wheelY=0}
  fingers.set(e.pointerId,{x:e.clientX,y:e.clientY,sx:e.clientX,sy:e.clientY});
  most=Math.max(most,fingers.size);surface.classList.add("touch")
};
surface.onpointermove=e=>{
  const f=fingers.get(e.pointerId);if(!f)return;
  const dx=e.clientX-f.x,dy=e.clientY-f.y;f.x=e.clientX;f.y=e.clientY;
  if(Math.hypot(f.x-f.sx,f.y-f.sy)>8)moved=true;
  if(!moved)return;
  if(most==1){
    // hızlı kaydırınca imleç daha uzağa gider
    const k=Number(speed.value)*Math.min(2.2,1+Math.hypot(dx,dy)/30);
    restX+=dx*k;restY+=dy*k;
    const x=Math.trunc(restX),y=Math.trunc(restY);restX-=x;restY-=y;
    if(x||y)mpost("move",x,y)
  }else{
    wheelX-=dx*3/fingers.size;wheelY+=dy*3/fingers.size;
    const x=Math.trunc(wheelX/20)*20,y=Math.trunc(wheelY/20)*20;wheelX-=x;wheelY-=y;
    if(x||y)mpost("scroll",x,y)
  }
};
const lift=(e,tap)=>{
  if(!fingers.delete(e.pointerId)||fingers.size)return;
  surface.classList.remove("touch");
  if(tap&&!moved&&Date.now()-began<300){buzz();mpost("click",0,0,most>1?"right":"left")}
};
surface.onpointerup=e=>lift(e,true);
surface.onpointercancel=e=>lift(e,false);
const pressed=new Set();
const letGo=(b,e)=>{if(!pressed.delete(b))return;e.classList.remove("down");mpost("up",0,0,b)};
document.querySelectorAll("#clicks button").forEach(e=>{
  const b=e.dataset.b;
  e.onpointerdown=ev=>{ev.preventDefault();e.setPointerCapture(ev.pointerId);
    if(pressed.has(b))return;pressed.add(b);e.classList.add("down");buzz();mpost("down",0,0,b)};
  e.onpointerup=e.onpointercancel=()=>letGo(b,e)
});
$("pad").oncontextmenu=e=>e.preventDefault();
setInterval(()=>{if(pressed.size)mpost("move")},2000);  // basılı tutarken bağlantı canlı
document.addEventListener("visibilitychange",()=>document.querySelectorAll("#clicks button").forEach(e=>letGo(e.dataset.b,e)));
// ---- dosya gönderme (sırayla) ----
let queue=Promise.resolve();
function upload(file){
  const row=make("div"),head=make("div","","head"),note=make("span","sırada"),track=make("div","","track"),fill=make("div");
  head.append(make("span",file.name),note);track.append(fill);row.append(head,track);$("uploads").prepend(row);
  queue=queue.then(()=>new Promise(done=>{
    const x=new XMLHttpRequest(),failed=text=>{note.textContent=text;fill.className="full";done()};
    x.open("POST","/upload?name="+encodeURIComponent(file.name));x.setRequestHeader("X-Pin",pin);
    x.upload.onprogress=e=>{heard=Date.now();const p=Math.round(e.loaded/e.total*100);fill.style.width=p+"%";note.textContent="%"+p};
    x.onload=()=>{
      if(x.status!=200){let why=x.status;try{why=JSON.parse(x.responseText).error||why}catch(e){}return failed("gönderilemedi: "+why)}
      fill.style.width="100%";note.textContent="gönderildi ✓";buzz();done()};
    x.onerror=()=>failed("bağlantı koptu");
    x.send(file)}))
}
$("files").onchange=()=>{[...$("files").files].forEach(upload);$("files").value=""};
$("openInbox").onclick=()=>send("/openinbox");
window.onbeforeunload=e=>{if([...$("uploads").querySelectorAll(".head span:last-child")].some(n=>/^(%|sırada)/.test(n.textContent)))e.preventDefault()};
function weather(){
  api("/weather").then(w=>{
    $("city").textContent=w.city;$("wtemp").textContent=w.temp+"°";
    $("wtext").textContent=w.text+" · en çok "+w.max+"°, en az "+w.min+"°";
    $("wshort").textContent=w.temp+"° "+w.text
  }).catch(()=>{$("wtext").textContent="alınamadı"})
}
function clock(){
  const now=new Date();
  $("clock").textContent=now.toLocaleTimeString("tr-TR",{hour:"2-digit",minute:"2-digit"});
  $("date").textContent=now.toLocaleDateString("tr-TR",{day:"numeric",month:"long",weekday:"long"})
}
$("speaker").onclick=()=>send("/mute?target=speaker");
$("mic").onclick=()=>send("/mute?target=mic");
document.querySelectorAll("[data-act]").forEach(e=>e.onclick=()=>send("/action?name="+e.dataset.act));
clock();setInterval(clock,5000);quick();
api("/buttons").then(x=>{store("pin",pin);list=x;draw();state();weather();
  setInterval(state,2000);heard=tick=Date.now();setInterval(watch,1000);setInterval(weather,600000);gearList();setInterval(gearList,30000)}).catch(fail);
</script></html>"""

def endpoint(microphone=False):
    import comtypes
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    comtypes.CoInitialize()
    dev = AudioUtilities.GetMicrophone() if microphone else AudioUtilities.GetSpeakers()
    dev = getattr(dev, "_dev", dev)
    raw = dev.Activate(IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None)
    return raw.QueryInterface(IAudioEndpointVolume)

def state():
    try:
        out = {"speaker": bool(endpoint().GetMute()),
               "volume": round(endpoint().GetMasterVolumeLevelScalar() * 100)}
    except Exception:
        return {}
    try:  # mikrofon takılı değilse diğer bilgiler yine gelsin
        out["muted"] = bool(endpoint(True).GetMute())
    except Exception:
        pass
    return out

def toggle_mute(microphone):
    device = endpoint(microphone)
    device.SetMute(not device.GetMute(), None)

def cpu_temp():
    # LibreHardwareMonitor açık ve web sunucusu etkinse okunur
    with urllib.request.urlopen("http://127.0.0.1:8085/data.json", timeout=0.5) as r:
        nodes = [json.load(r)]
    found = {}
    while nodes:
        n = nodes.pop()
        nodes += n.get("Children", [])
        if n.get("Type") == "Temperature" and "cpu" in n.get("SensorId", ""):
            number = re.match(r"[\d.,]+", n.get("Value", ""))
            if number:
                found[n["Text"]] = round(float(number[0].replace(",", ".")))
    for name, temp in found.items():
        if "Package" in name or "Tctl" in name:
            return temp
    return max(found.values()) if found else None

def stats():
    out = {}
    try:
        import psutil
        m = psutil.virtual_memory()
        out["cpu"] = f"%{psutil.cpu_percent():.0f}"
        out["ram"] = f"{m.used / 2**30:.1f} / {m.total / 2**30:.0f} GB"
    except Exception:
        pass
    try:
        out["cputemp"] = f"{cpu_temp()} °C" if cpu_temp() is not None else None
    except Exception:
        pass
    try:  # yalnızca NVIDIA ekran kartı
        line = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=temperature.gpu,utilization.gpu", "--format=csv,noheader,nounits"],
            text=True, timeout=2, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        temp, load_ = [x.strip() for x in line.splitlines()[0].split(",")]
        out["gputemp"], out["gpu"] = f"{temp} °C", f"%{load_}"
    except Exception:
        pass
    return out

def sessions():
    import comtypes
    from pycaw.pycaw import AudioUtilities
    comtypes.CoInitialize()
    return [(x.Process.name(), x.SimpleAudioVolume) for x in AudioUtilities.GetAllSessions() if x.Process]

def apps():
    found = {}
    for name_, volume in sessions():
        found[name_] = round(volume.GetMasterVolume() * 100)
    return [{"name": n, "volume": v} for n, v in sorted(found.items(), key=lambda x: x[0].lower())]

def set_app_volume(name_, level):
    for n, volume in sessions():
        if n == name_:
            volume.SetMasterVolume(level / 100, None)

def outputs():
    import comtypes
    from pycaw.pycaw import AudioUtilities
    comtypes.CoInitialize()
    enum = AudioUtilities.GetDeviceEnumerator()
    found = enum.EnumAudioEndpoints(0, 1)  # çıkış aygıtları, yalnızca etkin olanlar
    now = enum.GetDefaultAudioEndpoint(0, 1).GetId()
    result = []
    for i in range(found.GetCount()):
        device = AudioUtilities.CreateDevice(found.Item(i))
        result.append({"id": device.id, "name": device.FriendlyName, "active": device.id == now})
    return result

def set_output(target):
    # Windows'un belgelenmemiş IPolicyConfig arayüzü ile varsayılan ses çıkışını değiştirir
    import comtypes
    from ctypes import HRESULT, c_int
    from ctypes.wintypes import LPCWSTR
    comtypes.CoInitialize()
    if target not in [d["id"] for d in outputs()]:
        raise ValueError("Ses aygıtı bulunamadı")

    class IPolicyConfig(comtypes.IUnknown):
        _iid_ = comtypes.GUID("{f8679f50-850a-41cf-9c72-430f290290c8}")
        _methods_ = [comtypes.STDMETHOD(HRESULT, "unused%d" % i) for i in range(10)] + [
            comtypes.STDMETHOD(HRESULT, "SetDefaultEndpoint", [LPCWSTR, c_int])]

    policy = comtypes.CoCreateInstance(comtypes.GUID("{870af99c-171d-4f9e-af0d-e63df40c2bc9}"),
                                       IPolicyConfig, comtypes.CLSCTX_ALL)
    for role in (0, 1, 2):
        policy.SetDefaultEndpoint(target, role)

def next_output():
    found = outputs()
    if len(found) < 2:
        raise RuntimeError("Geçilecek ikinci bir ses aygıtı yok")
    now = next((n for n, d in enumerate(found) if d["active"]), -1)
    set_output(found[(now + 1) % len(found)]["id"])

def boost():
    # Microsoft PC Manager'ı açıp "Geliştir" düğmesine basar
    import uiautomation as ui
    with ui.UIAutomationInitializerInThread():
        subprocess.run(["powershell", "-NoProfile", "-Command",
            "$a = Get-StartApps -Name '*PC Manager*' | Select-Object -First 1; "
            "if (-not $a) { exit 1 }; Start-Process ('shell:AppsFolder\\' + $a.AppID)"],
            check=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        window = ui.WindowControl(searchDepth=2, Name="Microsoft PC Manager")
        if not window.Exists(10):
            raise RuntimeError("PC Manager penceresi bulunamadı")
        button = None
        for label_ in ("Geliştir", "Boost"):
            found = window.ButtonControl(searchDepth=20, Name=label_)
            if found.Exists(3):
                button = found
                break
        if button is None:
            raise RuntimeError("Geliştir düğmesi bulunamadı")
        button.GetInvokePattern().Invoke()

def power(what, seconds=3600):
    hidden = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if what == "sleep":
        import ctypes
        ctypes.windll.powrprof.SetSuspendState(0, 0, 0)
        return
    args = {"restart": ["/r", "/t", "15"], "shutdown": ["/s", "/t", "15"],
            "later": ["/s", "/t", str(seconds)], "cancel": ["/a"]}[what]
    subprocess.run(["shutdown", *args], check=True, creationflags=hidden)

def steam_key(value):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
        return winreg.QueryValueEx(k, value)[0]

def games(root=None):
    try:
        root = root or steam_key("SteamPath")
        folders = {os.path.normcase(os.path.normpath(root))}
        with open(os.path.join(root, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="ignore") as f:
            for path in re.findall(r'"path"\s+"([^"]+)"', f.read()):
                folders.add(os.path.normcase(os.path.normpath(path.replace("\\\\", "\\"))))
    except (OSError, ImportError):
        return []
    found = {}
    for folder in folders:
        apps_dir = os.path.join(folder, "steamapps")
        if not os.path.isdir(apps_dir):
            continue
        for file in os.listdir(apps_dir):
            if not (file.startswith("appmanifest_") and file.endswith(".acf")):
                continue
            with open(os.path.join(apps_dir, file), encoding="utf-8", errors="ignore") as f:
                text = f.read()
            appid = re.search(r'"appid"\s+"(\d+)"', text)
            title = re.search(r'"name"\s+"([^"]+)"', text)
            if appid and title and not re.search("Redistributable|Proton|Steam Linux|SteamVR", title[1]):
                found[appid[1]] = title[1]
    return [{"id": i, "name": n} for i, n in sorted(found.items(), key=lambda x: x[1].lower())]

def running_game():
    try:
        return int(steam_key("RunningAppID"))
    except (OSError, ImportError, ValueError):
        return 0

def start_game(appid):
    if appid not in [g["id"] for g in games()]:
        raise ValueError("Oyun bulunamadı")
    os.startfile("steam://rungameid/" + appid)

OMEN_MODES = {"max": ("Performance", True), "perfauto": ("Performance", False),
              "default": ("Default", False)}  # (mod, fan MAX mı)
omen_lock = threading.Lock()

TOPOLOGY = {"internal": 1, "clone": 2, "extend": 4, "external": 8}
PANELS = (6, 11, 13, 0x80000000)  # connector types of a built-in screen
CONNECTORS = {0: "VGA", 4: "DVI", 5: "HDMI", 10: "DisplayPort"}

@functools.lru_cache(maxsize=None)
def display_types():
    # bir kez oluşturulur: ctypes yalnızca aynı sınıfın değerlerini kabul eder
    from ctypes import Structure, c_uint16, c_uint32, c_uint64

    class LUID(Structure):
        _fields_ = [("low", c_uint32), ("high", c_uint32)]

    class Source(Structure):
        _fields_ = [("adapter", LUID), ("id", c_uint32), ("mode", c_uint32), ("status", c_uint32)]

    class Target(Structure):
        _fields_ = [("adapter", LUID), ("id", c_uint32), ("mode", c_uint32), ("tech", c_uint32),
                    ("rotation", c_uint32), ("scaling", c_uint32), ("rate", c_uint32 * 2),
                    ("order", c_uint32), ("available", c_uint32), ("status", c_uint32)]

    class Path(Structure):
        _fields_ = [("source", Source), ("target", Target), ("flags", c_uint32)]

    class Mode(Structure):
        _fields_ = [("type", c_uint32), ("id", c_uint32), ("adapter", LUID), ("data", c_uint64 * 6)]

    class Name(Structure):
        _fields_ = [("type", c_uint32), ("size", c_uint32), ("adapter", LUID), ("id", c_uint32),
                    ("flags", c_uint32), ("tech", c_uint32), ("maker", c_uint16), ("product", c_uint16),
                    ("connector", c_uint32), ("name", c_uint16 * 64), ("path", c_uint16 * 128)]

    return Path, Mode, Name

def query_displays(flags):
    import ctypes
    Path, Mode, _ = display_types()
    user32 = ctypes.windll.user32
    paths, modes, topology = ctypes.c_uint32(), ctypes.c_uint32(), ctypes.c_uint32()
    if user32.GetDisplayConfigBufferSizes(flags, ctypes.byref(paths), ctypes.byref(modes)):
        raise RuntimeError("Windows did not report the screens")
    path_list, mode_list = (Path * paths.value)(), (Mode * modes.value)()
    # the current mode (topology) is only returned for the database query (flag 4)
    if user32.QueryDisplayConfig(flags, ctypes.byref(paths), path_list, ctypes.byref(modes), mode_list,
                                 ctypes.byref(topology) if flags == 4 else None):
        raise RuntimeError("Windows did not report the screens")
    return path_list[:paths.value], topology.value

def displays():
    import ctypes
    _, _, Name = display_types()
    found = {}
    for p in query_displays(1)[0]:  # every possible path
        t = p.target
        if not t.available:
            continue
        key = (t.adapter.low, t.adapter.high, t.id)
        if key not in found:
            info = Name(type=2, size=ctypes.sizeof(Name), adapter=t.adapter, id=t.id)
            name_ = ""
            if not ctypes.windll.user32.DisplayConfigGetDeviceInfo(ctypes.byref(info)):
                name_ = bytes(info.name).decode("utf-16-le").split("\0")[0]
            found[key] = {"name": name_, "internal": t.tech in PANELS,
                          "kind": CONNECTORS.get(t.tech, "Dahili" if t.tech in PANELS else "Diğer"),
                          "active": False}
        if p.flags & 1:
            found[key]["active"] = True
    try:
        current = query_displays(4)[1]
    except RuntimeError:
        current = 0
    mode = next((n for n, v in TOPOLOGY.items() if v == current), "")
    return {"mode": mode, "screens": list(found.values())}

def set_display(mode):
    # the same four choices as Windows' Win+P menu
    import ctypes
    if ctypes.windll.user32.SetDisplayConfig(0, None, 0, None, 0x80 | TOPOLOGY[mode]):
        raise RuntimeError("Windows bu moda geçemedi. İkinci ekran bağlı mı?")

def omen(mode):
    tile, fan_max = OMEN_MODES[mode]
    with omen_lock:
        import uiautomation as ui
        with ui.UIAutomationInitializerInThread():
            omen_apply(ui, tile, fan_max)

def omen_apply(ui, tile, fan_max):
    def launch():  # OMEN'i açar, açıksa öne getirir
        subprocess.run(["powershell", "-NoProfile", "-Command",
            "$a = Get-StartApps -Name '*OMEN*' | Select-Object -First 1; "
            "if (-not $a) { exit 1 }; Start-Process ('shell:AppsFolder\\' + $a.AppID)"],
            check=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def windows():
        # Pencereler her seferinde yeniden aranır: açılış ekranı ile asıl pencere farklı olabilir
        return [w for w in ui.GetRootControl().GetChildren() if w.Name == "OMEN Gaming Hub"]

    launch()
    end = time.time() + 30
    while not windows():
        if time.time() > end:
            raise RuntimeError("OMEN Gaming Hub penceresi bulunamadı")
        time.sleep(0.5)
    windows()[0].SetActive()

    def controls():
        return [c for w in windows() for c, _ in ui.WalkControl(w, maxDepth=30)]

    def named(text):
        return [c for c in controls() if c.Name.strip() == text and visible(c.BoundingRectangle)]

    def visible(r):  # gizli öğelerin boyutu sıfırdır
        return r.right > r.left and r.bottom > r.top

    def wait(text, seconds):
        end = time.time() + seconds
        while True:
            found = named(text)
            if found or time.time() > end:
                return found
            time.sleep(0.5)

    def fail(reason):
        # Sorunu çözebilmek için penceredeki öğeleri dosyaya yaz
        with open(os.path.join(BASE, "omen_dump.txt"), "w", encoding="utf-8") as f:
            for w in windows():
                f.write(f"PENCERE {w.ClassName}\n")
            for c in controls():
                r = c.BoundingRectangle
                f.write(f"{c.ControlTypeName} | {c.Name!r} | {c.AutomationId} | "
                        f"{r.left},{r.top},{r.right},{r.bottom}\n")
        raise RuntimeError(reason + " (omen_dump.txt dosyasını gönder)")

    def press(found):
        found[-1].Click(simulateMove=False)
        time.sleep(1)

    def menu(text):  # menü adlarında büyük/küçük harf ve ek yazı fark etmesin
        return [c for c in controls() if text in c.Name.lower() and visible(c.BoundingRectangle)]

    # OMEN kapalıyken açılması uzun sürer: ayar sayfasına ulaşana kadar dene
    end = time.time() + 60
    again = time.time() + 15
    while not named("Fan Speed"):
        if time.time() > again:  # takıldıysa OMEN'i yeniden öne getir
            launch()
            again = time.time() + 15
        if time.time() > end:
            fail("OMEN ayar sayfası açılamadı")
        link = menu("performance control")
        if link:
            press(link[:1])
        else:
            laptop = menu("victus")
            if laptop:
                press(laptop[:1])
        time.sleep(2)

    mode_tile = wait(tile, 3)
    if not mode_tile:
        fail(tile + " modu bulunamadı")
    press(mode_tile)

    auto, top = wait("AUTO", 3), wait("MAX", 3)
    if auto and top:
        a, m = auto[-1].BoundingRectangle, top[-1].BoundingRectangle
    else:  # yazılar bulunamazsa yerlerini "Fan Speed" başlığına göre hesapla
        title = wait("Fan Speed", 3)
        if not title:
            fail("Fan ayarı bulunamadı")
        r = title[-1].BoundingRectangle
        width = r.right - r.left
        x, y = (r.left + r.right) // 2, (r.top + r.bottom) // 2 + round(width * 0.46)

        def label_at(dx):
            cx, w, h = x + round(width * dx), round(width * 0.2), round(width * 0.08)
            return SimpleNamespace(left=cx - w, right=cx + w, top=y - h, bottom=y + h)

        a, m = label_at(-0.72), label_at(0.72)

    def fan_is_max():
        # Seçili tarafın yazısı parlak beyaz, diğeri gri görünür
        left, right = brightness(a), brightness(m)
        if abs(left - right) < 30:
            fail(f"Fan durumu okunamadı ({left}/{right})")
        return right > left

    time.sleep(1)
    if fan_is_max() != fan_max:
        ui.Click((a.right + m.left) // 2, (a.top + a.bottom) // 2)  # iki yazının ortasındaki anahtar
        time.sleep(1.5)
        if fan_is_max() != fan_max:
            fail("Fan anahtarına tıklandı ama değişmedi")

def brightness(r):
    from PIL import ImageGrab
    img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom), all_screens=True)
    return img.convert("L").getextrema()[1]

# "Hepsini kapat" bunlara dokunmaz (tek tek kapatılabilirler)
KEEP = {"claude.exe", "librehardwaremonitor.exe"}

def open_windows():
    # görev çubuğunda görünen pencereler
    import ctypes, psutil
    from ctypes import wintypes
    user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
    result = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        h = wintypes.HWND(hwnd)
        length = user32.GetWindowTextLengthW(h)
        cloaked = ctypes.c_int(0)
        dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
        style = user32.GetWindowLongW(h, -20)
        hidden_from_taskbar = (style & 0x80) or (user32.GetWindow(h, 4) and not style & 0x40000)
        if not user32.IsWindowVisible(h) or not length or cloaked.value or hidden_from_taskbar:
            return True
        title, kind = ctypes.create_unicode_buffer(length + 1), ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, length + 1)
        user32.GetClassNameW(h, kind, 256)
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        try:
            app = psutil.Process(pid.value).name()
        except psutil.Error:
            app = ""
        if kind.value not in ("Progman", "Shell_TrayWnd") and app.lower() != "tabletdeck.exe" \
                and pid.value != os.getpid():
            result.append({"id": hwnd, "title": title.value, "app": app})
        return True

    user32.EnumWindows(visit, 0)
    return result

def post_close(hwnd):
    import ctypes
    from ctypes import wintypes
    ctypes.windll.user32.PostMessageW(wintypes.HWND(hwnd), 0x0010, 0, 0)  # WM_CLOSE

def close_window(hwnd):
    if hwnd not in [w["id"] for w in open_windows()]:
        raise ValueError("Pencere bulunamadı")
    post_close(hwnd)

def close_all():
    for w in open_windows():
        if w["app"].lower() not in KEEP:
            post_close(w["id"])

# ---- saatin yanında simge olarak çalışanlar ----
TRAY_HIDE = {"explorer.exe", "tabletdeck.exe", "securityhealthsystray.exe", "rundll32.exe",
             "python.exe", "pythonw.exe"}

def tray_names():
    # Windows 11, bildirim alanı simgesi olan programları burada tutar
    import ntpath, winreg
    names = set()
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\NotifyIconSettings") as root:
        for i in range(winreg.QueryInfoKey(root)[0]):
            try:
                with winreg.OpenKey(root, winreg.EnumKey(root, i)) as k:
                    names.add(ntpath.basename(winreg.QueryValueEx(k, "ExecutablePath")[0]).lower())
            except OSError:
                pass
    return names

def tray_processes():
    # simgesi olup şu an bu kullanıcıda çalışan süreçler: {küçük ad: [süreçler]}
    import psutil
    names, me, found = tray_names() - TRAY_HIDE, psutil.Process().username(), {}
    for p in psutil.process_iter(["name", "username"]):
        name_ = (p.info["name"] or "").lower()
        if name_ in names and p.info["username"] == me:
            found.setdefault(name_, []).append(p)
    return found

def tray_apps():
    windowed = {w["app"].lower() for w in open_windows()}  # penceresi olan yukarıda zaten var
    return [{"app": group[0].info["name"]} for name_, group in sorted(tray_processes().items())
            if name_ not in windowed]

def close_tray(app):
    import psutil
    group = tray_processes().get(app.lower())
    if not group:
        raise ValueError("Uygulama bulunamadı")
    for p in group:
        try:
            p.terminate()  # simge uygulamaları pencere kapatma isteğini dinlemez
        except psutil.NoSuchProcess:
            pass
        except psutil.AccessDenied:
            raise RuntimeError("Windows izin vermedi, bu uygulama kapatılamadı")

# ---- tabletten gelen dosyalar ----
INBOX = os.path.join(BASE, "Gelenler")

def safe_name(name_):
    # klasör yolu ve Windows'un kabul etmediği karakterler atılır
    name_ = re.sub(r'[<>:"|?*\x00-\x1f]', "_", name_.replace("\\", "/").split("/")[-1]).strip(" .")
    stem, ext = os.path.splitext(name_[-150:] or "dosya")
    if stem.upper() in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(10)), *(f"LPT{i}" for i in range(10))}:
        stem = "_" + stem
    return stem + ext

def receive(stream, name_, length):
    os.makedirs(INBOX, exist_ok=True)
    if length > shutil.disk_usage(INBOX).free - 2**30:
        raise RuntimeError("Bilgisayarda yeterli boş yer yok")
    stem, ext = os.path.splitext(safe_name(name_))
    part = os.path.join(INBOX, f"{secrets.token_hex(4)}.part")
    try:
        with open(part, "wb") as f:
            left = length
            while left:
                chunk = stream.read(min(left, 1 << 20))
                if not chunk:
                    raise RuntimeError("Aktarım yarıda kesildi")
                f.write(chunk)
                left -= len(chunk)
        n, final = 1, os.path.join(INBOX, stem + ext)
        while os.path.exists(final):  # aynı adlı dosyanın üstüne yazma
            n += 1
            final = os.path.join(INBOX, f"{stem} ({n}){ext}")
        os.rename(part, final)
    finally:
        if os.path.exists(part):
            os.remove(part)
    return os.path.basename(final)

net_last = None

def system_info():
    global net_last
    import psutil
    disks = []
    for part in psutil.disk_partitions():
        try:
            u = psutil.disk_usage(part.mountpoint)
        except OSError:  # boş CD sürücüsü gibi
            continue
        disks.append({"name": part.device.rstrip("\\"), "percent": round(u.percent),
                      "free": round(u.free / 2**30), "total": round(u.total / 2**30)})
    used = {}
    for p in psutil.process_iter(["name", "memory_info"]):
        name_, mem = p.info["name"], p.info["memory_info"]
        if name_ and mem and name_ not in ("MemCompression", "Registry"):
            used[name_] = used.get(name_, 0) + mem.rss
    top = sorted(used.items(), key=lambda x: -x[1])[:6]
    n, now = psutil.net_io_counters(), time.time()
    down = up = 0
    if net_last and now > net_last[0]:
        down = (n.bytes_recv - net_last[1]) / (now - net_last[0])
        up = (n.bytes_sent - net_last[2]) / (now - net_last[0])
    net_last = (now, n.bytes_recv, n.bytes_sent)
    return {"disks": disks, "top": [{"name": k, "mb": round(v / 2**20)} for k, v in top],
            "down": round(down / 2**20, 2), "up": round(up / 2**20, 2),
            "uptime": int(now - psutil.boot_time())}

# ---- hızlı işlemler ----
boss_before = None  # "Patron geldi" basılıysa hoparlörün önceki sessiz durumu
later_at = 0        # zamanlanmış kapatmanın saati
DELAYS = {"later30": 1800, "later": 3600, "later120": 7200}
THEME = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"

def boss():
    # bir kez: pencereleri küçült ve sesi kapat; ikinci kez: geri getir
    global boss_before
    device = endpoint()
    if boss_before is None:
        boss_before = bool(device.GetMute())
        device.SetMute(True, None)
        pyautogui.hotkey("win", "m")
    else:
        device.SetMute(boss_before, None)
        pyautogui.hotkey("win", "shift", "m")
        boss_before = None

def dark_mode():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, THEME) as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except (OSError, ImportError):
        return False

def toggle_dark():
    import ctypes, winreg
    light = 1 if dark_mode() else 0
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, THEME, 0, winreg.KEY_SET_VALUE) as k:
        for name_ in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            winreg.SetValueEx(k, name_, 0, winreg.REG_DWORD, light)
    # açık pencerelere temanın değiştiğini bildir
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "ImmersiveColorSet", 2, 200, None)

def screen_off():
    import ctypes
    ctypes.windll.user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)  # fare oynayınca geri açılır

# ---- tabletten fare ----
BUTTONS = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010)}
held = {}          # basılı tutulan düğmeler
mouse_seen = 0
mouse_lock = threading.Lock()

def mouse_event(flags, x=0, y=0, data=0):
    import ctypes
    ctypes.windll.user32.mouse_event(flags, x, y, data, 0)

def release_stuck(timeout=8):
    # tablet bağlantısı koparsa düğme basılı kalmasın
    while True:
        time.sleep(1)
        with mouse_lock:
            if not held:
                return
            if time.time() - mouse_seen > timeout:
                for button in list(held):
                    mouse_event(BUTTONS[button][1])
                    del held[button]
                return

def mouse(kind, x=0, y=0, button="left"):
    global mouse_seen
    x, y = max(-2000, min(2000, x)), max(-2000, min(2000, y))
    with mouse_lock:
        mouse_seen = time.time()
        if kind == "move":
            if x or y:
                mouse_event(0x0001, x, y)
        elif kind == "scroll":
            if y:
                mouse_event(0x0800, data=y)
            if x:
                mouse_event(0x1000, data=x)
        elif kind == "click":
            mouse_event(BUTTONS[button][0])
            mouse_event(BUTTONS[button][1])
        elif kind == "down":
            first = not held
            mouse_event(BUTTONS[button][0])
            held[button] = True
            if first:
                threading.Thread(target=release_stuck, daemon=True).start()
        elif kind == "up":
            mouse_event(BUTTONS[button][1])
            held.pop(button, None)
        else:
            raise ValueError("Bilinmeyen fare komutu")

# ---- tabletten klavye ----
KEYS = {"enter": 0x0D, "backspace": 0x08, "esc": 0x1B, "tab": 0x09,
        "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28}

def send_keys(events):
    # events: (sanal tuş, unicode kodu, bayrak)
    import ctypes
    from ctypes import wintypes
    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]
    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]
    class UNION(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]
    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", UNION)]
    items = (INPUT * len(events))(*[INPUT(1, UNION(ki=KEYBDINPUT(vk, scan, flags, 0, 0)))
                                    for vk, scan, flags in events])
    if ctypes.windll.user32.SendInput(len(events), items, ctypes.sizeof(INPUT)) != len(events):
        raise OSError("Windows tuşları kabul etmedi")

def key_events(name_):
    vk = KEYS[name_]
    extended = 1 if 0x25 <= vk <= 0x28 else 0
    return [(vk, 0, extended), (vk, 0, extended | 2)]

def text_events(text):
    events = []
    for ch in text.replace("\r", ""):
        if ch == "\n":
            events += key_events("enter")
            continue
        raw = ch.encode("utf-16-le", "surrogatepass")
        for i in range(0, len(raw), 2):
            code = int.from_bytes(raw[i:i + 2], "little")
            events += [(0, code, 4), (0, code, 6)]
    return events

def type_text(text):
    events = text_events(text)
    if events:
        send_keys(events)

# ---- bilgisayardan tablete ----
def clipboard():
    import ctypes
    from ctypes import wintypes
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    user32.GetClipboardData.restype = wintypes.HANDLE
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]
    for _ in range(10):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        raise OSError("Pano şu an kullanımda, tekrar dene")
    try:
        handle = user32.GetClipboardData(13)  # CF_UNICODETEXT
        if not handle:
            return {"text": ""}
        pointer = kernel32.GlobalLock(handle)
        try:
            return {"text": ctypes.wstring_at(pointer)[:100000] if pointer else ""}
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()

OUTBOX = os.path.join(BASE, "Gidenler")
links = {}  # geçici indirme kodu -> (dosya adı, son geçerlilik)

def outbox():
    os.makedirs(OUTBOX, exist_ok=True)
    files = [e for e in os.scandir(OUTBOX) if e.is_file() and e.name.lower() != "desktop.ini"]
    files.sort(key=lambda e: e.stat().st_mtime, reverse=True)
    return [{"name": e.name, "size": e.stat().st_size} for e in files[:100]]

def download_link(name_):
    # PIN adres satırına yazılmasın diye 10 dakikalık ayrı bir kod
    if name_ not in [f["name"] for f in outbox()]:
        raise ValueError("Dosya bulunamadı")
    for token, (_, until) in list(links.items()):
        if until < time.time():
            links.pop(token, None)
    token = secrets.token_urlsafe(24)
    links[token] = (name_, time.time() + 600)
    return {"url": "/dl/" + token}

# ---- Logitech G HUB: bağlı cihazlar ve pil yüzdeleri ----
# G HUB kendi bilgisayarında ws://localhost:9010 adresinde bir WebSocket sunar (belgesiz).
GHUB = ("localhost", 9010)
gear_cache = (0, [])
gear_lock = threading.Lock()

class GHubSocket:
    def __init__(self, timeout=2):
        self.sock = socket.create_connection(GHUB, timeout=timeout)
        self.file = self.sock.makefile("rb")
        key = base64.b64encode(secrets.token_bytes(16)).decode()
        self.sock.sendall(("GET / HTTP/1.1\r\nHost: localhost:9010\r\nUpgrade: websocket\r\n"
                           "Connection: Upgrade\r\nSec-WebSocket-Key: " + key + "\r\n"
                           "Sec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: json\r\n"
                           "Origin: file://\r\n\r\n").encode())
        if b" 101 " not in self.file.readline():
            raise OSError("G HUB bağlantıyı kabul etmedi")
        while self.file.readline() not in (b"\r\n", b""):
            pass

    def read(self, count):
        data = self.file.read(count)
        if len(data) != count:
            raise OSError("G HUB bağlantısı kapandı")
        return data

    def write(self, opcode, data):
        mask = secrets.token_bytes(4)
        size = len(data)
        head = bytes([0x80 | opcode])
        head += bytes([0x80 | size]) if size < 126 else bytes([0x80 | 126]) + size.to_bytes(2, "big")
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def message(self):
        parts = b""
        while True:
            first, second = self.read(2)
            size = second & 0x7F
            if size > 125:
                size = int.from_bytes(self.read(2 if size == 126 else 8), "big")
            if size > 4_000_000:
                raise OSError("G HUB yanıtı beklenenden büyük")
            data = self.read(size)
            opcode = first & 0x0F
            if opcode == 8:
                raise OSError("G HUB bağlantıyı kapattı")
            if opcode == 9:
                self.write(10, data)
            elif opcode in (0, 1, 2):
                parts += data
                if first & 0x80:
                    return json.loads(parts.decode("utf-8"))

    def get(self, path):
        self.write(1, json.dumps({"msgId": "", "verb": "GET", "path": path}).encode())
        for _ in range(40):  # araya giren başka bildirimleri atla
            reply = self.message()
            if reply.get("path") == path:
                return reply.get("payload") or {}
        return {}

    def close(self):
        self.file.close()
        self.sock.close()

KINDS = {"MOUSE": "fare", "KEYBOARD": "klavye", "HEADSET": "kulaklık"}

def gear_name(device):
    name = device.get("extendedDisplayName") or device.get("displayName") or "Logitech cihazı"
    for word in ("Logitech ", " LIGHTSPEED", " Wireless", " Gaming", " Headset", " Mouse", " Keyboard"):
        name = re.sub(re.escape(word), "", name, flags=re.I)
    return re.sub(r"^PRO X (?=SUPERLIGHT)", "", name.strip(), flags=re.I).replace("SUPERLIGHT", "Superlight")

def read_gear():
    hub = GHubSocket()
    try:
        found = []
        for d in hub.get("/devices/list").get("deviceInfos", []):
            kind = str(d.get("deviceType", "")).upper()
            has_battery = bool((d.get("capabilities") or {}).get("hasBatteryStatus"))
            if not has_battery and kind and kind not in KINDS:
                continue  # alıcı, sanal cihaz vb.
            item = {"name": gear_name(d), "kind": KINDS.get(kind, ""), "wireless": has_battery,
                    "percent": None, "charging": False}
            if has_battery:
                state = hub.get("/battery/%s/state" % d["id"])
                if isinstance(state.get("percentage"), (int, float)):
                    item["percent"] = max(0, min(100, round(state["percentage"])))
                    item["charging"] = bool(state.get("charging"))
            found.append(item)
        found.sort(key=lambda i: (not i["wireless"], ["fare", "klavye", "kulaklık", ""].index(i["kind"])))
        return found[:3]
    finally:
        hub.close()

def gear():
    global gear_cache
    with gear_lock:
        if time.time() - gear_cache[0] > 25:
            try:
                found = read_gear()
            except Exception:  # G HUB kapalı ya da biçimi değişmiş: alan gizlenir
                found = []
            gear_cache = (time.time(), found)
        return gear_cache[1]

def action(name_):
    global later_at
    if name_ in ("prev", "play", "next"):
        pyautogui.press({"prev": "prevtrack", "play": "playpause", "next": "nexttrack"}[name_])
    elif name_ == "boss": boss()
    elif name_ == "dark": toggle_dark()
    elif name_ == "screenoff": screen_off()
    elif name_ == "shot": pyautogui.hotkey("win", "printscreen")
    elif name_ == "boost": boost()
    elif name_ in DELAYS:
        if time.time() < later_at:  # yeni süre eskisinin yerine geçsin
            power("cancel")
            later_at = 0
        power("later", DELAYS[name_])
        later_at = time.time() + DELAYS[name_]
    elif name_ == "cancel":
        power("cancel")
        later_at = 0
    else: raise ValueError("Bilinmeyen işlem: " + name_)

def flags():
    return {"host": socket.gethostname(), "boss": boss_before is not None,
            "dark": dark_mode(), "later": time.time() < later_at,
            "left": max(0, int((later_at - time.time() + 59) // 60))}

# ---- hava durumu (open-meteo.com; şehir için exe'nin yanına sehir.txt konabilir) ----
SKY = {0: "Açık", 1: "Az bulutlu", 2: "Parçalı bulutlu", 3: "Bulutlu", 45: "Sisli", 48: "Sisli"}
weather_cache = (0, None)

def sky(code):
    if code in SKY: return SKY[code]
    if 71 <= code <= 77 or code in (85, 86): return "Karlı"
    if code >= 95: return "Gök gürültülü"
    return "Yağmurlu"

def fetch(url):
    with urllib.request.urlopen(url, timeout=6) as r:
        return json.load(r)

def weather():
    global weather_cache
    city = "İstanbul"
    try:
        with open(os.path.join(BASE, "sehir.txt"), encoding="utf-8-sig") as f:
            city = f.read().strip() or city
    except OSError:
        pass
    at, data = weather_cache
    if data and data["asked"] == city and time.time() - at < 900:
        return data
    place = fetch("https://geocoding-api.open-meteo.com/v1/search?count=1&language=tr&name="
                  + quote(city))["results"][0]
    x = fetch(f"https://api.open-meteo.com/v1/forecast?latitude={place['latitude']}"
              f"&longitude={place['longitude']}&current=temperature_2m,weather_code"
              "&daily=temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=1")
    data = {"asked": city, "city": place["name"], "temp": round(x["current"]["temperature_2m"]),
            "text": sky(x["current"]["weather_code"]),
            "max": round(x["daily"]["temperature_2m_max"][0]),
            "min": round(x["daily"]["temperature_2m_min"][0])}
    weather_cache = (time.time(), data)
    return data

show_window = None  # masaüstü uygulaması doldurur

class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")  # güncellemeden sonra eski sayfa kalmasın
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        # PIN tahmin etmeyi engelle: 10 yanlıştan sonra yalnızca o aygıt 1 dakika bekler
        ip = self.client_address[0]
        count, since = fails.get(ip, (0, 0))
        if count >= 10 and time.time() - since < 60:
            self.send(429, "{}")
            return False
        if self.headers.get("X-Pin") == PIN:
            fails.pop(ip, None)
            return True
        fails[ip] = (1 if count >= 10 else count + 1, time.time())
        self.send(403, "{}")
        return False

    def download(self, token):
        name_, until = links.get(token, ("", 0))
        path = os.path.join(OUTBOX, name_)
        if until < time.time() or not os.path.isfile(path):
            return self.send(404, "{}")
        with open(path, "rb") as f:
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(name_, safe=""))
            self.send_header("Content-Length", str(os.fstat(f.fileno()).st_size))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                shutil.copyfileobj(f, self.wfile, 1024 * 1024)
            except ConnectionError:
                pass

    def do_GET(self):
        # ikinci kez açılan uygulama, çalışandan penceresini göstermesini ister
        if self.path == "/show" and self.client_address[0] == "127.0.0.1" and show_window:
            show_window()
            return self.send(200, "{}")
        if self.path == "/":
            return self.send(200, PAGE, "text/html")
        routes = {"/buttons": load, "/apps": apps, "/windows": open_windows, "/system": system_info, "/outputs": outputs, "/displays": displays, "/games": games, "/weather": weather, "/tray": tray_apps,
                  "/outbox": outbox, "/clipboard": clipboard, "/gear": gear,
                  "/state": lambda: {**state(), **stats(), "game": running_game(), **flags()}}
        if self.path.startswith("/dl/"):
            return self.download(self.path[4:])
        if self.path not in routes: return self.send(404, "{}")
        if not self.authorized(): return
        try:
            self.send(200, json.dumps(routes[self.path]()))
        except Exception as e:
            print("Hata:", repr(e))
            self.send(500, json.dumps({"error": repr(e)}))

    def do_POST(self):
        if not self.authorized(): return
        try:
            url = urlparse(self.path)
            q = parse_qs(url.query)
            if url.path == "/upload":
                saved = receive(self.rfile, q["name"][0], int(self.headers["Content-Length"]))
                return self.send(200, json.dumps({"name": saved}))
            if url.path == "/openinbox":
                os.makedirs(INBOX, exist_ok=True)
                os.startfile(INBOX)
            elif url.path == "/output":
                set_output(q["id"][0])
            elif url.path == "/type":
                length = int(self.headers.get("Content-Length", 0))
                if length > 20000:
                    raise ValueError("Metin çok uzun")
                type_text(self.rfile.read(length).decode("utf-8"))
            elif url.path == "/key":
                send_keys(key_events(q["k"][0]))
            elif url.path == "/dllink":
                return self.send(200, json.dumps(download_link(q["name"][0])))
            elif url.path == "/openoutbox":
                os.makedirs(OUTBOX, exist_ok=True)
                os.startfile(OUTBOX)
            elif url.path == "/mouse":
                mouse(q["a"][0], int(q.get("x", [0])[0]), int(q.get("y", [0])[0]), q.get("b", ["left"])[0])
            elif url.path == "/volume":
                level = max(0, min(100, int(q["v"][0])))
                endpoint().SetMasterVolumeLevelScalar(level / 100, None)
            elif url.path == "/action":
                action(q["name"][0])
            elif url.path == "/display":
                set_display(q["mode"][0])
            elif url.path == "/omen":
                omen(q["mode"][0])
            elif url.path == "/closewin":
                close_window(int(q["id"][0]))
            elif url.path == "/closetray":
                close_tray(q["app"][0])
            elif url.path == "/closeall":
                close_all()
            elif url.path == "/mute":
                toggle_mute(q["target"][0] == "mic")
            elif url.path == "/appvolume":
                set_app_volume(q["name"][0], max(0, min(100, int(q["v"][0]))))
            elif url.path == "/game":
                start_game(q["id"][0])
            else:
                act(load()[int(q["i"][0])])
            self.send(200, "{}")
        except Exception as e:
            print("Hata:", repr(e))
            self.send(500, json.dumps({"error": repr(e)}))

    def log_message(self, *args):
        pass

def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

fails = {}  # aygıt adresi -> (yanlış sayısı, son yanlışın zamanı)
if __name__ == "__main__":
    load()
    print(f"\nTablette aç:  http://{local_ip()}:{PORT}\nPIN:          {PIN}\n")
    print("Kapatmak için Ctrl+C")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
