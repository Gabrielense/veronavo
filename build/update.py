#!/usr/bin/env python3
"""
Rebuilds the Verona original-language schedule end to end.

  python3 build/update.py            # full refresh
  python3 build/update.py --no-fetch # rebuild from the cached raw scrape

Sources (the cinemas' own listings only -- never aggregators):
  * Cinema Fiume group  : static HTML, one page per cinema.
                          VO is marked per showtime with '*'; subtitles are Italian;
                          the page never states the audio language.
  * UCI Cinemas Verona  : JSON API discovered 2026-11-18, see README.
                          https://backend.ucicinemas.it/api/theatres/<slug>/programming/<YYYY-MM-DD>
                          Each version carries language.name + subtitles.name.
                          NOTE: www.ucicinemas.it itself sits behind a Queue-it waiting room
                          and cannot be curled; the backend API can.
  * Multisala Rivoli    : static HTML on 18tickets. The original version is a film page
                          of its own, labelled "ORIG. VERSION" and stating "Lingua: INGLESE".
  * The Space Verona    : JSON API behind Cloudflare, one call for every date.
                          Sessions are tagged "LINGUA ORIGINALE" without naming the language.
  Rivoli and The Space are SOFT sources: if one cannot be read, its last known showtimes
  are carried forward and the rest of the update still publishes.
"""
import json,os,re,sys,html,glob,time,datetime,urllib.parse,subprocess,collections,hashlib

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW=os.path.join(ROOT,'build','raw')
JSON_PATH=os.path.join(ROOT,'verona-vo-schedule.json')
NOTES_PATH=os.path.join(ROOT,'build','release-notes.md')
FETCH='--no-fetch' not in sys.argv
FORCE='--force' in sys.argv

TZ_LABEL='Europe/Rome'
NOW=datetime.datetime.now()
TODAY=NOW.date()

UCI_SLUG='uci-cinemas-verona'
UCI_API='https://backend.ucicinemas.it/api/theatres/{slug}/programming/{date}'
UCI_LEAD_MIN=25
FIUME={'cinema-kappadue':'Cinema Kappadue','cinema-diamante':'Cinema Diamante',
       'cinema-fiume':'Cinema Fiume','cinema-pindemonte':'Cinema Pindemonte'}
HORIZON=140  # days of UCI dates to probe
UA='Mozilla/5.0'

RIVOLI='Multisala Rivoli'
RIVOLI_SITE='https://www.multisalarivoli.it'
SPACE='The Space Cinema Verona'
SPACE_CINEMA_ID='1023'
SPACE_API=('https://www.thespacecinema.it/api/microservice/showings/cinemas/{cid}/films'
           '?minEmbargoLevel=3&includesSession=true&includeSessionAttributes=true')
SOFT_SOURCES=(RIVOLI,SPACE)
# Rivoli states the audio language as an Italian word
IT_LANG={'INGLESE':'EN','SPAGNOLO':'ES','FRANCESE':'FR','TEDESCO':'DE','GIAPPONESE':'JA',
         'COREANO':'KO','ITALIANO':'IT','PORTOGHESE':'PT','CINESE':'ZH','DANESE':'DA',
         'SVEDESE':'SV','NORVEGESE':'NO','RUSSO':'RU','HINDI':'HI'}

THEATERS={
 "UCI Cinemas Verona":{"address":"Via Monte Amiata, 37057 San Giovanni Lupatoto VR",
   "lat":"45.3966662","lon":"11.0164011","phone":None,
   "site":"https://www.ucicinemas.it/cinema/veneto/verona/uci-cinemas-verona/",
   "note":"Multiplex (IMAX / XL / 3D / 2D). Films start about 25 minutes after the printed time (about 15 for alternative-content events).",
   "online_tickets":True,"booking_note":"Tickets on sale online, per showtime."},
 "Cinema Kappadue":{"address":"Via Antonio Rosmini 1, 37123 Verona","lat":"45.4398434","lon":"10.9814551","phone":"045 8005895",
   "site":"https://cinemafiume.it/cinema/cinema-kappadue/",
   "note":"Original-version slots are marked with * on the cinema's own programme; subtitles are Italian.",
   "online_tickets":False,"booking_note":"No online ticketing — box office only."},
 "Cinema Diamante":{"address":"Via Pietro Zecchinato 5, 37136 Verona","lat":"45.4203812","lon":"10.9735020","phone":"045 509911",
   "site":"https://cinemafiume.it/cinema/cinema-diamante/",
   "note":"Original-version slots are marked with * on the cinema's own programme; subtitles are Italian.",
   "online_tickets":False,"booking_note":"No online ticketing — box office only."},
 "Cinema Fiume":{"address":"Vicolo Cere 14, 37123 Verona","lat":"45.4427184","lon":"10.9770895","phone":"045 8002050",
   "site":"https://cinemafiume.it/cinema/cinema-fiume/",
   "note":"Part of the Cinema Fiume group; original-version slots would be marked with *.",
   "online_tickets":False,"booking_note":"No online ticketing — box office only."},
 "Cinema Pindemonte":{"address":"Via Sabotino 2/b, 37123 Verona","lat":"45.4565988","lon":"10.9820694","phone":"045 913591",
   "site":"https://cinemafiume.it/cinema/cinema-pindemonte/",
   "note":"Part of the Cinema Fiume group; original-version slots would be marked with *.",
   "online_tickets":False,"booking_note":"No online ticketing — box office only."},
 RIVOLI:{"address":"Piazza Brà 10, 37121 Verona","lat":"45.4395880","lon":"10.9926450","phone":"045 8032935",
   "site":"https://www.multisalarivoli.it/",
   "note":"Original-version screenings are listed as a film of their own, labelled ORIG. VERSION with the audio language stated; subtitles are Italian.",
   "online_tickets":True,"booking_note":"Tickets on sale online from the film's page."},
 SPACE:{"address":"Via Trentino 1, La Grande Mela Shoppingland, 37060 Lugagnano di Sona VR",
   "lat":"45.4396384","lon":"10.8645705","phone":None,
   "site":"https://www.thespacecinema.it/cinema/verona/al-cinema",
   "note":"Multiplex at La Grande Mela, Sona. Original-language sessions are tagged LINGUA ORIGINALE without naming the language; the audio shown here comes from another cinema's listing of the same film.",
   "online_tickets":True,"booking_note":"Tickets on sale online, per showtime."},
}

