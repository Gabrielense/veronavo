#!/usr/bin/env python3
"""Writes index.html from verona-vo-schedule.json. Data is inlined so the page is self-contained."""
import json,os,datetime,urllib.parse,html
P=os.path.dirname(os.path.abspath(__file__))
d=json.load(open(os.path.join(P,'verona-vo-schedule.json')))

def maps(name,t):
    q=urllib.parse.quote_plus(f"{name}, {t['address']}")
    return (f"https://www.google.com/maps/search/?api=1&query={q}",
            f"https://www.google.com/maps/dir/?api=1&destination={q}")
for n,t in d['theaters'].items():
    t['map_url'],t['directions_url']=maps(n,t)
    t['screenings']=sum(1 for s in d['screenings'] if s['cinema']==n)

payload=json.dumps({'built_at':d['built_at'],'theaters':d['theaters'],
                    'films':d['films'],'screenings':d['screenings'],'sources':d['sources']},
                   ensure_ascii=False,separators=(',',':'))

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Verona in Original Language</title>
<meta name="description" content="Every film screening in Verona with English audio, English subtitles or Spanish original audio - across UCI Verona, The Space Verona, Multisala Rivoli and the Cinema Fiume group.">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ctext y='26' font-size='26'%3E%F0%9F%8E%AC%3C/text%3E%3C/svg%3E">
<style>
*{box-sizing:border-box}
:root{
 --bg:#0e1014; --bg2:#161a21; --card:#1b2029; --line:#2a313d;
 --txt:#e8eaee; --dim:#9aa3b2; --accent:#ff5c5c; --accent2:#4fc3f7;
 --en:#4ade80; --ensub:#4fc3f7; --es:#fbbf24; --other:#a78bfa;
 --r:14px; --max:1120px;
}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--txt);
 font:16px/1.55 ui-sans-serif,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