MONTHS={'gennaio':1,'febbraio':2,'marzo':3,'aprile':4,'maggio':5,'giugno':6,'luglio':7,
        'agosto':8,'settembre':9,'ottobre':10,'novembre':11,'dicembre':12}
DOW=r'(?:luned|marted|mercoled|gioved|venerd|sabato|domenica)'
LANGMAP={'ENG':'EN','KOR':'KO','JP':'JA','JPN':'JA','ESP':'ES','SPA':'ES','FRA':'FR','FRE':'FR','ITA':'IT','GER':'DE','DEU':'DE'}
# Not language markers -- accessibility/technical screening types, Italian audio.
NON_LANGUAGE={'ITA','AUTISM FRIENDLY'}
# The Fiume group prints titles in ALL CAPS; these are the films' own printed titles.
DISPLAY_TITLE={"WILD HORSE NINE":"Wild Horse Nine","LOOK BACK":"Look Back",
               "L'ESSERE AMATO":"L'essere amato","RAGIONE E SENTIMENTO":"Ragione e sentimento"}

def log(*a): print(*a,flush=True)

# ---------------------------------------------------------------- fetching
def fetch():
    os.makedirs(RAW,exist_ok=True); os.makedirs(os.path.join(RAW,'uci'),exist_ok=True)
    for slug in FIUME:
        out=os.path.join(RAW,slug+'.html')
        subprocess.run(['curl','-sL','--max-time','60','-o',out,
                        f'https://cinemafiume.it/cinema/{slug}/'],check=False)
        log(f"  fiume  {slug:20s} {os.path.getsize(out) if os.path.exists(out) else 0} bytes")
    for old in glob.glob(os.path.join(RAW,'uci','*.json')): os.remove(old)
    dates=[(TODAY+datetime.timedelta(days=i)).isoformat() for i in range(HORIZON)]
    CHUNK=25  # dates per curl process; each date contributes an -o/path/url triple
    for i in range(0,len(dates),CHUNK):
        args=[]
        for d in dates[i:i+CHUNK]:
            args+=['-o',os.path.join(RAW,'uci',d+'.json'),UCI_API.format(slug=UCI_SLUG,date=d)]
        subprocess.run(['curl','-s','--max-time','120']+args,check=False)
    got=len(glob.glob(os.path.join(RAW,'uci','*.json')))
    log(f"  uci    {got}/{len(dates)} day files")
    fetch_rivoli(); fetch_space()

def fetch_rivoli():
    d=os.path.join(RAW,'rivoli'); os.makedirs(d,exist_ok=True)
    for old in glob.glob(os.path.join(d,'*.html')): os.remove(old)
    home=os.path.join(d,'home.html')
    subprocess.run(['curl','-sL','--max-time','60','-A',UA,'-o',home,RIVOLI_SITE+'/'],check=False)
    s=open(home,encoding='utf-8',errors='replace').read() if os.path.exists(home) else ''
    # the home page lists every film on sale; there is no separate programme page
    ids=sorted(set(re.findall(r'multisalarivoli\.it/film/(\d+)',s)))
    args=[]
    for i in ids: args+=['-o',os.path.join(d,f'{i}.html'),f'{RIVOLI_SITE}/film/{i}']
    if args: subprocess.run(['curl','-sL','--max-time','120','-A',UA]+args,check=False)
    log(f"  rivoli {len(ids)} film pages")

def fetch_space():
    """One call returns every date. Cloudflare answers bursts with 401, so the
    call is made once and retried with long pauses rather than per date.
    From GitHub Actions it answers 403 every time: The Space refreshes only when
    the build runs from a home connection, and in between its showtimes are carried."""
    out=os.path.join(RAW,'thespace.json')
    if os.path.exists(out): os.remove(out)
    url=SPACE_API.format(cid=SPACE_CINEMA_ID)
    for attempt in range(4):
        if attempt: time.sleep(30*attempt)
        r=subprocess.run(['curl','-s','--max-time','60','-A',UA,'-H','Accept: application/json',
                          '-o',out,'-w','%{http_code}',url],capture_output=True,text=True,check=False)
        code=r.stdout.strip()
        try:
            if code=='200' and isinstance(json.load(open(out)).get('result'),list):
                log(f"  space  ok (attempt {attempt+1})"); return
        except Exception: pass
        log(f"  space  attempt {attempt+1}: HTTP {code}")
        # 403 is Cloudflare refusing this network outright (it does so for GitHub's
        # runners); only 401/429/5xx are the passing rate limit worth waiting out
        if code=='403': break
    if os.path.exists(out): os.remove(out)

# ---------------------------------------------------------------- Fiume parsing
def fiume_tokens(path):
    s=open(path,encoding='utf-8',errors='replace').read()
    pat=re.compile(r'<h(\d) class="elementor-heading-title[^"]*">(.*?)</h\1>'
                   r'|<div class="jet-listing-dynamic-field__content"[^>]*>(.*?)</div>',re.S)
    toks=[];tpos=[]
    for m in pat.finditer(s):
        raw=m.group(2) if m.group(2) is not None else m.group(3)
        toks.append(html.unescape(re.sub(r'<[^>]+>','',raw)).strip()); tpos.append(m.start())
    # Every <img> from the uploads folder except the cinema logo and the shared
    # trailer button, with its offset in the page. Filenames are whatever the
    # cinema uploaded ("locandina-6.jpg", "UTPIC_WEBdata.jpg", "FARGO_WEB_DATE.jpg"),
    # so matching on the name skipped some and shifted every later film's poster.
    posters=[(m.start(),m.group(1)) for m in re.finditer(
        r'<img[^>]*?\bsrc="(https://cinemafiume\.it/wp-content/uploads/[^"]+)"',s)
        if not re.search(r'/(logo[-_][^/]*|trailer-film\.[a-z]+)$',m.group(1))]
    return toks,tpos,posters,('Proiezione in versione originale' in s)

def it_date(tok):
    m=re.match(r'^'+DOW+r'\S*\s+(\d{1,2})\s+([A-Za-zÀ-ÿ]+)\s*$',tok,re.I)
    if not m: return None
    mon=MONTHS.get(m.group(2).lower())
    if not mon: return None
    # the programme runs forward from today; a month earlier than this one belongs to next year
    year=TODAY.year if mon>=TODAY.month else TODAY.year+1
    return f"{year}-{mon:02d}-{int(m.group(1)):02d}"

def parse_fiume():
    out={}
    for slug,name in FIUME.items():
        p=os.path.join(RAW,slug+'.html')
        if not os.path.exists(p) or os.path.getsize(p)<5000:
            out[name]={'status':'failed','films':[],'has_vo_note':False}; continue
        toks,tpos,posters,note=fiume_tokens(p); films=[]; prev_end=0
        for i,t in enumerate(toks):
            if not t.startswith('Regia :'): continue
            title=toks[i-2]
            # the poster is the image inside this film's card: after the previous
            # film's details, before this film's title
            mine=[u for at,u in posters if prev_end<at<tpos[i-2]]
            poster=mine[-1] if mine else None; prev_end=tpos[i]
            get=lambda k: next((x.split(':',1)[1].strip() for x in toks[i:i+5] if x.startswith(k)),'')
            j=i
            while j<len(toks) and toks[j]!='Programmazione:': j+=1
            shows=[]; j+=1; cur=None
            while j<len(toks):
                tk=toks[j]; d=it_date(tk)
                if d: cur=d; j+=1; continue
                if cur and re.match(r'^[\d\s:|*\.]+$',tk) and re.search(r'\d{1,2}[:\.]\d{2}',tk):
                    for part in tk.split('|'):
                        mm=re.match(r'^(\d{1,2})[:\.](\d{2})(\*?)$',part.strip())
                        if mm: shows.append({'date':cur,'time':f"{int(mm.group(1)):02d}:{mm.group(2)}",
                                             'vo':mm.group(3)=='*','marker':part.strip()})
                    j+=1; continue
                break
            films.append({'title':title,'director':t.split(':',1)[1].strip(),
                          'production':get('Produzione'),'cast':get('Cast'),'durata':get('Durata'),
                          'poster':poster,'shows':shows})
        out[name]={'status':'ok','films':films,'has_vo_note':note}
    return out

# ---------------------------------------------------------------- Rivoli parsing
def parse_rivoli():
    d=os.path.join(RAW,'rivoli'); films=[]
    pages=[p for p in sorted(glob.glob(os.path.join(d,'*.html'))) if not p.endswith('home.html')]
    for p in pages:
        s=open(p,encoding='utf-8',errors='replace').read(); fid=os.path.basename(p)[:-5]
        t=[l.strip() for l in html.unescape(re.sub(r'<[^>]+>','\n',
           re.sub(r'<(script|style)[^>]*>.*?</\1>','',s,flags=re.S))).split('\n') if l.strip()]
        def field(k):
            i=t.index(k) if k in t else -1
            return t[i+1] if 0<=i<len(t)-1 else ''
        shows=set(); title=''
        for m in re.finditer(r"<a class='film-projection[^>]*>",s):
            tag=m.group(0)
            de=re.search(r"data-date-extended='[^']*?(\d{2})/(\d{2})/(\d{4}) ore (\d{1,2}):(\d{2})'",tag)
            if not de: continue
            room=re.search(r"data-theater-name='([^']*)'",tag)
            tt=re.search(r"data-title='([^']*)'",tag)
            if tt and not title: title=html.unescape(tt.group(1)).strip()
            shows.add((f"{de.group(3)}-{de.group(2)}-{de.group(1)}",f"{int(de.group(4)):02d}:{de.group(5)}",
                       html.unescape(room.group(1)) if room else None))
        # the film's own labels sit between its title and its details; later on the
        # page, other films' cards carry their own labels
        head=t[:next((i for i,x in enumerate(t) if x.startswith('Durata:')),60)]
        dur=next((re.search(r'(\d+)',x).group(1) for x in t if re.match(r'^Durata:\s*\d+',x)),None)
        price=next((re.search(r'(\d+)[,.](\d{2})',x) for x in head if re.match(r'^INGRESSO \d',x)),None)
        poster=re.search(r"<meta content='([^']+)' property='og:image'>",s)
        films.append({'id':fid,'url':f'{RIVOLI_SITE}/film/{fid}','title':title or (t[0] if t else ''),
            'orig_label':'ORIG. VERSION' in head,'lingua':field('Lingua:').strip(),
            'director':field('Regia:'),'year':field('Anno:')[:4] or None,
            'runtime':int(dur) if dur else None,
            'price':float(price.group(1)+'.'+price.group(2)) if price else None,
            'poster':poster.group(1) if poster else None,
            'shows':[{'date':a,'time':b,'room':c} for a,b,c in sorted(shows)]})
    return {'status':'ok' if films else 'failed','films':films}