a{color:inherit}
.wrap{max-width:var(--max);margin:0 auto;padding:0 16px}
header{background:linear-gradient(170deg,#1d2430,#0e1014 70%);border-bottom:1px solid var(--line);padding:30px 0 24px}
h1{margin:0 0 6px;font-size:clamp(1.6rem,4.6vw,2.4rem);letter-spacing:-.02em;line-height:1.1}
h1 .em{color:var(--accent)}
.sub{color:var(--dim);margin:0;font-size:.95rem}
.built{color:var(--dim);font-size:.82rem;margin-top:12px}
.next{margin-top:18px;background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:14px 16px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
.next b{color:var(--accent2)}
h2{font-size:1.18rem;margin:34px 0 4px;letter-spacing:-.01em}
h2 .count{color:var(--dim);font-weight:400;font-size:.85rem;margin-left:6px}
.hint{color:var(--dim);font-size:.86rem;margin:0 0 14px}
.bar{position:sticky;top:0;z-index:5;background:var(--bg);padding:10px 0 9px;border-bottom:1px solid var(--line);margin-top:18px}
.filters{display:flex;gap:8px;flex-wrap:wrap}
.views{display:inline-flex;background:var(--bg2);border:1px solid var(--line);border-radius:999px;padding:3px;margin-bottom:9px}
.views button{background:none;border:0;color:var(--dim);font:inherit;font-size:.84rem;font-weight:600;
 padding:6px 16px;border-radius:999px;cursor:pointer}
.views button[aria-pressed=true]{background:var(--accent);color:#fff}
.chip{background:var(--bg2);border:1px solid var(--line);color:var(--dim);border-radius:999px;
 padding:7px 13px;font-size:.84rem;cursor:pointer;font-family:inherit;white-space:nowrap}
.chip[aria-pressed=true]{background:var(--txt);color:#11141a;border-color:var(--txt);font-weight:600}
.hide{background:none;border:1px solid var(--line);color:var(--dim);font:inherit;font-size:.75rem;font-weight:600;
 padding:3px 10px;border-radius:999px;cursor:pointer}
.acts .hide{border-color:transparent;padding:5px 10px}
.hide:hover{color:var(--txt);border-color:var(--dim)}
.chip.hid{border-style:dashed}
.hpanel{background:var(--card);border:1px dashed var(--line);border-radius:var(--r);padding:12px 14px;margin:14px 0}
.hpanel[hidden]{display:none}
.hpanel p{color:var(--dim);font-size:.82rem;margin:0 0 8px}
.hpanel ul{list-style:none;margin:0;padding:0}
.hpanel li{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:6px 0;font-size:.9rem}
.hpanel .hide{color:var(--accent2);white-space:nowrap}
.daygroup{margin-top:22px}
.dayhead{font-size:.8rem;text-transform:uppercase;letter-spacing:.09em;color:var(--dim);
 border-bottom:1px solid var(--line);padding-bottom:6px;margin-bottom:12px;display:flex;justify-content:space-between;gap:10px}
.dayhead .rel{text-transform:none;letter-spacing:0;color:var(--accent2)}
.row{display:grid;grid-template-columns:62px 1fr auto;gap:14px;background:var(--card);
 border:1px solid var(--line);border-radius:var(--r);padding:12px;margin-bottom:10px;align-items:start}
.row img{width:62px;height:92px;object-fit:cover;border-radius:8px;background:var(--bg2);display:block}
.ti{font-weight:650;line-height:1.25;margin-bottom:3px}
.orig{color:var(--dim);font-weight:400;font-size:.88em}
.meta{color:var(--dim);font-size:.85rem;display:flex;gap:7px;flex-wrap:wrap;align-items:center;margin-top:5px}
.time{font-variant-numeric:tabular-nums;font-weight:700;font-size:1.06rem}
.badge{font-size:.72rem;padding:2px 8px;border-radius:999px;border:1px solid;white-space:nowrap;font-weight:600}
.b-english_audio{color:var(--en);border-color:color-mix(in srgb,var(--en) 45%,transparent);background:color-mix(in srgb,var(--en) 11%,transparent)}
.b-english_subs{color:var(--ensub);border-color:color-mix(in srgb,var(--ensub) 45%,transparent);background:color-mix(in srgb,var(--ensub) 11%,transparent)}
.b-spanish{color:var(--es);border-color:color-mix(in srgb,var(--es) 45%,transparent);background:color-mix(in srgb,var(--es) 11%,transparent)}
.b-other{color:var(--other);border-color:color-mix(in srgb,var(--other) 45%,transparent);background:color-mix(in srgb,var(--other) 11%,transparent)}
.fmt{font-size:.72rem;padding:2px 7px;border-radius:5px;background:var(--bg2);border:1px solid var(--line);color:var(--dim);font-weight:600}
.acts{display:flex;flex-direction:column;gap:6px;align-items:stretch;min-width:116px}
.btn{display:block;text-align:center;text-decoration:none;font-size:.8rem;font-weight:600;
 padding:7px 10px;border-radius:9px;border:1px solid var(--line);background:var(--bg2);color:var(--txt)}
.btn.buy{background:var(--accent);border-color:var(--accent);color:#fff}
.btn.cal{color:var(--accent2);border-color:color-mix(in srgb,var(--accent2) 40%,transparent)}
.btn:hover{filter:brightness(1.15)}
.nobuy{font-size:.75rem;color:var(--dim);text-align:center;padding:7px 4px;line-height:1.3}
.film{display:grid;grid-template-columns:118px 1fr;gap:16px;background:var(--card);
 border:1px solid var(--line);border-radius:var(--r);padding:14px;margin-bottom:14px}
.film>img{width:118px;height:176px;object-fit:cover;border-radius:10px;background:var(--bg2);display:block}
.film h3{margin:0 0 2px;font-size:1.16rem;line-height:1.2;letter-spacing:-.01em}
.film .fmeta{color:var(--dim);font-size:.83rem;margin:0 0 9px}
.film .bl{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:11px;align-items:center}
.flink{font-size:.75rem;font-weight:600;text-decoration:none;padding:3px 10px;border-radius:999px;
 border:1px solid var(--line);background:var(--bg2);color:var(--dim)}
.flink.tr{color:var(--accent);border-color:color-mix(in srgb,var(--accent) 42%,transparent)}
.flink:hover{filter:brightness(1.25)}
.syn.en{color:#c3cad6}
.synsrc{font-size:.72rem;color:var(--dim);margin:-6px 0 11px}
.syn{color:var(--dim);font-size:.84rem;line-height:1.5;margin:0 0 11px;
 display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.shows{display:flex;flex-direction:column;gap:5px}
.sh{display:grid;grid-template-columns:minmax(150px,auto) 62px minmax(0,1fr) auto;gap:14px;align-items:center;
 padding:7px 9px;border-radius:9px;background:var(--bg2);border:1px solid transparent;font-size:.86rem}
.sh:hover{border-color:var(--line)}
.sh .d{color:var(--dim);white-space:nowrap}
.sh .d.soon{color:var(--accent2);font-weight:600}
.sh .t{font-variant-numeric:tabular-nums;font-weight:700;font-size:.98rem}
.sh .w{color:var(--dim);min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sh .a{display:flex;gap:6px;justify-content:flex-end}
.sh .a a{font-size:.75rem;font-weight:600;text-decoration:none;padding:5px 10px;border-radius:7px;white-space:nowrap}
.sh .a .buy{background:var(--accent);color:#fff}
.sh .a .cal{border:1px solid color-mix(in srgb,var(--accent2) 40%,transparent);color:var(--accent2)}
.sh .a .box{color:var(--dim);font-size:.72rem;padding:5px 2px}
.more{background:none;border:0;color:var(--accent2);font:inherit;font-size:.82rem;font-weight:600;
 cursor:pointer;padding:7px 0 0;text-align:left}
.pill{font-size:.76rem;text-decoration:none;padding:5px 10px;border-radius:999px;border:1px solid var(--line);background:var(--bg2);color:var(--txt);font-weight:600}
.pill.m{color:var(--accent2);border-color:color-mix(in srgb,var(--accent2) 40%,transparent)}
.cmap{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:12px;margin-top:14px;align-items:start}
#map{height:460px;border-radius:var(--r);border:1px solid var(--line);background:var(--bg2);z-index:0}
#map .nomap{color:var(--dim);padding:22px;text-align:center}
.clist{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px;max-height:460px;overflow:auto}
.cin{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:11px 13px;cursor:pointer;
 display:grid;grid-template-columns:30px 1fr;gap:4px 11px;align-items:start;transition:border-color .15s}
.cin:hover,.cin:focus-visible{border-color:color-mix(in srgb,var(--accent2) 55%,transparent);outline:0}
.cin.on{border-color:var(--accent)}
.cin.zero{opacity:.62}
.cin.zero .n,.pin.zero{background:#4b5563}
.pin.zero.on{background:#fff;color:#4b5563}
.cin h3,.cin .ad{grid-column:2}
.cin .zs{font-style:italic}
#cinemaHint .tog{margin-left:2px;cursor:pointer;font:inherit;font-size:.76rem;font-weight:600}
#cinemaHint .tog[aria-pressed="true"]{color:var(--accent2);border-color:color-mix(in srgb,var(--accent2) 40%,transparent)}
.cin .n{grid-row:1/3;width:30px;height:30px;border-radius:50%;background:var(--accent);color:#fff;font-weight:700;
 font-size:.82rem;display:flex;align-items:center;justify-content:center}
.cin h3{margin:0;font-size:.97rem;line-height:1.25}
.cin h3 a{text-decoration:none}
.cin h3 a:hover{text-decoration:underline}
.cin .ad{color:var(--dim);font-size:.8rem;margin:0}
.cin .lk{grid-column:2;display:flex;gap:6px;flex-wrap:wrap;margin-top:5px}
.pin{width:30px;height:30px;border-radius:50%;background:var(--accent);color:#fff;font:700 .8rem/30px ui-sans-serif,-apple-system,"Segoe UI",Roboto,sans-serif;
 text-align:center;border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.55);box-sizing:border-box;line-height:26px}
.pin.on{background:#fff;color:var(--accent)}
.leaflet-container{font:inherit}
/* OSM's standard tiles, inverted to sit in the dark page */
.leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(.9) contrast(.88) saturate(.6)}
.leaflet-popup-content-wrapper,.leaflet-popup-tip{background:var(--card);color:var(--txt);border:1px solid var(--line)}
.leaflet-popup-content{margin:12px 14px;font-size:.85rem;line-height:1.45}
.leaflet-popup-content h3{margin:0 0 3px;font-size:1rem}
.leaflet-popup-content .ad{color:var(--dim);margin:0 0 4px}
.leaflet-popup-content .ct{margin:0 0 8px}
.leaflet-popup-content .lk{display:flex;gap:6px;flex-wrap:wrap}
.leaflet-container .leaflet-popup-content a{color:var(--txt)}
.leaflet-container .leaflet-popup-content a.pill.m{color:var(--accent2)}
.leaflet-container a.leaflet-popup-close-button{color:var(--dim)}
.leaflet-control-attribution{background:rgba(14,16,20,.75)!important;color:var(--dim)!important}
.leaflet-control-attribution a{color:var(--accent2)!important}
.leaflet-bar a{background:var(--card);color:var(--txt);border-bottom-color:var(--line)}
.leaflet-bar a:hover{background:var(--bg2)}
.empty{color:var(--dim);background:var(--card);border:1px dashed var(--line);border-radius:var(--r);padding:22px;text-align:center}
footer{margin:46px 0 30px;padding-top:20px;border-top:1px solid var(--line);color:var(--dim);font-size:.82rem;line-height:1.6}
footer h3{color:var(--txt);font-size:.92rem;margin:0 0 8px}
footer ul{margin:0 0 14px;padding-left:18px}
footer a{color:var(--accent2)}
.more-info summary{display:inline-block;cursor:pointer;list-style:none;color:var(--dim);font-size:.78rem;padding:4px 11px;border:1px solid var(--line);border-radius:999px;margin-bottom:14px;user-select:none}
.more-info summary::-webkit-details-marker{display:none}
.more-info summary:hover,.more-info summary:focus-visible{color:var(--txt);border-color:var(--dim);outline:0}
.more-info[open] summary{color:var(--txt)}
@media (max-width:620px){
 .cmap{grid-template-columns:1fr}
 #map{height:340px}
 .clist{max-height:none}
 .film{grid-template-columns:72px 1fr;gap:12px}
 .film>img{width:72px;height:108px}
 .sh{grid-template-columns:1fr auto;gap:4px 10px;padding:9px}
 .sh .d{grid-column:1}
 .sh .t{grid-column:2;text-align:right}
 .sh .w{grid-column:1/-1;white-space:normal}
 .sh .a{grid-column:1/-1;justify-content:flex-start;margin-top:3px}
}
@media (max-width:560px){
 .row{grid-template-columns:52px 1fr;gap:11px}
 .row img{width:52px;height:78px}
 .acts{grid-column:1/-1;flex-direction:row;min-width:0}
 .btn{flex:1}
}
@media print{#map,.filters,.acts,.hide,.hpanel{display:none}body{background:#fff;color:#000}}
</style>
</head>
<body>
<header>
 <div class="wrap">
  <h1>Verona <span class="em">in original language</span></h1>
  <p class="sub">Every screening with <strong>English audio</strong>, <strong>English subtitles</strong> or <strong>Spanish original audio</strong> &mdash; UCI Verona, The Space Verona, Multisala Rivoli and the four Cinema Fiume houses.</p>
  <div class="next" id="next"></div>
  <p class="built" id="built"></p>
 </div>
</header>

<main class="wrap">
 <div class="bar">
  <div class="views" id="views">
   <button data-v="film" aria-pressed="true">By film</button>
   <button data-v="date" aria-pressed="false">By date</button>
  </div>
  <div class="filters" id="filters"></div>
 </div>
 <div class="hpanel" id="hidden" hidden></div>
 <div id="films"></div>
 <div id="schedule" hidden></div>


 <h2>Where to watch</h2>
 <p class="hint" id="cinemaHint">Tap a pin or a cinema for its website and directions.</p>
 <div class="cmap"><div id="map" role="region" aria-label="Map of cinemas"></div><ul class="clist" id="theaters"></ul></div>
</main>

<footer class="wrap">
 <details class="more-info">
 <summary>View notes &amp; sources</summary>
 <h3>How to read this</h3>
 <ul>
  <li><strong>UCI Verona</strong> labels each showtime with its audio and subtitle languages. The printed time is the admission time &mdash; the film itself starts about <strong>25 minutes later</strong> (about 15 for alternative-content events).</li>
  <li><strong>The Cinema Fiume group</strong> (Kappadue, Diamante, Fiume, Pindemonte) marks original-version slots with an asterisk and subtitles are Italian, but the page never states the audio language. Audio here is inferred from the film's production country and director; each entry records how.</li>
  <li><strong>Multisala Rivoli</strong> lists each original-version screening as a film of its own, labelled ORIG. VERSION, and states the audio language. Subtitles are Italian.</li>
  <li><strong>The Space Verona</strong> (La Grande Mela, Sona) tags sessions LINGUA ORIGINALE but does not say which language. Audio here is taken from another cinema's listing of the same film, and shown as &ldquo;?&rdquo; when none states it.</li>
  <li>Showtimes with no original-version marker are Italian dubs and are left out.</li>
  <li>UCI, The Space and Rivoli sell tickets online. The Fiume houses sell at the box office.</li>
 </ul>
 <h3>Sources &amp; coverage</h3>
 <ul id="sources"></ul>
 </details>
 <p id="credit"></p>
</footer>

<script id="data" type="application/json">__PAYLOAD__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);
const WD=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
const MO=['January','February','March','April','May','June','July','August','September','October','November','December'];
const CATS={english_audio:'English audio',english_subs:'English subtitles',spanish:'Spanish',other:'Other original version'};
// "Today"/"Tomorrow" are read off the visitor's clock, never off D.built_at:
// the labels must stay right on a day when no rebuild ran. Always resolved in
// Europe/Rome, so a visitor abroad still sees the cinemas' own calendar day.
function romeNow(){
 const p={};
 for(const x of new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Rome',
     year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false})
     .formatToParts(new Date())) if(x.type!=='literal')p[x.type]=x.value;
 const h=p.hour==='24'?'00':p.hour;        // some engines render midnight as 24
 return {date:p.year+'-'+p.month+'-'+p.day,time:h+':'+p.minute};
}
const NOW=romeNow();
const TODAY=NOW.date;

// A showtime leaves the page only once the film has actually ended, so nothing
// still running vanishes from under someone deciding whether to set off.
function isOver(s){
 if(s.date>TODAY)return false;
 if(s.date<TODAY)return true;
 const end=s.end_time||s.time;
 if(end<s.time)return false;               // runs past midnight, so still on today
 return end<=NOW.time;
}
// Every render starts from LIVE, never D.screenings: the payload still holds the
// whole build, we just stop showing what the clock has overtaken.
const LIVE=D.screenings.filter(s=>!isOver(s));

function parseD(s){const[y,m,d]=s.split('-').map(Number);return new Date(y,m-1,d);}
function fmtDay(s){const t=parseD(s);return WD[t.getDay()]+', '+t.getDate()+' '+MO[t.getMonth()];}
function relDay(s){
 const a=parseD(TODAY),b=parseD(s);
 const n=Math.round((b-a)/86400000);
 if(n===0)return'Today';if(n===1)return'Tomorrow';
 if(n<7)return'in '+n+' days';return'';
}
function esc(s){return String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function langTxt(s){return s.audio+' audio &middot; '+(s.subs==='none'?'no subtitles':s.subs+' subtitles');}
function filmTitle(s){
 const f=D.films[s.film_key]||{};
 const o=s.film_original||f.film_original||'';
 return esc(s.film_it)+(o&&o.toLowerCase()!==s.film_it.toLowerCase()?' <span class="orig">('+esc(o)+')</span>':'');
}

let active='all';
let view='film';
const expanded={};

// Films this visitor has hidden, as a list of film_key. It lives only in their
// own browser. Keys of films no longer listed are kept on purpose, so a film
// that leaves the programme and comes back is still hidden.
const HIDE_KEY='veronavo.hidden';
function loadHidden(){
 try{const a=JSON.parse(localStorage.getItem(HIDE_KEY));return new Set(Array.isArray(a)?a:[]);}
 catch(e){return new Set();}
}
let hidden=loadHidden();
let panelOpen=false;
function saveHidden(){
 try{localStorage.setItem(HIDE_KEY,JSON.stringify([...hidden]));}catch(e){}  // storage blocked: lasts until reload
}
// Every list and count reads visible(), so a hidden film is gone from all of them.
function visible(){return LIVE.filter(s=>!hidden.has(s.film_key));}
function inCategory(){return visible().filter(s=>active==='all'||s.category===active);}
function hiddenListed(){
 const t={};
 LIVE.forEach(s=>{if(hidden.has(s.film_key)&&!t[s.film_key])t[s.film_key]=s;});
 return Object.values(t);
}
function emptyMsg(){
 return '<div class="empty">'+(LIVE.length&&!visible().length
   ?'You have hidden every film on the schedule.':'Nothing scheduled in this category right now.')+'</div>';
}
function hideBtn(s,label){
 return `<button class="hide" data-hide="${esc(s.film_key)}" aria-label="Hide ${esc(s.film_it)}">${label}</button>`;
}
function refresh(){renderFilters();renderHidden();renderAll();renderNext();renderTheaters();}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-hide],[data-unhide],[data-unhide-all]');
 if(!b)return;
 if('hide' in b.dataset)hidden.add(b.dataset.hide);
 else if('unhide' in b.dataset)hidden.delete(b.dataset.unhide);
 else hiddenListed().forEach(s=>hidden.delete(s.film_key));
 saveHidden();refresh();
 // the pressed button no longer exists, so hand keyboard focus to the nearest control
 (document.querySelector('.chip.hid')||document.querySelector('.chip')).focus({preventScroll:true});
});
// keep other open tabs of the page in step
window.addEventListener('storage',e=>{if(e.key===HIDE_KEY||e.key===null){hidden=loadHidden();refresh();}});

function renderHidden(){
 const hs=hiddenListed(), el=document.getElementById('hidden');
 if(!hs.length)panelOpen=false;
 el.hidden=!panelOpen;
 el.innerHTML='<p>Hidden in this browser only.</p><ul>'+hs.map(s=>
  `<li><span>${filmTitle(s)}</span><button class="hide" data-unhide="${esc(s.film_key)}" aria-label="Show ${esc(s.film_it)} again">Show again</button></li>`).join('')+
  '</ul>'+(hs.length>1?'<button class="hide" data-unhide-all>Show all again</button>':'');
}

function renderFilters(){
 const vis=visible(), counts={all:vis.length};
 for(const k in CATS)counts[k]=vis.filter(s=>s.category===k).length;
 if(!counts[active])active='all';          // its last film was just hidden
 const nh=hiddenListed().length;
 const keys=['all',...Object.keys(CATS).filter(k=>counts[k]>0)];
 document.getElementById('filters').innerHTML=keys.map(k=>
  `<button class="chip" data-k="${k}" aria-pressed="${k===active}">`+
  (k==='all'?'All screenings':CATS[k])+` (${counts[k]})</button>`).join('')+
  (nh?`<button class="chip hid" aria-expanded="${panelOpen}" aria-controls="hidden">Hidden films (${nh})</button>`:'');
 document.querySelectorAll('.chip[data-k]').forEach(b=>b.onclick=()=>{active=b.dataset.k;renderFilters();renderAll();});
 const h=document.querySelector('.chip.hid');
 if(h)h.onclick=()=>{
  panelOpen=!panelOpen;renderHidden();h.setAttribute('aria-expanded',String(panelOpen));
  if(panelOpen)document.getElementById('hidden').scrollIntoView({block:'center'});
 };
}

function renderViews(){
 document.querySelectorAll('#views button').forEach(b=>{
  b.setAttribute('aria-pressed',String(b.dataset.v===view));
  b.onclick=()=>{view=b.dataset.v;renderViews();renderAll();};
 });
 document.getElementById('films').hidden=view!=='film';
 document.getElementById('schedule').hidden=view!=='date';
}

function renderAll(){ view==='film'?renderFilms():renderSchedule(); }

const SHOW_LIMIT=6;

function showtimeRow(s){
 const rel=relDay(s.date);
 const t=parseD(s.date);
 const dd=WD[t.getDay()].slice(0,3)+' '+t.getDate()+' '+MO[t.getMonth()].slice(0,3);
 const where=esc(s.cinema)+(s.room?' &middot; '+esc(s.room):'')+(s.format?' &middot; '+esc(s.format):'')+
   (s.price_from?' &middot; from &euro;'+(+s.price_from).toFixed(2):'');
 const acts=(s.ticket_url
   ?`<a class="buy" href="${esc(s.ticket_url)}" target="_blank" rel="noopener noreferrer">Buy</a>`
   :`<span class="box">Box office</span>`)+
   `<a class="cal" href="${esc(s.calendar_url)}" target="_blank" rel="noopener noreferrer">+ Calendar</a>`;
 return `<div class="sh"><span class="d${rel?' soon':''}">${rel||dd}${rel?' &middot; '+dd:''}</span>`+
        `<span class="t">${esc(s.time)}</span><span class="w">${where}</span>`+
        `<span class="a">${acts}</span></div>`;
}

function renderFilms(){
 const rows=inCategory();
 const el=document.getElementById('films');
 if(!rows.length){el.innerHTML=emptyMsg();return;}
 const byFilm={};
 rows.forEach(s=>(byFilm[s.film_key]=byFilm[s.film_key]||[]).push(s));
 const keys=Object.keys(byFilm).sort((a,b)=>
   byFilm[a][0].date.localeCompare(byFilm[b][0].date)||byFilm[a][0].time.localeCompare(byFilm[b][0].time));
 el.innerHTML=keys.map(k=>{
  const ss=byFilm[k], f=D.films[k]||{}, first=ss[0];
  const cats=[...new Set(ss.map(s=>s.category))];
  const badges=cats.map(c=>{
    const ex=ss.find(s=>s.category===c);
    return `<span class="badge b-${c}">${langTxt(ex)}</span>`;}).join('')+
   (f.trailer_url?`<a class="flink tr" href="${esc(f.trailer_url)}" target="_blank" rel="noopener noreferrer">Trailer \u2197</a>`:'')+hideBtn(first,'Hide');
  const bits=[];
  if(f.genres&&f.genres.length)bits.push(esc(f.genres.join(', ')));
  if(first.runtime_min)bits.push(first.runtime_min+' min');
  if(f.director)bits.push('dir. '+esc(f.director));
  if(f.production)bits.push(esc(f.production));
  if(f.rating)bits.push(esc(f.rating));
  bits.push([...new Set(ss.map(s=>s.cinema))].map(esc).join(' &middot; '));
  const open=expanded[k], shown=open?ss:ss.slice(0,SHOW_LIMIT);
  const more=ss.length>SHOW_LIMIT
    ?`<button class="more" data-f="${esc(k)}">${open?'Show fewer':'Show all '+ss.length+' showtimes'}</button>`:'';
  const img=f.poster?`<img src="${esc(f.poster)}" alt="" loading="lazy" width="118" height="176">`:'<div></div>';
  return `<article class="film">${img}<div>
    <h3>${filmTitle(first)}</h3>
    <p class="fmeta">${bits.filter(Boolean).join(' &middot; ')}</p>
    <div class="bl">${badges}</div>`+

    `<div class="shows">${shown.map(showtimeRow).join('')}</div>${more}</div></article>`;
 }).join('');
 el.querySelectorAll('.more').forEach(b=>b.onclick=()=>{
   expanded[b.dataset.f]=!expanded[b.dataset.f];renderFilms();});
}

function actions(s){
 if(s.ticket_url)
  return `<a class="btn buy" href="${esc(s.ticket_url)}" target="_blank" rel="noopener noreferrer">Buy ticket</a>`+
         `<a class="btn cal" href="${esc(s.calendar_url)}" target="_blank" rel="noopener noreferrer">+ Calendar</a>`;
 return `<a class="btn cal" href="${esc(s.calendar_url)}" target="_blank" rel="noopener noreferrer">+ Calendar</a>`+
        `<span class="nobuy">Box office only</span>`;
}

function renderSchedule(){
 const rows=inCategory();
 const el=document.getElementById('schedule');
 if(!rows.length){el.innerHTML=emptyMsg();return;}
 const byDay={};
 rows.forEach(s=>(byDay[s.date]=byDay[s.date]||[]).push(s));
 el.innerHTML=Object.keys(byDay).sort().map(day=>{
  const rel=relDay(day);
  return `<section class="daygroup"><div class="dayhead"><span>${fmtDay(day)}</span>`+
   (rel?`<span class="rel">${rel}</span>`:'')+`</div>`+
   byDay[day].map(s=>{
    const f=D.films[s.film_key]||{};
    const img=f.poster?`<img src="${esc(f.poster)}" alt="" loading="lazy" width="62" height="92">`:`<div class="row-noimg"></div>`;
    return `<article class="row">${img}<div><div class="ti">${filmTitle(s)}</div>
     <div class="meta"><span class="time">${esc(s.time)}</span>`+
     (s.end_time?`<span>&ndash; ${esc(s.end_time)}</span>`:'')+
     `<span class="badge b-${s.category}">${langTxt(s)}</span>`+
     (s.format?`<span class="fmt">${esc(s.format)}</span>`:'')+
     `</div><div class="meta"><span>${esc(s.cinema)}</span>`+
     (s.room?`<span>&middot; ${esc(s.room)}</span>`:'')+
     (s.price_from?`<span>&middot; from &euro;${(+s.price_from).toFixed(2)}</span>`:'')+
     `<span>&middot; marked <code>${esc(s.marker)}</code></span></div></div>
     <div class="acts">${actions(s)}${hideBtn(s,'Hide film')}</div></article>`;
   }).join('')+`</section>`;
 }).join('');
}

function renderNext(){
 const n=visible().find(s=>s.category==='english_audio'||s.category==='english_subs');
 const el=document.getElementById('next');
 if(!n){el.innerHTML='<span>No English-friendly screening currently listed.</span>';return;}
 el.innerHTML=`<span>Next in English: <b>${esc(n.film_it)}</b> &mdash; ${fmtDay(n.date)} at ${esc(n.time)}, ${esc(n.cinema)}</span>`+
  (n.ticket_url?`<a class="btn buy" href="${esc(n.ticket_url)}" target="_blank" rel="noopener noreferrer">Buy ticket</a>`:'')+
  `<a class="btn cal" href="${esc(n.calendar_url)}" target="_blank" rel="noopener noreferrer">+ Calendar</a>`;
}


// Cinemas map. Counts come from visible(): a cinema whose films the visitor has all
// hidden drops off like one with nothing upcoming. "Show all cinemas" brings every
// cinema back, the empty ones with a grey pin.
let MAP=null,PINS={},SHOW_ALL=false,PIN_SET='',SEL=null;
function renderTheaters(){
 const sel=SEL,cnt={},live={}; // removing an open pin below fires popupclose, which clears SEL
 visible().forEach(s=>{cnt[s.cinema]=(cnt[s.cinema]||0)+1;});
 LIVE.forEach(s=>{live[s.cinema]=(live[s.cinema]||0)+1;});
 const all=Object.entries(D.theaters);
 const off=all.filter(([n])=>!cnt[n]).map(([n])=>n);
 const shown=all.filter(([n])=>SHOW_ALL||cnt[n]>0)
  .sort((a,b)=>(cnt[b[0]]||0)-(cnt[a[0]]||0)||a[0].localeCompare(b[0]));
 const ext=u=>`href="${esc(u)}" target="_blank" rel="noopener noreferrer"`;
 const status=n=>cnt[n]?`${cnt[n]} original-language showtime${cnt[n]===1?'':'s'} coming up`:
  live[n]?'Only films you have hidden are showing here':'No original-language showtimes coming up';
 const links=t=>`<a class="pill" ${ext(t.site)}>Website &#8599;</a><a class="pill m" ${ext(t.directions_url)}>Directions &#8599;</a>`;
 const hint=document.getElementById('cinemaHint');
 hint.innerHTML='Tap a pin or a cinema for its website and directions. '+
  (off.length&&!SHOW_ALL?`${off.length===1?'One cinema is':off.length+' cinemas are'} left off: nothing in original language coming up, or only films you have hidden. `:'')+
  (off.length?`<button type="button" class="pill tog" id="allCin" aria-pressed="${SHOW_ALL}">${SHOW_ALL?'Only cinemas with films':'Show all cinemas'}</button>`:'');
 const tog=document.getElementById('allCin');
 if(tog)tog.onclick=()=>{SHOW_ALL=!SHOW_ALL;renderTheaters();};
 const list=document.getElementById('theaters');
 list.innerHTML=shown.length?shown.map(([n,t])=>
  `<li class="cin${cnt[n]?'':' zero'}${n===SEL?' on':''}" tabindex="0" data-c="${esc(n)}"><span class="n">${cnt[n]||0}</span>`+
  `<h3><a ${ext(t.site)}>${esc(n)}</a></h3><p class="ad">${esc(t.address)}</p>`+
  (cnt[n]?'':`<p class="ad zs">${status(n)}</p>`)+
  `<div class="lk">${links(t)}</div></li>`).join('')
  :'<li class="empty">No cinema has original-language films coming up that you haven&rsquo;t hidden.</li>';
 list.querySelectorAll('.cin').forEach(li=>{
  const go=()=>{select(li.dataset.c);const m=PINS[li.dataset.c];if(!m)return;
   MAP.flyTo(m.getLatLng(),Math.max(MAP.getZoom(),14),{duration:.6});m.openPopup();select(li.dataset.c);
   if(matchMedia('(max-width:620px)').matches)document.getElementById('map').scrollIntoView({behavior:'smooth',block:'center'});};
  li.addEventListener('click',e=>{if(!e.target.closest('a'))go();});
  li.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.target.closest('a')){e.preventDefault();go();}});
 });
 const el=document.getElementById('map');
 if(typeof L==='undefined'){el.innerHTML='<p class="nomap">The map could not load. The cinemas are listed alongside.</p>';return;}
 if(!MAP){
  MAP=L.map(el,{scrollWheelZoom:false,zoomControl:true});
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,
   attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(MAP);
  MAP.on('popupclose',()=>select(null));
 }
 const openN=Object.keys(PINS).find(k=>PINS[k].isPopupOpen());
 Object.values(PINS).forEach(m=>m.remove());PINS={};
 const pts=[];
 shown.forEach(([n,t])=>{
  if(!t.lat||!t.lon)return;
  const ll=[+t.lat,+t.lon];pts.push(ll);
  const m=L.marker(ll,{title:n,alt:n,zIndexOffset:cnt[n]?100:0,
    icon:L.divIcon({className:'',html:`<div class="pin${cnt[n]?'':' zero'}${n===sel?' on':''}">${cnt[n]||0}</div>`,iconSize:[30,30],iconAnchor:[15,15],popupAnchor:[0,-14]})})
   .bindPopup(`<h3><a ${ext(t.site)}>${esc(n)}</a></h3><p class="ad">${esc(t.address)}`+(t.phone?` &middot; tel ${esc(t.phone)}`:'')+
    `</p><p class="ct">${status(n)}</p><div class="lk">${links(t)}</div>`,{autoPanPaddingTopLeft:[54,12],autoPanPaddingBottomRight:[12,30]})
   .on('click',()=>select(n)).addTo(MAP);
  PINS[n]=m;
 });
 if(openN&&PINS[openN])PINS[openN].openPopup();
 select(sel&&shown.some(([n])=>n===sel)?sel:null);
 // Re-frame only when the set of pins changes, so hiding a film elsewhere doesn't jolt the map
 const key=shown.map(([n])=>n).sort().join('|');
 if(key!==PIN_SET){PIN_SET=key;
  if(pts.length===1)MAP.setView(pts[0],14);else if(pts.length)MAP.fitBounds(pts,{padding:[34,34]});
  else MAP.setView([45.438,10.993],12);}
}
function select(n){
 SEL=n;
 const list=document.getElementById('theaters');
 list.querySelectorAll('.cin').forEach(li=>{li.classList.toggle('on',li.dataset.c===n);
  // keep the chosen cinema in sight in the list's own scroll box (desktop), without moving the page
  if(li.dataset.c===n&&list.scrollHeight>list.clientHeight){
   const top=li.offsetTop-list.offsetTop;
   if(top<list.scrollTop||top+li.offsetHeight>list.scrollTop+list.clientHeight)list.scrollTo({top:top-8,behavior:'smooth'});}});
 Object.entries(PINS).forEach(([k,m])=>{const p=m.getElement()&&m.getElement().querySelector('.pin');if(p)p.classList.toggle('on',k===n);});
}

function renderFooter(){
 document.getElementById('sources').innerHTML=Object.entries(D.sources).map(([u,s])=>
  `<li>${esc(s.cinema)} &mdash; ${esc(s.status)}, covering ${esc(s.dates_covered)}`+
  (s.missing_dates&&s.missing_dates.length?`, no programme published for ${s.missing_dates.map(esc).join(', ')}`:'')+
  ` &middot; <a href="${esc(u)}" target="_blank" rel="noopener noreferrer">source</a></li>`).join('');
 const dt=D.built_at;
 const age=Math.round((parseD(TODAY)-parseD(dt.slice(0,10)))/86400000);
 document.getElementById('built').textContent='Schedule built '+dt.slice(0,10)+' at '+dt.slice(11,16)+' (Europe/Rome) from the cinemas\\u2019 own listings.'+
  (age>=2?' It has not been rebuilt for '+age+' days, so screenings announced since then are missing.':'');
 document.getElementById('credit').innerHTML='Posters and showtime data belong to the cinemas and distributors. '+
  'This page is an unofficial reading aid &mdash; always confirm on the cinema\\u2019s own site before travelling.';
}

renderViews();refresh();renderFooter();
</script>
</body>
</html>
"""
open(os.path.join(P,'index.html'),'w').write(HTML.replace('__PAYLOAD__',payload))
print("wrote index.html",os.path.getsize(os.path.join(P,'index.html')),"bytes")