# ---------------------------------------------------------------- The Space parsing
def parse_space():
    try: result=json.load(open(os.path.join(RAW,'thespace.json')))['result']
    except Exception: return {'status':'failed','films':[]}
    films=[]
    for f in result or []:
        shows=[]
        for g in f.get('showingGroups') or []:
            for x in g.get('sessions') or []:
                st=x.get('startTime') or ''; et=x.get('endTime') or ''
                if len(st)<16: continue
                attrs=x.get('attributes') or []
                pr=re.search(r'(\d+)[,.](\d{2})',x.get('formattedPrice') or '')
                shows.append({'date':st[:10],'time':st[11:16],
                    'langs':[a.get('value') for a in attrs if a.get('attributeType')=='Language' and a.get('value')],
                    'format':' '.join(a['value'] for a in attrs if a.get('attributeType')=='Session'
                                      and a.get('value') and a['value']!='2D'),
                    'end':(et[:10],et[11:16]) if len(et)>=16 else None,'room':x.get('screenName'),
                    'price':float(pr.group(1)+'.'+pr.group(2)) if pr else None,
                    'ticket_url':'https://www.thespacecinema.it'+x['bookingUrl'] if x.get('bookingUrl') else None})
        films.append({'title':(f.get('filmTitle') or '').strip(),'original':(f.get('originalTitle') or '').strip(),
            'director':(f.get('director') or '').strip(),'genres':f.get('genres') or [],
            'runtime':f.get('runningTime'),'poster':f.get('posterImageSrc'),
            'release_year':(f.get('releaseDate') or '')[:4] or None,'shows':shows})
    return {'status':'ok','films':films}

# ---------------------------------------------------------------- UCI parsing
def parse_uci():
    rows=[];posters={};probed=[]
    for f in sorted(glob.glob(os.path.join(RAW,'uci','*.json'))):
        day=os.path.basename(f)[:-5]; probed.append(day)
        try: d=json.load(open(f))
        except Exception: continue
        for mv in (d.get('data') or []):
            if mv.get('poster'):
                posters[mv['slug']]={'poster':mv['poster'],
                    'genres':[g['name'] for g in (mv.get('genres') or [])],
                    'rating':(mv.get('rating') or {}).get('name')}
            for scr in (mv.get('screens') or []):
                for scrname,items in scr.items():
                    for it in items:
                        lang=((it.get('language') or {}).get('name') or '').strip()
                        sb=it.get('subtitles')
                        subs=(sb.get('name') or '').strip() if isinstance(sb,dict) else (sb or '').strip()
                        for p in (it.get('performances') or []):
                            if p.get('day')!=day: continue
                            # 'day' is the cinema's programme day: a 00:05 show on the night of
                            # Tue 15 is filed under the 15th but starts on Wed 16. starts_at
                            # carries the real calendar date, so that is what gets published.
                            rows.append({'date':(p.get('starts_at') or day)[:10],'programme_day':day,'time':p.get('actual_start_at') or (p.get('starts_at') or '')[11:16],
                                'title':html.unescape(mv['title']),'slug':mv['slug'],'version_slug':it.get('slug'),
                                'screen':scrname,'room':p.get('room'),
                                'lang':lang,'subs':subs,'price':p.get('price_starting_from'),
                                'perf_minutes':p.get('duration'),'cart_link':p.get('cart_link'),
                                'ends_at':p.get('ends_at'),
                                'release_date':it.get('release_date') if isinstance(it.get('release_date'),str) else None})
    return rows,posters,probed

# ---------------------------------------------------------------- shared
def guess_original(version_slug):
    """UCI names each version after the ORIGINAL title: 'ov-dune-part-three',
    'jp-godzilla-minus-zero', 'ov-the-further-mis-adv-of-cliff-imax'. Strip the language
    prefix, the trailing numeric id and the format suffix. Some are truncated by UCI, which
    is fine -- it is only a search hint, and every match is checked on year + title."""
    if not version_slug: return ''
    t=re.sub(r'^(ov|jp|kor|esp|eng|fra|ger)-','',version_slug)
    t=re.sub(r'-(imax|xl|3d|2d)$','',t)
    t=re.sub(r'-\d{3,}$','',t)
    return t.replace('-',' ').strip()

def trailer_search(fm):
    """A YouTube search link, not a specific video.

    We deliberately do NOT resolve a trailer to one video id. Doing that means matching
    our film against a third-party database, and an early attempt matched
    'Scrooge: Gli spiriti del Natale' (2026, Ti West) to 'Ebenezer' (1998 TV film) --
    right title, wrong film. A search for the correct title and year always lands the
    viewer in the right place and nothing goes stale."""
    # film_original comes from the Fiume listing's parentheses and is a real title.
    # original_guess comes from a UCI version slug and is often truncated or abbreviated
    # ('hunger games sunrise on the r', 'the further mis adv of cliff'), so it is NOT used
    # here -- the Italian release title is always exact and always finds the film.
    q=fm.get('film_original') or fm.get('film_it') or ''
    q=re.sub(r'\s+C\.A\.$','',q)   # UCI's "contenuto alternativo" marker, not part of the title
    year=''
    m=re.search(r'(19|20)\d{2}',fm.get('production') or '')
    if m: year=m.group(0)
    elif fm.get('release_year'): year=str(fm['release_year'])
    return 'https://www.youtube.com/results?'+urllib.parse.urlencode(
        {'search_query':f"{q} trailer {year}".strip()})

def split_title(t):
    m=re.match(r'^(.*?)\s*\((.+)\)\s*$',t)
    return (m.group(1).strip(),m.group(2).strip()) if m else (t.strip(),'')
def display(t): return DISPLAY_TITLE.get(t,t)
def fkey(t):
    import unicodedata
    return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',t.lower())
                  .encode('ascii','ignore').decode()).strip('-')
def category(audio,subs):
    if audio=='EN': return 'english_audio'
    if subs=='EN':  return 'english_subs'
    if audio=='ES': return 'spanish'
    return 'other'
def infer_audio(director,production):
    p=(production or '').lower()
    for keys,code in ((('giappone','japan'),'JA'),(('spagna','spain'),'ES'),
                      (('usa','g.b.','gran bretagna','u.k.','irlanda','australia','canada','nuova zelanda'),'EN'),
                      (('francia',),'FR'),(('germania',),'DE'),(('corea',),'KO'),(('italia',),'IT')):
        if any(k in p for k in keys):
            return code,f"inferred: production {production}, director {director}"
    return '?',f"inferred: undetermined (production {production or 'unknown'})"
def plus_minutes(date,time,minutes):
    dt=datetime.datetime.strptime(f"{date} {time}",'%Y-%m-%d %H:%M')+datetime.timedelta(minutes=minutes or 120)
    return dt.strftime('%Y-%m-%d'),dt.strftime('%H:%M')
def gcal(title,cinema,date,time,end,details):
    q={'action':'TEMPLATE','text':f"{title} — {cinema}",
       'dates':f"{date.replace('-','')}T{time.replace(':','')}00/{end[0].replace('-','')}T{end[1].replace(':','')}00",
       'location':THEATERS[cinema]['address'],'details':details,'ctz':TZ_LABEL}
    return 'https://calendar.google.com/calendar/render?'+urllib.parse.urlencode(q)

# ---------------------------------------------------------------- build
def build():
    prev={}
    if os.path.exists(JSON_PATH):
        try: prev=json.load(open(JSON_PATH))
        except Exception: prev={}
    fi=parse_fiume(); urows,uposters,probed=parse_uci()
    screenings=[];films={}

    for r in urows:
        if r['lang'] in NON_LANGUAGE or not r['lang']: continue
        audio=LANGMAP.get(r['lang'],r['lang'])
        subs=LANGMAP.get(r['subs'],r['subs']) if r['subs'] else 'none'
        it,orig=split_title(r['title']); key=fkey(it)
        po=uposters.get(r['slug'],{})
        films.setdefault(key,{'film_it':it,'film_original':orig,'poster_url':po.get('poster'),
            'genres':po.get('genres') or [],'director':'','production':'',
            'rating':po.get('rating'),
            'original_guess':guess_original(r.get('version_slug')),
            'release_year':(r.get('release_date') or '')[:4] or None})
        end=(r['ends_at'][:10],r['ends_at'][11:16]) if r.get('ends_at') else plus_minutes(r['date'],r['time'],r.get('perf_minutes'))
        screenings.append({'date':r['date'],'time':r['time'],'film_key':key,'film_it':it,'film_original':orig,
            'cinema':'UCI Cinemas Verona','audio':audio,'subs':subs,'category':category(audio,subs),
            'format':'' if r['screen']=='2D' else r['screen'],'room':r['room'],'price_from':r.get('price'),
            'marker':f"{r['lang']} / sottotitoli {r['subs']}" if r['subs'] else r['lang'],
            'lang_source':'badge','end_time':end[1],'runtime_min':r.get('perf_minutes'),
            'ticket_url':('https://www.ucicinemas.it'+r['cart_link']) if r.get('cart_link') else None,
            'calendar_url':gcal(it,'UCI Cinemas Verona',r['date'],r['time'],end,
              f"{audio} audio, {'subtitles '+subs if subs!='none' else 'no subtitles'}"
              f" — {r['screen']}, {r['room']}. Admission time {r['time']}; the film itself starts about "
              f"{UCI_LEAD_MIN} minutes later. Source: ucicinemas.it")})

    for cinema,c in fi.items():
        for f in c['films']:
            vo=[s for s in f['shows'] if s['vo']]
            if not vo: continue
            raw_it,orig=split_title(f['title']); it=display(raw_it); key=fkey(it)
            audio,src=infer_audio(f['director'],f['production'])
            fm=films.setdefault(key,{'film_it':it,'film_original':orig,'poster_url':f.get('poster'),
                'genres':[],'director':f['director'],'production':f['production'],'rating':None})
            for fld,val in (('director',f['director']),('production',f['production']),
                            ('film_original',orig),('poster_url',f.get('poster'))):
                if not fm.get(fld) and val: fm[fld]=val
            dm=re.search(r'(\d+)',f.get('durata') or ''); mins=int(dm.group(1)) if dm else None
            for s in vo:
                end=plus_minutes(s['date'],s['time'],mins)
                screenings.append({'date':s['date'],'time':s['time'],'film_key':key,'film_it':it,
                    'film_original':orig,'cinema':cinema,'audio':audio,'subs':'IT',
                    'category':category(audio,'IT'),'format':'','room':None,'price_from':None,
                    'marker':s['marker'],'lang_source':src,'end_time':end[1],'runtime_min':mins,
                    'ticket_url':None,
                    'calendar_url':gcal(it,cinema,s['date'],s['time'],end,
                      f"Original version with Italian subtitles (marked {s['marker']} on the programme). "
                      f"Audio language {audio} ({src}). No online ticketing — box office only. Source: cinemafiume.it")})

    # ---- Multisala Rivoli: the original version is its own film page, language stated
    ri=parse_rivoli()
    for f in ri['films']:
        L=f['lingua'].upper()
        audio=IT_LANG.get(L,L.title() if L else '?')
        if audio=='IT' or (audio=='?' and not f['orig_label']): continue
        it,orig=split_title(f['title']); it=display(it); key=fkey(it)
        fm=films.setdefault(key,{'film_it':it,'film_original':orig,'poster_url':f['poster'],
            'genres':[],'director':f['director'],'production':'','rating':None,'release_year':f['year']})
        for fld,val in (('director',f['director']),('poster_url',f['poster'])):
            if not fm.get(fld) and val: fm[fld]=val
        for s in f['shows']:
            end=plus_minutes(s['date'],s['time'],f['runtime'])
            screenings.append({'date':s['date'],'time':s['time'],'film_key':key,'film_it':fm['film_it'],
                'film_original':fm.get('film_original') or orig,'cinema':RIVOLI,'audio':audio,'subs':'IT',
                'category':category(audio,'IT'),'format':'','room':s['room'],'price_from':f['price'],
                'marker':'ORIG. VERSION'+(f" · Lingua {f['lingua']}" if f['lingua'] else ''),
                'lang_source':'badge' if audio!='?' else 'undetermined: labelled ORIG. VERSION, no language given',
                'end_time':end[1],'runtime_min':f['runtime'],'ticket_url':f['url'],
                'calendar_url':gcal(fm['film_it'],RIVOLI,s['date'],s['time'],end,
                  f"Original version with Italian subtitles (listed as ORIG. VERSION"
                  f"{', Lingua '+f['lingua'] if f['lingua'] else ''}). {s['room'] or ''}. "
                  f"Tickets: {f['url']} Source: multisalarivoli.it")})

    # ---- The Space: "LINGUA ORIGINALE" names no language, so take the audio from a
    # source that states it for the same film (UCI's badge, Rivoli's "Lingua:").
    stated={}
    for s in screenings:
        if s['lang_source']=='badge' and s['audio'] not in ('IT','?'):
            stated.setdefault(s['film_key'],{}).setdefault(s['audio'],s['cinema'])
    sp=parse_space()
    for f in sp['films']:
        vo=[s for s in f['shows'] if s['langs'] and any(l!='ITALIANO' for l in s['langs'])]
        if not vo: continue
        it,orig=split_title(f['title']); it=display(it); key=fkey(it)
        fm=films.setdefault(key,{'film_it':it,'film_original':f['original'] or orig,'poster_url':f['poster'],
            'genres':f['genres'],'director':f['director'],'production':'','rating':None,
            'release_year':f['release_year']})
        for fld,val in (('director',f['director']),('poster_url',f['poster']),('genres',f['genres'])):
            if not fm.get(fld) and val: fm[fld]=val
        known=stated.get(key,{})
        if len(known)==1:
            audio,where=next(iter(known.items()))
            src=f"same film listed with {audio} audio at {where}"
        else:
            audio='?'
            src=('undetermined: The Space tags it LINGUA ORIGINALE without naming the language'+
                 (f" and other cinemas list it in {', '.join(sorted(known))}" if known else ''))
        for s in vo:
            marker=' / '.join(l for l in s['langs'] if l!='ITALIANO')
            if marker!='LINGUA ORIGINALE' and marker.upper() in IT_LANG:
                a,lsrc=IT_LANG[marker.upper()],'badge'
            else: a,lsrc=audio,src
            end=s['end'] or plus_minutes(s['date'],s['time'],f['runtime'])
            screenings.append({'date':s['date'],'time':s['time'],'film_key':key,'film_it':fm['film_it'],
                'film_original':fm.get('film_original') or '','cinema':SPACE,'audio':a,'subs':'IT',
                'category':category(a,'IT'),'format':s['format'],'room':s['room'],'price_from':s['price'],
                'marker':marker,'lang_source':lsrc,'end_time':end[1],'runtime_min':f['runtime'],
                'ticket_url':s['ticket_url'],
                'calendar_url':gcal(fm['film_it'],SPACE,s['date'],s['time'],end,
                  f"Original language with Italian subtitles (tagged {marker}). Audio {a} ({lsrc}). "
                  f"{s['room'] or ''}. Source: thespacecinema.it")})

    # ---- a soft source that could not be read keeps its last known showtimes
    stale=[]
    for name,src in ((RIVOLI,ri),(SPACE,sp)):
        if src['status']=='ok': continue
        kept=[s for s in (prev.get('screenings') or []) if s['cinema']==name]
        for s in kept:
            screenings.append(s)
            if s['film_key'] not in films and s['film_key'] in (prev.get('films') or {}):
                films[s['film_key']]=prev['films'][s['film_key']]
        stale.append(name); log(f"  !! {name} could not be read — kept its {len(kept)} previous showtime(s)")

    screenings=[s for s in screenings if s['date']>=TODAY.isoformat()]
    screenings.sort(key=lambda s:(s['date'],s['time'],s['cinema'],s['film_it']))

    # ---- trailer links
    for fm in films.values(): fm['trailer_url']=trailer_search(fm)

    # ---- diff against the previous run
    # Keyed on film_key, the stable slug, not on the printed title: cinemas
    # re-case and re-punctuate titles (ALL CAPS -> Title Case, ' -> ’) without
    # the showtime itself changing, and keying on film_it made every such edit
    # look like a showtime disappearing and an identical one appearing.
    def ident(s): return (s['film_key'],s['cinema'],s['date'],s['time'])
    old={ident(s):s for s in (prev.get('screenings') or [])}
    new_count=0
    for s in screenings:
        o=old.get(ident(s))
        if o:
            s['first_seen']=o.get('first_seen',TODAY.isoformat()); s['is_new']=False
        else:
            s['first_seen']=TODAY.isoformat(); s['is_new']=bool(prev); new_count+=bool(prev)
    cur=set(map(ident,screenings))
    removed=[{'film':v.get('film_it',k[0]),'cinema':k[1],'date':k[2],'time':k[3]}
             for k,v in old.items() if k not in cur and k[2]>=TODAY.isoformat()]

    # ---- posters on disk
    os.makedirs(os.path.join(ROOT,'posters'),exist_ok=True)
    for key,fm in films.items():
        u=fm.get('poster_url')
        if not u: fm['poster']=None; continue
        ext=os.path.splitext(u.split('?')[0])[1].lower()
        if ext not in ('.jpg','.jpeg','.png','.webp'): ext='.jpg'
        rel=f"posters/{key}{ext}"; dst=os.path.join(ROOT,rel)
        # fetch again when the source image changed, not only when the file is missing
        if not os.path.exists(dst) or (prev.get('films') or {}).get(key,{}).get('poster_url')!=u:
            subprocess.run(['curl','-sL','--max-time','60','-o',dst,u],check=False)
        fm['poster']=rel if os.path.exists(dst) and os.path.getsize(dst)>1000 else None

    # ---- sources
    sources={}
    for cinema,c in fi.items():
        alld=sorted({s['date'] for f in c['films'] for s in f['shows']})
        sources[THEATERS[cinema]['site']]={'cinema':cinema,'status':c['status'],
            'dates_covered':f"{alld[0]}..{alld[-1]}" if alld else '','missing_dates':[],
            'vo_footnote_present':c['has_vo_note']}
    withperf=sorted({r['programme_day'] for r in urows})
    gaps=[d for d in probed if withperf and withperf[0]<d<withperf[-1] and d not in withperf]
    sources[THEATERS['UCI Cinemas Verona']['site']]={'cinema':'UCI Cinemas Verona',
        'status':'ok' if urows else 'failed',
        'dates_covered':f"{withperf[0]}..{withperf[-1]}" if withperf else '',
        'missing_dates':gaps,'api':UCI_API.format(slug=UCI_SLUG,date='{YYYY-MM-DD}'),
        'probed_through':probed[-1] if probed else ''}
    for name,src in ((RIVOLI,ri),(SPACE,sp)):
        alld=sorted({s['date'] for f in src['films'] for s in f['shows']})
        sources[THEATERS[name]['site']]={'cinema':name,
            'status':'ok' if src['status']=='ok' else 'unreadable this run, last known showtimes kept',
            'dates_covered':f"{alld[0]}..{alld[-1]}" if alld else '','missing_dates':[]}

    content_hash=hashlib.sha256(json.dumps(
        {'screenings':[{k:v for k,v in s.items() if k not in ('first_seen','is_new')} for s in screenings],
         'films':films,'theaters':THEATERS},
        sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]

    data={'built_at':NOW.strftime('%Y-%m-%dT%H:%M:%S'),'timezone':TZ_LABEL,'content_hash':content_hash,
          'theaters':THEATERS,'sources':sources,'films':films,'screenings':screenings,
          'removed_since_last_run':removed,
          'previous_run':prev.get('built_at'),
          '_prev_raw':prev}

    cc=collections.Counter(s['category'] for s in screenings)
    log(f"\n  {len(screenings)} qualifying showtimes  {dict(cc)}")
    log(f"  {len(films)} films, {sum(1 for f in films.values() if not f['poster'])} without a poster")
    if prev: log(f"  {new_count} new since {prev.get('built_at','?')[:16]}, {len(removed)} removed")
    else:    log("  first run — nothing to compare against")
    for u,src in sources.items():
        if src['status']!='ok' and src['cinema'] not in SOFT_SOURCES:
            log(f"  !! SOURCE FAILED: {src['cinema']} {u}")

    bits=[f"{len(screenings)} showtimes", f"{len(films)} films"]
    if prev: bits.append(f"{new_count} new, {len(removed)} gone")
    open(os.path.join(ROOT,'build','summary.txt'),'w').write(', '.join(bits)+'\n')

    data['_check']={'unchanged':bool(prev) and prev.get('content_hash')==content_hash,
                    'screenings':len(screenings),'films':len(films),'new':new_count,
                    'removed':len(removed),'uci_performances':len(urows),
                    'failed_sources':[src['cinema'] for src in sources.values()
                                      if src['status']!='ok' and src['cinema'] not in SOFT_SOURCES],
                    'stale_sources':stale}
    return data

WD_S=['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
MO_S=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
def nice_date(iso):
    try:
        d=datetime.date.fromisoformat(iso)
        return f"{WD_S[d.weekday()]} {d.day} {MO_S[d.month-1]}"
    except Exception:
        return iso

def lang_phrase(s):
    subs='no subtitles' if s.get('subs')=='none' else f"{s.get('subs')} subtitles"
    return f"{s.get('audio')} audio, {subs}"

PER_FILM_CAP=10
def write_release_notes(data,prev,removed):
    """A release body that states the actual change, film by film.

    The point is that the notification email is readable on its own -- you should not
    have to open the site to find out what moved."""
    if os.path.exists(NOTES_PATH): os.remove(NOTES_PATH)
    if not prev: return False          # first run: nothing to compare, no release
    new=[s for s in data['screenings'] if s.get('is_new')]
    if not new and not removed: return False

    prev_films={s['film_it'] for s in (prev.get('screenings') or [])}
    out=[]
    if new:
        by={}
        for s in new: by.setdefault(s['film_it'],[]).append(s)
        out.append(f"## {len(new)} new showtime{'s' if len(new)!=1 else ''}\n")
        for title in sorted(by,key=lambda t:by[t][0]['date']):
            ss=sorted(by[title],key=lambda s:(s['date'],s['time']))
            first=' \u2014 **new to the schedule**' if title not in prev_films else ''
            out.append(f"**{title}**{first}  ")
            out.append(f"_{lang_phrase(ss[0])}_\n")
            for s in ss[:PER_FILM_CAP]:
                where=s['cinema']+(f" \u00b7 {s['room']}" if s.get('room') else '')+ \
                      (f" \u00b7 {s['format']}" if s.get('format') else '')
                line=f"- {nice_date(s['date'])} at **{s['time']}** \u2014 {where}"
                if s.get('price_from'): line+=f" \u00b7 from \u20ac{float(s['price_from']):.2f}"
                if s.get('ticket_url'): line+=f" \u00b7 [buy]({s['ticket_url']})"
                else: line+=" \u00b7 box office only"
                out.append(line)
            if len(ss)>PER_FILM_CAP:
                out.append(f"- \u2026and {len(ss)-PER_FILM_CAP} more showtime(s) for this film")
            out.append("")
    if removed:
        out.append(f"## {len(removed)} showtime{'s' if len(removed)!=1 else ''} no longer listed\n")
        for r in sorted(removed,key=lambda r:(r['date'],r['time'])):
            out.append(f"- {nice_date(r['date'])} at {r['time']} \u2014 {r['film']}, {r['cinema']}")
        out.append("")

    cats={}
    for s in data['screenings']: cats[s['category']]=cats.get(s['category'],0)+1
    label={'english_audio':'English audio','english_subs':'English subtitles',
           'spanish':'Spanish','other':'other original version'}
    parts=[f"{v} {label.get(k,k)}" for k,v in sorted(cats.items(),key=lambda x:-x[1])]
    out.append("---\n")
    out.append(f"Now listing **{len(data['screenings'])} showtimes** across "
               f"{len({s['cinema'] for s in data['screenings']})} cinemas: "+", ".join(parts)+".")
    cov=[f"{src['cinema']} {src['dates_covered']}" for src in data['sources'].values() if src.get('dates_covered')]
    out.append("\nCoverage: "+"; ".join(cov)+".")
    out.append("\nUCI's printed time is the admission time \u2014 the film starts about 25 minutes later.")
    open(NOTES_PATH,'w').write('\n'.join(out)+'\n')
    return True

def prune_posters(films):
    """Drop poster files no film references any more. Only safe once the scrape
    has passed validation -- a failed scrape sees few films and would delete the rest."""
    used={k for k in films}
    gone=0
    for p in glob.glob(os.path.join(ROOT,'posters','*')):
        if os.path.splitext(os.path.basename(p))[0] not in used:
            os.remove(p); gone+=1
    if gone: log(f"  pruned {gone} unused poster(s)")

def validate(data):
    """Refuse to publish a scrape that clearly went wrong.

    A genuinely quiet week is possible, so the gate checks that the SOURCES were
    read -- not that any particular film is showing."""
    c=data['_check']; problems=[]
    if c['failed_sources']:
        problems.append('source(s) unreadable: '+', '.join(c['failed_sources']))
    if c['uci_performances']==0:
        problems.append('UCI returned no performances at all for any date '
                        '(the API is reachable but empty, or the fetch was blocked)')
    for u,src in data['sources'].items():
        if src['cinema']!='UCI Cinemas Verona' and src['cinema'] not in SOFT_SOURCES and not src['dates_covered']:
            problems.append(f"{src['cinema']} page parsed to zero showtimes")
    return problems

if __name__=='__main__':
    if FETCH: log("fetching sources..."); fetch()
    else: log("using cached raw scrape")
    data=build()
    problems=validate(data)
    if problems:
        log("\nREFUSING TO PUBLISH \u2014 the scrape does not look healthy:")
        for p in problems: log("  - "+p)
        log("\nNothing was written: the existing schedule and page are left untouched.")
        sys.exit(2)
    if data['_check']['unchanged'] and not FORCE and os.path.exists(os.path.join(ROOT,'index.html')):
        log("\nno change since the last run \u2014 leaving every file untouched")
        log("(pass --force to rebuild anyway, e.g. after editing gen_site.py)")
        open(os.path.join(ROOT,'build','summary.txt'),'w').write('no change\n')
        sys.exit(0)
    # internal keys must not reach the committed file
    prev_raw=data.pop('_prev_raw',None)
    data.pop('_check',None)
    json.dump(data,open(JSON_PATH,'w'),ensure_ascii=False,indent=1)
    prune_posters(data['films'])
    if write_release_notes(data,prev_raw,data['removed_since_last_run']):
        log(f"  wrote release notes -> {os.path.relpath(NOTES_PATH,ROOT)}")
    for step in ('gen_md.py','gen_site.py'):
        subprocess.run([sys.executable,'-I',os.path.join(ROOT,step)],check=True)
    log("\nok")
