"""Build the public booking page for a talent from the editable card's data JSON.
Usage: python3 -I build_public.py <data.json> <headshot.jpg or ''> <out.html>
"""
import base64, html, json, re, sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
photo_path = sys.argv[2]
out = sys.argv[3]
e = lambda s: html.escape(str(s or ""), quote=True)


def href(u):
    u = str(u or "").strip()
    if not u:
        return ""
    if not re.match(r"^https?://", u, re.I):
        u = "https://" + u.lstrip("/")
    return u if re.match(r"^https?://[^\s\"'<>]+$", u, re.I) else ""


def split_link(line):
    i = line.rfind("|")
    label, url = (line, "") if i < 0 else (line[:i].strip(), line[i + 1:].strip())
    title, note = label, ""
    c = label.find(": ")
    if 0 < c < 60:
        title, note = label[:c], label[c + 2:]
    return title, note, href(url)


def links_html(items):
    out = []
    for line in items:
        t, n, u = split_link(line)
        name = f'<a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>' if u else f"<span>{e(t)}</span>"
        out.append(f'<li>{name}{f"<span class=note>{e(n)}</span>" if n else ""}</li>')
    return f'<ul class="links">{"".join(out)}</ul>'


def talk_cards(items):
    cards = []
    for line in items:
        title, _, rest = line.partition(": ")
        desc, fmt = rest, ""
        m = re.search(r"[.\u201d\"]\s+((Keynote|Workshop)[^.]*\.?)\s*$", rest)
        if m:
            desc, fmt = rest[: m.start() + 1].strip(), m.group(1).rstrip(".")
        desc = desc[:1].upper() + desc[1:]
        cards.append(f'<article class="talk"><h3>{e(title)}</h3>{f"<p>{e(desc)}</p>" if desc else ""}{f"<p class=fmt>{e(fmt)}</p>" if fmt else ""}</article>')
    return f'<div class="talks">{"".join(cards)}</div>'


def ul(items, cls="list"):
    return f'<ul class="{cls}">{"".join(f"<li>{e(x)}</li>" for x in items)}</ul>'


photo = ""
if photo_path:
    b64 = base64.b64encode(open(photo_path, "rb").read()).decode()
    photo = f'<img class="photo" src="data:image/jpeg;base64,{b64}" alt="{e(data["name"])}">'

first = data["name"].split()[0]
agency, agent = data.get("bookingAgency", ""), data.get("bookingAgent", "")
phone, email, sched = data.get("bookingPhone", ""), data.get("bookingEmail", ""), href(data.get("bookingUrl", ""))
tags = data.get("tags", [])[:8]
press = [p for p in data.get("press", [])]
seen_in = [split_link(p)[0] for p in press if "press page" not in p.lower()]

def sec(title, body):
    return f'<section class="sec"><div class="sec-h"><h2>{e(title)}</h2></div>{body}</section>' if body else ""

def split(a, b):
    return f'<div class="split">{a}{b}</div>' if a and b else (a or b)

def stat(x):
    i = x.find(" | ")
    if i > 0:
        num, rest = x[:i].strip(), x[i + 3:].strip()
    else:
        m = re.search(r"\$?\d[\d,.]*\s?[MKB]?\+|\$\d[\d,.]*[MKB]?", x)
        num = m.group(0).strip() if m else ""
        rest = x[len(num):].strip() if num and x.startswith(num) else x
    return f'<li>{f"<span class=num>{e(num)}</span>" if num else ""}<span>{e(rest)}</span></li>'

pub_photos = data.get("stagePhotosPublic", [])[:10]
reel_items = pub_photos * (4 if len(pub_photos) < 3 else 2)
reel_html = (f'<div class="reel" aria-label="Photos of {e(data["name"])} speaking"><div class="reel-track">'
             + "".join(f'<img src="{e(src)}" alt="{e(data["name"]) + " speaking" if i < len(pub_photos) else ""}"{" aria-hidden=true" if i >= len(pub_photos) else ""} loading="lazy">' for i, src in enumerate(reel_items))
             + '</div></div>') if pub_photos else ""
sc_list = data.get("showcasePublic") or []
if isinstance(sc_list, str):
    sc_list = [sc_list] if sc_list else []
sc_list, sc_link = sc_list[:3], href(data.get("showcaseLink", ""))
showcase_html = ""
if sc_list or sc_link:
    PRE = {"bright": "brightness(115%) contrast(105%)", "vivid": "contrast(115%) saturate(145%)", "warm": "sepia(28%) saturate(125%) brightness(104%)", "crisp": "contrast(125%) brightness(103%) saturate(110%)", "bw": "grayscale(100%) contrast(112%)"}
    def vtag(v):
        src, flt = (v, "") if isinstance(v, str) else (v.get("src", ""), PRE.get(v.get("filter", ""), ""))
        return f'<figure><video controls preload="metadata" playsinline src="{e(src)}"{f" style=\"filter:{flt}\"" if flt else ""}></video></figure>'
    body = (f'<div class="vids">{"".join(vtag(v) for v in sc_list)}</div>' if sc_list else "") + (f'<div><a class="btn primary" href="{e(sc_link)}" target="_blank" rel="noopener">Watch {e(first)} in action</a></div>' if sc_link else "")
    showcase_html = f'<section class="sec showcase"><div class="sec-h"><h2>See {e(first)} in action</h2></div>{body}</section>'
brand_items = data.get("brandsPublic")
if brand_items is None:
    brand_items = [{"name": b.get("name", "")} for b in (data.get("brands") or [])]
brand_items = [b for b in brand_items if b.get("name")][:10]
brands_html = ""
if brand_items:
    def btile(b, hide):
        inner = f'<img src="{e(b["src"])}" alt="{"" if hide else e(b["name"])}" loading="lazy">' if b.get("src") else f'<span>{e(b["name"])}</span>'
        return f'<li class="brand"{" aria-hidden=true" if hide else ""}>{inner}</li>'
    half = []
    while len(half) < 7:
        half += brand_items
    btitle = (data.get("titles") or {}).get("brands") or f"Brands {first} has worked with"
    brands_html = (f'<section class="sec"><div class="sec-h"><h2>{e(btitle)}</h2></div>'
                   f'<div class="brands" aria-label="{e(btitle)}"><ul class="brand-track">'
                   + "".join(btile(b, i >= len(brand_items)) for i, b in enumerate(half)) + "".join(btile(b, True) for b in half)
                   + f'</ul></div><p class="brand-print">{" · ".join(e(b["name"]) for b in brand_items)}</p></section>')
TT = {**{'talks': 'Keynotes & workshops', 'audiences': "Who it's for", 'proof': 'Track record', 'events': 'Stages', 'testimonials': 'What people say', 'press': 'Press, interviews & podcasts', 'videos': 'Watch', 'books': 'Books & projects', 'ventures': 'Companies'}, **(data.get("titles") or {})}
ckeys = [("collabWant", "Looking for"), ("collabOffer", "Can offer"), ("collabMeet", "Would like to meet")]
collab_html = ""
if any(data.get(k) for k, _ in ckeys):
    cards = "".join(f'<div class="ccard"><h3>{l}</h3>{ul(data[k])}</div>' for k, l in ckeys if data.get(k))
    collab_html = sec("How we can work together", f'<div class="collab">{cards}</div>')
aud = [a.strip() for a in str(data.get("audiences", "")).split(",") if a.strip()]

# full-width feature video under the summary; left out entirely when there is none
FEATURE_JS = '<script>(function(){var box=document.currentScript.previousElementSibling;if(!box)return;var v=box.querySelector("video"),f=box.querySelector("iframe[data-src]");\nvar W=window;if(!W.__vfS){W.__vfS={on:false,list:[]};var wake=function(){if(W.__vfS.on)return;W.__vfS.on=true;W.__vfS.list.forEach(function(fn){fn()});["pointerdown","keydown","touchend"].forEach(function(t){document.removeEventListener(t,wake,true)})};["pointerdown","keydown","touchend"].forEach(function(t){document.addEventListener(t,wake,true)})}var S=W.__vfS;\nvar seen=function(el,fn){if(!("IntersectionObserver" in W)){fn(true);return}new IntersectionObserver(function(es){es.forEach(function(e){fn(e.isIntersecting&&e.intersectionRatio>=0.5)})},{threshold:[0,0.5]}).observe(el)};\nif(f){var act=navigator.userActivation&&navigator.userActivation.hasBeenActive;var src=f.getAttribute("data-src");if(src.indexOf("youtube")>-1)src+="&enablejsapi=1&origin="+encodeURIComponent(location.origin);if(act||S.on)src=src.replace("mute=1","mute=0").replace("muted=1","muted=0");\nvar cmd=function(fn){try{f.contentWindow.postMessage(src.indexOf("vimeo")>-1?JSON.stringify(fn=="unMute"?{method:"setVolume",value:1}:{method:fn}):JSON.stringify({event:"command",func:fn,args:[]}),"*")}catch(x){}};\nvar yb=document.createElement("button");yb.type="button";yb.className="feat-snd";yb.textContent="\\ud83d\\udd0a Tap for sound";yb.hidden=!!(act||S.on);box.appendChild(yb);\nvar loud=function(){cmd("unMute");if(src.indexOf("vimeo")<0){try{f.contentWindow.postMessage(JSON.stringify({event:"command",func:"setVolume",args:[100]}),"*")}catch(x){}}yb.hidden=true};\nyb.addEventListener("click",function(e){e.stopPropagation();S.on=true;loud();cmd("playVideo")});\nS.list.push(loud);f.addEventListener("load",function(){try{f.contentWindow.postMessage(JSON.stringify({event:"listening",id:1}),"*")}catch(x){}if(S.on||act)setTimeout(loud,700)});\nseen(f,function(vis){if(vis){if(!f.src)f.src=src;else cmd("playVideo")}else if(f.src)cmd("pauseVideo")});return}\nif(!v)return;v.playsInline=true;v.muted=false;var b=document.createElement("button");b.type="button";b.className="feat-snd";b.textContent="\\ud83d\\udd0a Tap for sound";b.hidden=true;\nvar unmute=function(){if(v._userMuted)return;v._forced=false;v.muted=false;b.hidden=true};\nb.addEventListener("click",function(e){e.stopPropagation();S.on=true;v._userMuted=false;unmute();v.play().catch(function(){})});box.appendChild(b);S.list.push(unmute);\nv.addEventListener("volumechange",function(){if(v.muted&&!v._forced)v._userMuted=true;if(!v.muted){v._userMuted=false;b.hidden=true}});\nv.addEventListener("pause",function(){if(!v._auto)v._userPaused=true;v._auto=false});v.addEventListener("play",function(){v._userPaused=false});\nvar go=function(){v.muted=!!v._userMuted;v.play().catch(function(){v._forced=true;v.muted=true;b.hidden=false;v.play().catch(function(){})})};\nseen(v,function(vis){if(vis){if(v.paused&&!v._userPaused&&!v.ended)go()}else if(!v.paused){v._auto=true;v.pause()}})})();</script>'


def feature_html():
    src = data.get("featurePublic") or ""
    if src:
        return f'<div class="feature"><video controls preload="metadata" playsinline src="{e(src)}" aria-label="{e(first)} feature video"></video></div>' + FEATURE_JS
    link = href(data.get("featureLink", ""))
    if not link:
        return ""
    m = re.search(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|embed/|shorts/|live/)|youtu\.be/)([\w-]{6,})", link)
    v = re.search(r"vimeo\.com/(?:video/)?(\d+)", link)
    emb = f"https://www.youtube-nocookie.com/embed/{m.group(1)}?rel=0&autoplay=1&mute=1&playsinline=1" if m else (f"https://player.vimeo.com/video/{v.group(1)}?autoplay=1&muted=1&playsinline=1" if v else "")
    if emb:
        return f'<div class="feature"><iframe data-src="{e(emb)}" title="{e(first)} feature video" allow="autoplay; fullscreen; picture-in-picture; encrypted-media" allowfullscreen></iframe></div>' + FEATURE_JS
    return f'<div class="feature feature-link"><a class="btn primary" href="{e(link)}" target="_blank" rel="noopener">&#9654; Watch {e(first)}&#39;s video</a></div>'


glance = f"""<div class="sec-h"><h2>At a glance</h2></div><p class="lead">{e(data.get("summary"))}</p>
{feature_html()}
{f'<ul class="hl">{"".join(stat(h) for h in data.get("highlights", []))}</ul>' if data.get("highlights") else ""}
{f'<p class="seen">As seen in <b>{" · ".join(e(x) for x in seen_in)}</b></p>' if seen_in else ""}"""
blocks = [
    ("white", glance, ""),
    ("light", brands_html, ""),
    ("tint", sec(TT["talks"], talk_cards(data.get("talks", []))) + reel_html, ""),
    (None, split(sec(TT["audiences"], f'<div class="aud">{"".join(f"<span>{e(a)}</span>" for a in aud)}</div>' if aud else ""), sec(f"About {first}", f'<p class="prose">{e(data.get("bio"))}</p>' if data.get("bio") else "")), ""),
    (None, sec(TT["proof"], ul(data.get("proof", []), "list two") if data.get("proof") else ""), ""),
    (None, split(sec(TT["events"], ul(data.get("events", [])) if data.get("events") else ""), sec(TT["testimonials"], "".join(f"<blockquote>{e(t)}</blockquote>" for t in data.get("testimonials", [])))), ""),
    ("dark", sec(TT["press"], links_html(press) if press else "") + sec(TT["videos"], links_html(data.get("videos", [])) if data.get("videos") else ""), ""),
    (None, split(sec(TT["books"], links_html(data.get("books", [])) if data.get("books") else ""), sec(TT["ventures"], links_html(data.get("ventures", [])) if data.get("ventures") else "")), ""),
    (None, collab_html, ""),
    (None, sec(f"Find {first} online", links_html(data.get("links", [])).replace('class="links"', 'class="links pills"') if data.get("links") else ""), ""),
    ("tint", showcase_html, ""),
]
_fe = feature_html()
FEATURE_END = (f'<div class="band white"><div class="wrap"><section class="sec"><div class="sec-h"><h2>Watch {e(first)}</h2></div>{_fe}</section></div></div>' if _fe else "")
pdf_name = re.sub(r"[^a-z0-9]+", "-", data["name"].lower()).strip("-") + ".pdf"
subject_q = "Booking%20inquiry%3A%20" + "%20".join(data["name"].split())
contact_rows = []
if agent or agency:
    contact_rows.append(f'<div class="crow"><span class="lab">Agent</span><span>{e(agent)}{", " if agent and agency else ""}{e(agency)}</span></div>')
if phone:
    contact_rows.append(f'<div class="crow"><span class="lab">Phone</span><span class="sel">{e(phone)}</span><button class="btn small" data-copy="{e(phone)}">Copy</button></div>')
if email:
    contact_rows.append(f'<div class="crow"><span class="lab">Email</span><span class="sel">{e(email)}</span><a class="btn small gold no-print" href="mailto:{e(email)}?subject={e(subject_q)}">Email {e(agent.split()[-1] if agent else "us")}</a><button class="btn small" data-copy="{e(email)}">Copy</button></div>')

talk_titles = [t.partition(": ")[0] for t in data.get("talks", [])]

alt = 0
band_html = []
for cls, html_, id_ in blocks:
    if not html_:
        continue
    if cls is None:
        cls = "light" if alt % 2 else "white"; alt += 1
    band_html.append(f'<div class="band {cls}"><div class="wrap">{html_}</div></div>')
BANDS = "".join(band_html)
src_items = []
for line in data.get("sources") or []:
    lab, _, u = line.rpartition("|") if "|" in line else ("", "", line)
    u = href(u.strip()); lab = lab.strip()
    host_ = re.sub(r"^www\.", "", re.sub(r"^https?://([^/]+).*$", r"\1", u)) if u else ""
    src_items.append(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(lab or host_)}</a> <span class="host">{e(host_)}</span></li>' if u else f"<li>{e(lab or line)}</li>")
doc_items = [x for x in (data.get("docsPublic") or []) if x.get("src")]
DOCS = (f'<div class="band light"><div class="wrap"><section class="sec"><div class="sec-h"><h2>Credentials & documents</h2></div><ul class="docs">'
        + "".join(f'<li><a href="{e(x["src"])}" target="_blank" rel="noopener">{e(x.get("title") or x.get("name") or "Document")}</a>{f"<span>{e(x.get(chr(110)+chr(111)+chr(116)+chr(101)))}</span>" if x.get("note") else ""}</li>' for x in doc_items)
        + '</ul></section></div></div>') if doc_items else ""
SOURCES = (f'<div class="band white sources-band"><div class="wrap"><section class="sec"><div class="sec-h"><h2>Sources</h2></div><ol class="sources">{"".join(src_items)}</ol></section></div></div>' if src_items else "")
page = f'''<title>Book {e(data["name"])}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Sora:wght@500;600;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
/* Layout: booking one-sheet. Full-width hero band (photo, name, headline, two booking buttons), "at a glance" with highlights, talk cards, proof, then the booking section with agent contact and an inquiry builder. */
:root{{
  --bg:#F7F4FA; --surface:#FFFFFF; --sunk:#EEE8F4; --ink:#1C1427; --muted:#5E5470; --line:#E3DCEB;
  --accent:#5B2A86; --accent-ink:#FFFFFF; --soft:#F1E9FA;
  --band:#1E0B33; --band-ink:#FBF7FF; --band-muted:#C4B3DA; --band-accent:#E3B94C; --band-line:#3E2460;
  --tint:#F4EEFB; --gold:#B8892A; --gold-hi:#E3B94C; --shadow:rgba(42,16,70,.08);
  --warn:#A35F00; --warn-soft:#FBEBD2; --good:#1D7448; --good-soft:#DDF1E6; --bad:#B0281F;
  --f-display:"Sora",ui-sans-serif,system-ui,sans-serif;
  --f-body:"IBM Plex Sans",ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;
  --r:14px;
}}
@media (prefers-color-scheme: dark){{ :root:not([data-theme="light"]){{
  --bg:#120B1C; --surface:#1B1228; --sunk:#160E21; --ink:#F1EAF8; --muted:#AFA2C2; --line:#33264A;
  --accent:#C9A8F0; --accent-ink:#1A0F28; --soft:#2A1B40;
  --band:#0D0616; --band-ink:#F1EAF8; --band-muted:#AFA2C2; --band-accent:#E3B94C; --band-line:#3A2A55;
  --tint:#1A1030; --gold:#E3B94C; --gold-hi:#E8C463; --shadow:rgba(0,0,0,.3);
  --warn:#F0AB4A; --warn-soft:#2E2210; --good:#5BCB92; --good-soft:#12291E; --bad:#F2847A;
  color-scheme:dark }}}}
:root[data-theme="dark"]{{
  --bg:#120B1C; --surface:#1B1228; --sunk:#160E21; --ink:#F1EAF8; --muted:#AFA2C2; --line:#33264A;
  --accent:#C9A8F0; --accent-ink:#1A0F28; --soft:#2A1B40;
  --band:#0D0616; --band-ink:#F1EAF8; --band-muted:#AFA2C2; --band-accent:#E3B94C; --band-line:#3A2A55;
  --tint:#1A1030; --gold:#E3B94C; --gold-hi:#E8C463; --shadow:rgba(0,0,0,.3);
  --warn:#F0AB4A; --warn-soft:#2E2210; --good:#5BCB92; --good-soft:#12291E; --bad:#F2847A;
  color-scheme:dark }}
*{{box-sizing:border-box}}
body{{background:var(--bg);color:var(--ink);font-family:var(--f-body);font-size:15px;line-height:1.55}}
body::before{{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:10;background:var(--band)}}
h1,h2,h3{{font-family:var(--f-display);margin:0;letter-spacing:-.01em;text-wrap:balance}}
h2{{font-size:1.15rem;font-weight:600}}
h3{{font-size:.98rem;font-weight:600}}
p{{margin:0}}
a{{color:var(--accent)}}
button,input,select,textarea{{font:inherit;color:inherit}}
:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
.wrap{{max-width:820px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
.hero{{background:var(--band);color:var(--band-ink)}}
.hero .wrap{{padding-block:28px 30px;display:flex;flex-direction:column;gap:18px}}
.vlogo{{display:inline-flex;align-items:center;gap:12px;text-decoration:none;color:#E3B94C}}.vlogo .vmark{{width:64px;height:64px;flex:none}}.vword{{display:flex;flex-direction:column;line-height:1}}.vword b{{font-family:var(--f-display,Inter,system-ui,sans-serif);font-size:20px;letter-spacing:.12em;color:#fff;font-weight:800}}.vword small{{font-size:10.5px;letter-spacing:.42em;color:#E3B94C;font-weight:700;margin-top:4px}}.vtop{{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}}.vrep{{font-size:.72rem;letter-spacing:.09em;text-transform:uppercase;color:var(--band-muted,#C4B3DA);font-weight:600}}
.brandline{{display:flex;align-items:center;gap:8px;font-size:.72rem;letter-spacing:.09em;text-transform:uppercase;color:var(--band-muted);font-weight:600}}
.idrow{{display:flex;gap:20px;align-items:center;flex-wrap:wrap}}
.photo{{width:132px;height:132px;border-radius:14px;object-fit:cover;flex:none;max-width:100%}}
.idtext{{flex:1;min-width:220px;display:flex;flex-direction:column;gap:8px}}
.hero h1{{font-size:2rem;line-height:1.1;font-weight:700}}
.hero .headline{{font-size:1.05rem;color:var(--band-ink)}}
.hero .where{{color:var(--band-muted);font-size:.9rem}}
.tags{{display:flex;flex-wrap:wrap;gap:4px 10px}}
.tag{{color:var(--band-accent);font-weight:600;font-size:.84rem}}
.chips{{display:flex;flex-wrap:wrap;gap:6px}}
.chip{{border:1px solid var(--band-muted);color:var(--band-ink);border-radius:999px;padding:3px 10px;font-size:.8rem}}
.cta{{display:flex;gap:10px;flex-wrap:wrap}}
.btn{{display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid var(--line);background:var(--surface);border-radius:9px;padding:9px 14px;font-size:.92rem;font-weight:600;cursor:pointer;color:var(--ink);text-decoration:none}}
.btn.primary{{background:var(--accent);color:var(--accent-ink);border-color:var(--accent)}}
.hero .btn.secondary{{background:transparent;color:var(--band-ink);border-color:var(--band-muted)}}
.btn.small{{padding:4px 10px;font-size:.8rem;font-weight:500}}
main.wrap{{padding-block:24px 56px;display:flex;flex-direction:column;gap:26px}}
.glance{{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:20px;display:flex;flex-direction:column;gap:14px}}
.lead{{font-size:1.04rem;line-height:1.62;max-width:68ch}}
.hl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin:0;padding:0;list-style:none}}
.hl li{{background:var(--soft);border-radius:10px;padding:10px 12px;font-weight:500;font-size:.92rem}}
.seen{{font-size:.86rem;color:var(--muted)}}
.seen b{{color:var(--ink);font-weight:600}}
.sec{{display:flex;flex-direction:column;gap:12px}}
.prose{{max-width:68ch}}
.talks{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px}}
.talk{{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:6px}}
.talk p{{font-size:.9rem}}
.talk .fmt{{color:var(--muted);font-size:.82rem;margin-top:auto}}
ul.list,ul.links{{margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:7px}}
ul.list li{{padding-left:18px;position:relative;max-width:68ch}}
ul.list li::before{{content:"";position:absolute;left:3px;top:.62em;width:6px;height:6px;border-radius:2px;background:var(--accent);transform:rotate(45deg)}}
ul.links li{{display:flex;flex-direction:column;gap:1px}}
ul.links a{{font-weight:500;word-break:break-word}}
ul.links .note{{font-size:.84rem;color:var(--muted)}}
blockquote{{margin:0;padding:10px 14px;border-left:3px solid var(--accent);background:var(--surface);border-radius:0 8px 8px 0;max-width:68ch}}
.book{{background:var(--surface);border:2px solid var(--accent);border-radius:var(--r);padding:20px;display:flex;flex-direction:column;gap:16px;scroll-margin-top:16px}}
.crow{{display:flex;gap:8px 12px;align-items:center;flex-wrap:wrap;font-size:.95rem}}
.lab{{font-size:.72rem;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);font-weight:600;min-width:52px}}
.sel{{user-select:all;font-weight:600;word-break:break-all}}
.fgrid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}}
.fgrid .wide{{grid-column:1/-1}}
label.f{{display:flex;flex-direction:column;gap:4px;font-size:.8rem;font-weight:600;color:var(--muted);min-width:0}}
.in{{width:100%;border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:8px;padding:9px 10px;font-size:.95rem;font-weight:400}}
textarea.in{{min-height:96px;resize:vertical}}
.star{{color:var(--accent)}}
.band.dark .form-card a.btn{{color:var(--ink)}}
.band.dark .form-card .btn.primary{{color:var(--accent-ink)}}
.out{{display:flex;flex-direction:column;gap:10px;background:var(--sunk);border-radius:10px;padding:14px}}
.out pre{{margin:0;white-space:pre-wrap;font-family:var(--f-body);font-size:.9rem}}
/* ---- section bands: alternating grounds, gold accent ---- */
.band{{padding-block:34px}}
.band.white{{background:var(--surface)}}
.band.light{{background:var(--bg)}}
.band.tint{{background:var(--tint)}}
.band.dark{{background:var(--band);color:var(--band-ink)}}
.band.dark .muted,.band.dark .empty,.band.dark .note,.band.dark .fmt{{color:var(--band-muted)}}
.band.dark a{{color:var(--band-accent)}}
.band.dark .btn.ghost{{color:var(--band-accent)}}
.band.dark .sform,.band.dark .form-card{{background:var(--surface);color:var(--ink)}}
.band.dark .sform a{{color:var(--accent)}}
.band > .wrap{{display:flex;flex-direction:column;gap:22px}}
.sec-h h2{{font-size:1.45rem;font-weight:700;display:flex;flex-direction:column;gap:10px}}
.sec-h h2::before{{content:"";width:34px;height:4px;border-radius:2px;background:var(--gold)}}
.split{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:34px}}
.split > *{{min-width:0}}
/* glance */
.lead{{font-size:1.12rem;line-height:1.65;max-width:70ch}}
.hl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:0;padding:0;list-style:none}}
.hl li{{background:var(--band);color:var(--band-ink);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:6px;border-top:4px solid var(--gold);font-size:.92rem;font-weight:500}}
.hl .num{{font-family:var(--f-display);font-size:1.85rem;line-height:1;font-weight:700;color:var(--gold-hi);font-variant-numeric:tabular-nums}}
.seen{{font-size:.9rem;color:var(--muted)}}
.seen b{{color:var(--ink);font-weight:600}}
/* talks */
.talks{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}}
.talk{{background:var(--surface);border:1px solid var(--line);border-top:5px solid var(--accent);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:8px;box-shadow:0 6px 18px var(--shadow)}}
.talk:nth-child(3n+2){{border-top-color:var(--gold)}}
.talk:nth-child(3n){{border-top-color:var(--band)}}
.talk h3{{font-size:1.05rem}}
.talk p{{font-size:.92rem}}
.talk .fmt{{margin-top:auto;align-self:flex-start;background:var(--soft);color:var(--accent);border-radius:999px;padding:3px 10px;font-size:.78rem;font-weight:600}}
/* audiences */
.aud{{display:flex;flex-wrap:wrap;gap:8px}}
.aud span{{background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:7px 14px;font-weight:500;font-size:.92rem}}
.band.tint .aud span{{border-color:transparent}}
/* proof */
ul.list.two{{display:block;columns:2 280px;column-gap:34px}}
ul.list.two li{{break-inside:avoid;margin-bottom:10px}}
ul.list li::before{{background:var(--gold)}}
/* press on dark */
.band.dark ul.links{{gap:14px}}
.band.dark ul.links a,.band.dark ul.links > li > span{{font-family:var(--f-display);font-size:1.05rem;font-weight:600}}
/* online links as pills */
ul.links.pills{{flex-direction:row;flex-wrap:wrap;gap:8px}}
ul.links.pills li{{display:block}}
ul.links.pills a{{display:inline-block;border:1px solid var(--line);background:var(--surface);border-radius:999px;padding:7px 14px;text-decoration:none;font-weight:600}}
ul.links.pills .note{{display:none}}
blockquote{{border-left-color:var(--gold);font-size:1rem}}
/* booking band */
.book-h{{display:flex;flex-direction:column;gap:6px}}
.crow .lab{{color:var(--gold-hi)}}
.band.dark .crow .sel{{color:var(--band-ink)}}
.btn.gold{{background:var(--gold-hi);color:#1A1405;border-color:var(--gold-hi)}}
[hidden]{{display:none!important}}
.band.dark a.btn.gold,.band.dark .btn.gold{{color:#1A1405}}
.band.dark a.btn:not(.gold):not(.primary){{color:var(--ink)}}
.band.dark .form-card .muted,.band.dark .form-card .small{{color:var(--muted)}}
.band.dark .form-card h3{{color:var(--ink)}}
.form-card{{border-radius:var(--r);padding:18px;display:flex;flex-direction:column;gap:14px}}

.hero .btn.primary{{background:var(--gold-hi);border-color:var(--gold-hi);color:#241405;font-size:1rem;padding:11px 18px}}
.hero .chip{{border-color:var(--band-line)}}
.hl li{{background:var(--band);border-top-color:var(--gold-hi)}}
.hl .num{{font-size:2rem}}
.talk{{border-top-color:var(--accent)}}
.sec-h h2::before{{background:var(--gold-hi)}}
/* speaking-photo strip: drifts left to right, pauses on hover, static for reduced motion */
.reel{{overflow:hidden;border-radius:14px;-webkit-mask-image:linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent);mask-image:linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent)}}
.reel-track{{display:flex;width:max-content;animation:reel 38s linear infinite}}
.reel img{{height:230px;width:auto;max-width:none;margin-right:12px;border-radius:12px;object-fit:cover;display:block;background:var(--sunk)}}
.reel:hover .reel-track{{animation-play-state:paused}}
.brands{{overflow:hidden;-webkit-mask-image:linear-gradient(90deg,transparent,#000 6%,#000 94%,transparent);mask-image:linear-gradient(90deg,transparent,#000 6%,#000 94%,transparent)}}
.brand-track{{display:flex;width:max-content;list-style:none;margin:0;padding:4px 0;animation:brands 34s linear infinite}}
.brands:hover .brand-track{{animation-play-state:paused}}
@keyframes brands{{from{{transform:translateX(0)}}to{{transform:translateX(-50%)}}}}
.brand{{flex:none;height:84px;min-width:170px;margin:0 14px 0 0;padding:0 26px;display:flex;align-items:center;justify-content:center;background:#fff;border:1px solid #e7e0f0;border-radius:14px;box-shadow:0 4px 14px rgba(30,11,51,.06)}}
.brand img{{max-height:46px;max-width:150px;width:auto;height:auto;object-fit:contain;display:block}}
.brand span{{font-family:var(--f-display);font-weight:700;font-size:18px;letter-spacing:-.01em;color:#1E0B33;white-space:nowrap}}
.brand-print{{display:none}}
@media (prefers-reduced-motion:reduce){{.brands{{overflow-x:auto}}.brand-track{{animation:none}}}}
@media (max-width:560px){{.brand{{height:68px;min-width:136px;padding:0 18px}}.brand span{{font-size:15.5px}}.brand img{{max-height:36px;max-width:116px}}}}
@keyframes reel{{from{{transform:translateX(-50%)}}to{{transform:translateX(0)}}}}
@media (prefers-reduced-motion:reduce){{.reel{{overflow-x:auto}}.reel-track{{animation:none}}}}
@media (max-width:560px){{.reel img{{height:170px}}}}
.thumbs{{display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
.thumbs figure{{margin:0;display:flex;flex-direction:column;gap:4px;align-items:flex-start}}
.thumbs img{{width:84px;height:64px;object-fit:cover;border-radius:8px;display:block;max-width:100%}}
.reel-empty{{border:2px dashed var(--line);border-radius:14px;padding:22px;display:flex;flex-direction:column;gap:10px;align-items:flex-start;background:var(--surface)}}
.showcase video{{width:100%;max-width:100%;border-radius:14px;background:#000;display:block;aspect-ratio:16/9}}
html,body{{overflow-x:clip}}
.feature{{width:100%;background:#000;border-radius:14px;overflow:hidden}}
.feature video,.feature iframe{{display:block;width:100%;max-height:86vh;aspect-ratio:16/9;object-fit:contain;background:#000;border:0}}
.feature{{position:relative}}
.feat-snd{{position:absolute;left:50%;bottom:18px;transform:translateX(-50%);z-index:3;border:0;border-radius:999px;padding:0 24px;min-height:50px;font-weight:800;font-size:1.02rem;background:#E3B94C;color:#1E0B33;cursor:pointer;box-shadow:0 8px 24px rgba(0,0,0,.45);white-space:nowrap}}.feat-snd[hidden]{{display:none}}
.feature-link{{display:flex;justify-content:center;align-items:center;padding:56px 16px;background:var(--band)}}
@media print{{.feature{{display:none}}}}
/* print / PDF: light theme, full-bleed bands, no interactive bits */
.print-only{{display:none}}
@media print{{
  @page{{size:Letter;margin:0}}
  html,body{{margin:0;padding:0;-webkit-print-color-adjust:exact;print-color-adjust:exact;background:#fff}}
  :root{{padding:0}}
  body{{font-size:12.5px}}
  .lead{{font-size:.98rem}}
  .hl li{{padding:12px}}
  .hl .num{{font-size:1.55rem}}
  .sec-h h2{{font-size:1.2rem}}
  .band > .wrap{{gap:14px}}
  .hero h1{{font-size:1.75rem}}
  .photo{{width:112px;height:112px}}
  .book-band{{break-inside:avoid}}
  .no-print,.form-card,#toast,.cta,[data-copy],.reel,.brands{{display:none!important}}
  .brand-print{{display:block!important;font-weight:600}}
  .print-only{{display:block!important}}
  .wrap{{padding-left:40px;padding-right:40px;max-width:none}}
  .hero .wrap{{padding-block:30px}}
  .band{{padding-block:22px}}
  .talk,.hl li,blockquote,.aud,ul.list li,.crow,.sec-h{{break-inside:avoid}}
  .sec-h{{break-after:avoid}}
  .talk{{box-shadow:none}}
  a{{text-decoration:none}}
}}
.collab{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}}
.ccard{{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--gold-hi);border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:8px}}
.vids{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}}
.vids figure{{margin:0;min-width:0}}
.small{{font-size:.85rem}}
.muted{{color:var(--muted)}}
footer{{font-size:.8rem;color:var(--muted)}}
ul.docs{{margin:0;padding:0;list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}}
ul.docs li{{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--gold-hi);border-radius:12px;padding:12px 14px;display:flex;flex-direction:column;gap:4px}}
ul.docs a{{font-weight:600}}
ul.docs span{{font-size:.88rem;color:var(--muted)}}
ol.sources{{margin:0;padding-left:22px;display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:4px 28px;font-size:.84rem;color:var(--muted)}}
ol.sources a{{color:var(--muted);word-break:break-word}}
ol.sources .host{{opacity:.75}}
#toast{{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(20px + env(safe-area-inset-bottom,0px));z-index:30;background:var(--ink);color:var(--bg);padding:9px 16px;border-radius:999px;font-size:.88rem;font-weight:500;max-width:calc(100% - 32px)}}
</style>

<header class="hero"><div class="wrap">
  <div class="vtop"><a class="vlogo" href="https://vformationconsulting.com/" target="_blank" rel="noopener" aria-label="V Formation Consulting"><svg class="vmark" viewBox="0 0 1000 1000" role="img" aria-label="V Formation Consulting seal"><path fill="currentColor" fill-rule="evenodd" d="M538.4 875.0 515.0 875.3 513.8 876.2 513.8 882.2 515.3 886.3 515.0 892.8 516.5 897.9 516.2 911.0 517.7 916.6 517.4 924.3 516.5 926.7 518.0 927.6 523.6 928.2 527.8 927.0 527.5 913.9 529.5 910.4 532.8 907.4 538.4 906.2 545.9 902.3 548.2 899.1 549.4 893.7 548.8 886.6 547.3 883.1 544.4 878.9Z M529.2 883.3 534.6 884.5 537.5 887.2 537.5 894.0 535.5 896.7 531.9 898.2 526.6 897.6 524.2 892.5 524.2 889.0 525.4 886.0Z M471.1 875.6 471.4 903.8 469.9 908.6 470.2 920.2 469.0 921.9 468.7 925.8 475.2 927.6 479.1 927.6 480.3 926.7 479.7 913.9 481.4 909.2 483.8 907.7 485.9 908.6 488.6 911.5 492.7 921.6 496.3 927.3 501.9 928.5 506.1 927.6 506.4 925.8 500.7 916.9 496.3 906.5 496.3 905.0 502.2 897.9 504.6 893.4 504.6 887.2 503.1 882.8 498.7 878.0 495.4 876.2 493.0 876.2 490.7 875.0 472.2 875.0Z M488.9 884.2 493.3 887.8 493.6 893.1 490.7 897.3 486.5 898.8 483.8 898.5 480.6 895.5 480.3 889.9 480.9 888.1 485.3 884.8Z M439.6 870.6 438.1 872.1 437.8 876.8 433.7 883.6 422.4 905.3 418.2 911.2 414.7 918.7 417.0 920.5 424.2 921.6 425.3 920.7 425.3 916.9 428.6 912.1 434.6 910.4 443.8 911.2 446.1 913.9 446.4 924.6 452.4 926.4 456.5 926.4 457.4 925.8 457.4 921.6 455.6 913.3 454.4 897.6 451.2 877.4 448.8 871.8 444.0 871.5 441.4 870.3Z M441.7 889.6 443.8 891.4 444.9 901.2 443.8 902.3 436.9 901.8 435.1 900.6 435.4 897.3 439.6 890.8Z M579.1 867.0 572.0 867.9 569.6 869.1 566.6 869.1 564.6 870.3 560.7 870.3 558.6 871.5 555.4 871.8 553.0 873.6 554.2 877.4 554.2 880.4 555.4 882.5 556.2 892.3 558.0 895.5 558.0 898.2 559.2 900.9 558.9 905.0 560.1 907.1 560.1 912.4 561.9 915.4 561.9 921.9 563.7 922.8 569.9 923.1 577.0 920.7 580.6 920.7 589.8 919.0 591.0 917.8 591.0 912.7 588.9 908.9 586.8 908.6 581.8 910.7 579.1 910.7 575.5 911.8 571.7 910.4 570.5 906.5 570.5 903.2 573.2 899.4 581.8 897.6 583.6 895.8 583.6 891.7 582.1 888.7 579.4 888.4 577.9 889.3 569.6 890.2 566.6 888.4 566.0 883.6 568.7 879.2 574.1 877.1 580.9 876.8 581.8 876.2 581.8 871.2 580.6 868.2Z M378.7 855.4 377.9 856.0 377.9 858.7 376.4 861.7 375.2 869.1 372.8 874.7 372.8 878.0 370.4 883.1 366.6 895.8 364.5 899.4 364.5 901.5 362.7 904.7 368.4 907.4 373.1 908.3 374.6 907.1 376.4 903.5 377.6 894.6 379.0 891.1 380.8 889.3 384.1 888.1 392.4 889.9 396.0 891.4 397.4 893.1 397.4 897.0 392.7 913.0 397.2 915.7 402.5 916.6 404.0 914.5 407.8 894.3 411.4 887.2 412.9 877.1 417.0 866.1 415.6 864.6 409.9 863.2 405.8 863.5 404.6 865.5 404.9 870.3 403.7 872.4 403.7 875.9 401.3 881.9 399.2 883.3 395.7 882.2 392.7 882.2 386.2 879.5 384.4 877.7 383.5 875.0 383.8 872.1 388.5 859.3 385.6 857.2Z M629.0 854.3 625.4 854.9 620.4 856.9 627.8 880.7 628.1 884.8 627.2 885.4 621.5 882.2 618.3 878.6 611.2 873.3 600.8 863.8 596.0 863.2 590.7 865.2 593.4 874.4 593.4 876.5 594.5 878.6 594.5 880.4 598.1 891.1 598.1 893.1 599.3 895.2 599.3 897.6 600.8 900.6 600.8 904.1 602.0 906.2 601.7 910.1 603.7 916.0 610.0 914.5 613.5 912.1 606.1 891.1 606.7 888.1 609.1 885.4 611.5 886.0 614.7 889.0 616.8 889.9 620.4 893.4 627.5 898.2 633.1 903.8 636.7 905.0 640.2 904.7 643.2 902.9 643.2 900.9 641.7 897.6 639.1 886.6 636.1 880.7 634.6 873.8 632.2 868.2 630.2 855.4Z M352.6 844.2 347.0 844.2 340.8 847.1 337.2 850.7 336.0 854.6 336.0 860.5 338.4 867.6 346.4 875.9 348.8 880.1 347.3 885.4 344.0 888.1 338.4 888.1 334.2 886.3 327.7 880.7 325.3 881.6 323.2 885.4 324.1 887.8 328.6 891.7 335.4 895.5 339.0 896.7 345.5 897.0 353.2 894.9 357.1 892.3 358.6 889.0 359.8 883.1 359.5 877.4 356.2 871.5 346.4 860.2 346.1 856.3 347.0 854.9 349.4 853.4 353.5 853.1 357.7 855.1 361.5 859.0 362.4 861.4 363.9 861.7 366.9 855.4 366.9 853.1 362.1 848.6 357.1 845.7Z M661.9 839.7 654.2 840.6 647.1 843.6 641.4 847.7 638.8 853.4 638.8 858.4 640.0 862.3 644.7 867.9 649.2 870.6 653.9 871.8 664.6 872.4 668.4 874.1 670.2 876.2 670.5 880.7 668.2 883.9 664.9 885.7 653.3 887.5 654.2 893.4 656.0 895.2 664.0 894.9 673.8 890.8 678.5 887.2 681.5 881.0 681.5 874.7 679.1 869.7 675.9 865.8 673.5 864.4 666.1 862.6 654.8 862.9 650.6 859.3 650.0 855.1 652.1 851.0 658.4 848.9 665.5 848.0 665.2 843.9 663.7 840.9Z M687.4 822.8 686.6 824.9 691.6 831.7 693.4 835.9 695.2 837.6 704.1 853.7 707.0 857.5 709.7 862.9 711.5 869.4 713.3 870.0 717.1 868.5 722.2 864.9 723.1 863.2 722.8 861.7 711.8 846.2 704.4 830.5 697.8 818.9 696.9 818.3Z M281.7 804.7 279.3 806.8 277.5 811.5 272.2 819.5 270.4 823.7 260.3 837.3 257.3 842.7 254.4 845.7 253.5 848.3 260.3 852.8 262.7 853.1 267.4 844.2 271.3 840.0 274.3 834.4 278.1 830.8 279.0 827.5 280.5 827.2 281.4 843.0 282.6 847.1 282.6 865.5 287.0 870.0 288.5 870.3 291.8 867.0 294.2 861.7 297.7 857.2 299.5 853.4 304.5 847.7 313.1 833.2 317.9 828.7 318.2 827.0 310.2 822.5 308.1 822.5 304.8 829.3 302.8 831.7 301.3 835.6 299.2 837.6 297.4 841.2 295.0 843.6 293.3 843.3 291.8 840.0 290.6 817.8 289.4 810.3 286.1 806.8Z M728.4 796.7 719.2 802.0 713.6 806.8 711.5 807.7 708.5 811.2 708.2 813.3 720.4 828.4 733.5 847.4 736.7 854.3 738.2 854.6 742.1 853.1 746.8 848.0 746.5 846.2 739.1 837.3 738.5 833.8 740.9 830.8 745.0 830.8 751.0 832.6 760.8 837.0 763.4 836.7 767.0 833.5 767.6 831.4 762.8 828.7 760.8 828.4 751.0 824.0 748.6 822.2 745.9 807.7 744.1 803.8 740.9 799.3 736.1 796.7Z M732.0 807.1 736.4 811.5 737.0 816.9 733.5 821.0 728.4 822.8 724.5 818.0 725.1 810.3 726.9 808.0 728.7 807.1Z M247.0 776.5 243.7 776.8 238.3 775.9 233.3 776.8 227.1 779.2 222.9 782.1 217.3 787.8 214.9 791.9 214.9 793.4 212.5 798.5 212.5 809.1 214.0 813.6 217.3 819.2 224.4 825.2 233.0 829.0 241.9 829.3 254.7 824.9 262.7 817.2 266.8 807.1 266.3 796.4 262.4 787.2 258.5 782.4 254.1 779.2Z M247.3 786.9 250.2 788.4 255.0 794.3 256.2 803.5 253.5 810.9 247.8 816.6 242.8 819.2 238.1 820.4 232.4 818.9 227.1 816.0 224.1 812.7 223.2 810.0 222.9 802.0 224.7 797.6 231.8 789.8 236.3 787.2 239.8 786.0Z M775.6 759.9 772.6 761.1 769.1 761.1 763.4 763.7 755.7 771.7 753.0 775.6 752.7 778.3 751.6 780.1 751.6 782.7 750.4 785.7 750.4 789.6 751.6 791.6 751.6 794.6 752.7 798.8 757.5 805.9 761.1 809.7 765.8 813.3 769.7 815.1 774.7 816.3 781.8 816.3 788.7 814.8 794.0 812.4 799.1 807.4 802.0 802.9 804.1 795.2 804.4 786.3 802.9 780.1 799.6 774.1 793.7 767.0 785.4 761.4Z M769.1 772.9 774.7 771.4 777.7 771.4 785.4 774.7 792.2 783.0 794.3 787.8 794.0 796.1 792.8 798.5 786.9 804.1 781.2 806.2 775.9 805.9 768.8 802.0 762.8 795.5 760.5 789.3 760.2 784.2 762.5 778.6Z M208.4 731.4 206.9 732.0 205.7 734.3 201.5 738.2 200.4 740.6 185.2 755.7 182.5 756.9 178.4 761.4 170.1 767.6 170.1 769.4 174.5 775.3 177.2 776.8 188.8 764.9 192.0 763.1 194.7 764.6 195.0 766.1 193.5 770.0 193.2 773.2 191.2 777.4 190.0 785.1 188.2 788.4 189.4 791.3 194.4 795.8 195.9 795.2 200.9 781.5 201.2 776.2 202.1 773.5 204.5 771.7 212.2 772.6 218.2 771.4 221.4 769.7 224.1 767.3 227.1 758.4 226.8 752.2 225.6 749.8 217.0 739.1 211.0 732.9Z M210.2 746.5 213.1 747.7 215.8 750.7 217.0 753.0 217.0 757.8 213.4 761.9 210.7 763.4 209.3 763.4 204.5 761.1 203.0 759.6 202.4 757.2 204.5 751.0 207.5 747.7Z M198.9 714.5 195.3 711.5 192.6 711.8 190.0 714.5 187.3 715.6 183.4 719.5 167.1 730.8 159.1 738.2 153.8 740.9 152.6 743.2 155.8 748.3 159.1 751.0 161.5 750.4 178.4 737.9 185.2 730.8 200.9 720.4 201.2 718.3Z M812.4 708.2 807.1 713.3 805.9 716.5 815.4 722.8 817.8 725.1 827.0 730.8 832.3 735.5 832.3 736.4 829.9 737.3 821.9 737.3 813.6 736.1 805.0 736.4 792.8 734.9 791.0 735.5 787.2 740.3 786.0 743.8 787.2 745.6 795.2 752.4 804.1 759.0 807.4 762.2 814.2 766.7 819.8 771.1 823.4 775.3 824.6 775.6 829.6 772.0 831.7 767.9 831.7 766.4 822.2 760.8 811.8 753.0 809.4 750.1 809.7 747.4 812.4 746.2 821.0 746.2 832.3 747.4 841.8 747.4 844.5 748.3 847.1 745.6 848.9 740.0 847.7 737.9 823.4 717.7 815.1 709.4Z M871.2 472.2 867.9 477.9 867.6 481.4 866.4 483.2 866.4 498.7 867.6 501.0 867.6 504.0 869.1 508.2 873.0 514.1 882.2 515.0 894.0 514.1 897.3 512.9 897.9 506.7 895.8 501.9 879.5 502.5 876.8 499.0 876.2 495.7 876.2 491.2 878.0 484.4 879.8 481.2 886.3 476.4 893.7 474.6 899.1 474.6 906.8 476.7 910.1 478.2 914.5 482.3 917.5 489.5 917.5 498.4 914.2 506.4 913.6 509.9 920.7 512.3 924.0 512.0 925.5 510.8 927.9 502.8 928.8 496.6 928.8 488.0 924.9 474.0 916.3 464.5 911.2 462.2 905.0 460.4 894.6 460.1 889.6 460.7 884.8 462.2 877.1 466.0Z M77.8 434.3 77.5 436.0 76.0 437.8 76.0 442.0 75.1 443.5 74.8 448.2 75.4 449.4 79.3 449.4 93.5 454.1 114.0 463.3 116.4 464.8 117.2 466.6 112.5 469.0 105.7 470.2 103.3 471.4 100.0 471.4 97.7 472.5 89.9 473.7 83.7 476.1 80.1 476.1 77.8 477.3 72.1 477.9 69.8 483.8 69.8 491.8 70.6 495.1 72.1 495.1 82.5 490.1 90.8 488.3 99.7 483.8 108.3 481.7 114.0 479.4 117.5 479.4 119.3 478.5 132.4 476.1 136.2 474.0 136.8 472.8 136.8 466.0 136.2 462.7 134.8 461.0 105.1 447.6 79.3 434.0Z M914.8 389.7 903.5 393.0 898.8 393.0 896.1 394.2 892.0 394.2 889.9 395.4 884.8 395.7 883.3 396.6 877.4 396.6 874.7 397.7 868.2 397.7 865.8 398.9 855.1 399.5 854.9 403.4 855.7 404.9 855.7 408.7 858.4 412.9 861.7 412.6 873.0 408.4 883.3 406.6 886.3 405.5 893.4 404.9 895.5 406.4 895.5 407.2 888.1 415.0 878.0 423.6 862.3 439.6 862.0 445.2 864.1 449.4 881.9 448.5 889.6 445.8 900.9 444.9 904.4 443.5 914.8 442.0 921.9 442.6 924.0 442.0 924.0 434.8 922.2 429.5 921.3 428.9 918.1 431.0 913.6 432.2 909.2 432.2 907.1 433.4 901.8 433.4 898.2 434.6 890.8 434.3 889.0 433.1 889.3 430.1 891.7 426.5 898.8 419.7 907.1 414.7 915.1 406.9 916.6 402.5 916.6 395.4Z M906.8 358.3 904.4 355.3 903.2 355.0 899.7 357.4 893.7 358.6 891.7 359.8 889.0 359.8 882.8 362.1 880.7 362.1 871.2 365.7 864.1 366.9 858.4 369.2 847.4 370.1 847.7 374.9 848.6 376.1 848.6 380.2 849.8 382.0 850.1 385.6 851.3 387.4 852.5 387.7 861.7 383.5 870.3 381.4 879.8 376.4 887.8 374.6 898.8 370.1 907.4 367.8 908.6 366.6 908.6 363.9Z M94.7 353.2 93.8 354.7 93.8 358.9 92.6 360.3 92.6 363.3 90.2 370.1 90.5 372.8 89.3 374.9 89.3 377.6 87.0 382.9 86.7 386.8 85.5 388.2 85.8 391.2 86.7 391.8 89.9 391.2 100.6 393.6 129.7 402.8 142.2 408.7 143.1 408.4 147.5 401.0 148.1 395.1 133.9 391.8 126.7 389.1 123.8 386.8 123.8 383.2 126.7 376.4 127.9 368.7 127.6 366.6 122.3 364.5 119.0 364.2 118.1 364.8 118.4 367.2 117.5 371.0 116.4 373.1 115.2 379.3 112.8 384.1 110.4 384.4 101.8 382.0 99.7 380.5 99.1 377.3 100.3 371.6 104.2 363.3 104.8 356.8 103.9 355.6 96.2 352.9Z M270.4 315.8 266.0 322.4 260.0 335.1 259.7 337.5 257.6 341.3 256.5 349.1 255.0 351.7 255.0 356.2 254.1 358.3 254.7 361.8 254.1 382.6 255.3 385.3 255.0 391.8 260.0 407.5 260.0 410.5 262.1 414.4 262.4 416.7 265.7 424.5 279.3 449.1 284.4 455.3 285.0 457.1 287.9 460.1 288.8 462.2 291.8 465.1 292.7 467.2 299.8 475.5 300.7 477.6 304.5 481.4 305.4 483.5 312.6 491.8 313.4 493.9 318.8 500.4 321.8 506.1 325.6 510.8 328.0 515.9 327.1 516.5 325.9 515.9 318.8 507.9 308.1 497.5 300.1 491.2 266.5 457.7 258.2 447.3 242.8 423.9 240.1 417.0 236.9 412.6 234.5 407.5 229.4 393.9 226.5 390.0 225.3 390.3 224.7 394.2 222.9 396.9 223.2 402.5 221.7 404.9 221.7 431.6 223.2 434.6 222.9 440.5 224.1 442.6 224.1 446.4 226.8 453.0 226.5 454.7 228.9 460.4 229.1 463.0 236.6 478.8 250.8 499.0 263.3 511.4 268.0 514.7 272.8 519.7 275.2 520.9 278.7 524.5 287.6 531.0 292.7 533.7 298.3 538.4 304.5 542.0 309.6 546.2 314.0 548.2 316.7 550.6 330.4 559.2 337.5 565.7 338.1 567.5 336.9 568.4 334.5 568.1 317.3 559.2 315.2 558.9 276.3 540.2 255.3 528.9 233.9 514.4 229.7 510.2 226.2 507.9 220.2 501.6 214.0 496.9 213.1 497.8 212.2 503.7 213.7 507.0 213.4 509.3 214.9 512.3 214.9 514.7 216.1 516.8 217.0 521.5 219.4 528.6 224.1 539.0 231.5 550.6 235.4 554.5 236.6 557.1 244.0 564.6 252.9 571.1 266.3 578.5 284.1 585.6 287.0 585.9 301.0 590.7 316.7 593.9 341.9 602.6 354.1 608.5 359.2 612.6 362.1 614.1 363.3 615.9 359.5 617.1 343.7 611.5 340.2 611.5 334.2 609.1 331.6 609.1 328.9 607.9 325.0 607.9 322.4 606.7 317.0 606.7 314.3 605.5 307.8 605.5 305.4 604.3 296.5 604.3 294.2 603.1 287.9 603.1 285.2 602.0 279.0 602.0 275.5 600.8 271.3 600.8 269.2 599.6 257.9 597.2 246.4 592.5 239.2 591.3 238.6 592.2 240.7 597.5 245.2 604.6 260.9 620.7 271.9 628.1 285.8 634.3 304.5 639.1 319.4 641.4 352.6 642.9 363.6 644.1 365.1 645.0 369.0 645.0 384.1 650.3 392.4 656.0 392.1 656.9 390.0 657.5 385.0 656.6 358.0 656.9 356.5 657.8 351.1 657.8 348.8 658.9 346.1 658.9 344.0 660.1 341.3 660.1 339.6 661.3 329.8 662.5 327.4 663.7 320.0 663.7 317.6 664.9 302.8 664.9 297.7 666.7 298.0 668.2 299.8 669.9 312.3 676.2 320.6 678.5 328.3 681.8 337.5 683.3 364.8 682.4 378.5 680.0 385.6 679.7 388.2 678.8 404.6 678.8 426.5 683.3 444.3 689.8 444.9 688.3 443.8 686.0 423.0 659.5 408.4 638.2 397.7 618.6 385.0 586.8 375.2 555.1 372.5 541.7 371.0 538.7 367.5 523.3 358.9 498.1 352.9 485.0 343.7 469.6 339.3 464.2 325.3 443.5 318.8 435.7 317.0 432.5 307.8 420.6 292.4 397.7 288.5 390.6 284.1 379.3 278.4 367.8 277.8 363.6 273.4 349.7 271.6 333.6 271.9 318.2 271.3 316.1Z M725.1 313.7 723.7 314.3 723.1 316.1 722.8 335.1 721.6 337.2 721.6 341.9 720.4 344.0 720.4 347.6 719.5 348.8 718.3 356.5 715.9 361.5 714.5 367.8 707.3 382.0 706.1 386.5 690.4 412.0 683.0 421.5 679.7 427.4 676.2 430.7 675.0 433.1 672.3 435.7 671.4 438.1 663.7 447.0 641.1 480.3 629.3 503.7 627.8 509.6 625.7 513.5 622.1 524.2 622.1 526.0 619.5 531.9 619.8 534.0 613.5 550.9 609.1 566.9 607.9 568.7 605.5 576.7 602.8 581.5 601.7 587.1 599.6 590.4 599.3 592.8 593.6 604.9 593.4 607.6 589.8 615.6 586.8 620.1 580.0 634.0 578.2 635.8 570.8 648.9 561.0 663.4 555.4 670.2 553.9 673.2 551.2 675.9 550.0 678.2 546.2 681.8 543.2 687.1 543.8 688.0 549.7 686.9 558.0 683.6 565.7 683.3 572.9 680.6 580.9 678.8 606.7 678.8 634.3 683.3 655.4 683.9 680.9 677.4 692.5 671.4 695.2 667.6 690.4 666.1 675.6 666.1 673.5 664.9 668.4 664.9 666.4 663.7 660.7 663.7 648.9 660.1 629.3 656.6 607.3 656.6 606.4 655.4 607.9 654.5 608.8 651.5 615.3 648.3 628.4 644.7 644.1 642.9 661.0 642.0 668.7 642.3 699.0 638.8 705.3 636.1 709.1 635.5 720.1 631.0 724.0 628.1 734.9 621.8 741.5 613.8 747.1 608.8 754.8 598.1 756.6 593.6 755.7 592.5 750.7 593.6 743.2 597.2 736.7 598.4 731.4 600.8 727.8 600.8 725.4 602.0 713.9 603.1 711.5 604.3 699.3 604.3 696.1 605.5 687.1 605.8 684.2 606.7 674.1 606.7 672.0 607.9 667.0 607.9 664.9 609.1 659.8 609.1 657.5 610.3 653.9 610.3 651.5 611.5 643.2 612.3 635.5 615.6 632.5 615.0 632.5 613.2 634.0 611.5 641.4 608.5 644.7 605.5 662.8 598.4 670.5 596.6 674.4 594.8 681.5 593.6 692.2 590.1 707.0 586.8 713.3 584.4 719.2 583.6 736.7 575.5 745.0 569.0 751.6 565.4 757.2 558.3 768.2 547.9 777.4 531.6 781.2 520.9 781.8 515.0 785.4 501.9 784.8 497.8 783.6 496.3 782.4 496.6 777.1 501.9 775.0 502.8 769.1 509.1 761.9 513.5 755.1 519.1 743.8 526.9 729.9 534.9 698.7 550.0 695.5 550.9 686.6 555.4 684.2 555.7 669.0 562.5 665.8 563.1 663.7 560.7 666.7 557.4 682.1 547.3 688.6 544.4 691.9 541.7 696.6 539.6 701.4 535.5 708.2 531.9 713.6 527.5 720.1 523.6 727.5 516.5 731.4 514.1 736.1 509.6 754.8 488.6 760.8 478.2 764.6 473.4 768.8 459.5 772.6 452.1 774.4 445.5 776.8 421.8 776.5 410.2 771.7 390.9 770.6 388.8 769.1 388.2 763.4 400.7 762.2 405.2 759.9 409.0 758.7 413.2 753.6 423.3 744.1 439.0 737.6 446.4 736.7 448.8 724.5 461.9 724.0 463.6 720.7 466.0 719.5 468.4 705.8 482.0 699.9 486.5 691.3 495.1 688.9 496.3 680.9 504.3 672.6 509.9 670.2 512.9 668.7 512.6 668.7 511.7 671.7 508.8 671.7 504.0 674.1 500.1 682.7 489.8 691.3 481.2 698.4 471.4 703.8 466.3 707.0 460.1 716.2 449.7 717.4 446.4 728.1 429.5 730.8 422.1 734.3 416.4 735.8 412.6 741.5 388.8 742.1 373.4 741.5 352.3 740.6 347.3 734.3 329.5 727.2 315.5Z M656.9 567.2 654.5 569.6 653.0 569.0 653.0 567.5 655.1 566.0Z M880.4 296.2 879.2 295.9 870.9 300.1 869.4 301.6 874.7 312.6 874.7 314.6 873.3 316.7 837.9 333.6 833.8 335.1 830.8 335.1 832.0 341.1 836.2 350.3 837.9 350.5 841.2 349.1 847.1 344.6 852.5 342.5 861.1 337.2 870.0 333.6 878.3 328.6 880.4 328.9 883.1 331.6 884.2 335.1 887.8 341.3 892.3 340.5 897.3 336.9 897.3 335.1 894.3 327.7 882.2 302.5Z M138.6 289.7 127.3 293.6 125.3 295.6 123.5 296.2 115.8 303.7 111.6 311.7 111.6 313.4 110.4 315.5 110.4 320.9 109.2 323.2 109.2 326.5 110.7 329.5 110.4 333.0 113.1 339.9 115.5 343.4 122.3 350.3 135.6 356.5 149.0 357.1 153.5 355.9 158.8 352.9 163.0 349.7 171.3 341.1 174.2 332.4 175.4 324.4 174.8 318.5 171.9 309.0 164.4 300.1 160.9 297.1 151.7 292.4 147.2 290.9 144.6 290.9 142.5 289.7Z M131.8 305.4 139.5 303.9 146.0 304.8 149.9 306.3 158.2 312.3 162.1 317.6 163.6 320.9 163.6 330.4 159.7 337.2 152.9 342.5 147.8 344.0 141.6 344.0 135.6 341.9 128.8 337.8 123.2 331.0 121.1 322.4 122.3 314.3 125.9 309.9Z M285.8 277.2 284.1 281.7 285.0 283.5 290.9 285.2 295.3 287.9 301.3 290.0 310.5 296.2 315.5 301.3 322.9 312.6 323.8 316.1 329.8 327.7 332.4 336.0 335.7 341.6 336.0 344.0 340.5 353.5 341.9 358.6 344.3 362.4 346.4 369.5 355.9 390.0 356.2 392.7 359.5 399.2 362.1 407.2 368.7 420.9 369.0 423.3 371.3 427.4 374.9 437.2 377.3 441.1 377.6 443.5 383.2 456.2 383.5 458.3 387.9 466.9 394.2 483.2 396.3 486.5 396.6 489.2 399.8 494.8 400.1 497.2 403.4 503.4 403.7 505.8 406.9 511.7 407.2 514.1 410.5 520.0 410.8 522.4 416.4 534.3 416.4 536.1 420.0 542.3 421.2 546.7 423.9 551.5 429.8 566.9 433.1 573.5 433.4 575.5 436.6 581.8 436.9 584.1 441.4 593.6 441.7 596.0 444.9 601.7 445.2 604.0 449.4 612.3 454.4 626.3 468.7 657.8 469.9 661.9 472.2 665.8 482.3 691.0 484.1 691.9 490.9 692.5 501.9 692.2 503.1 691.6 505.8 687.1 513.5 668.2 516.8 662.2 520.0 653.0 525.7 642.3 527.2 637.0 533.7 625.1 537.0 612.3 539.9 607.6 545.0 596.3 546.2 591.3 549.7 585.0 553.9 571.7 557.7 563.7 559.8 556.8 564.0 549.4 565.7 542.6 573.2 527.5 574.7 521.5 579.1 512.3 583.6 498.4 586.8 493.0 593.4 475.8 596.6 470.8 599.3 461.6 611.2 434.8 616.5 419.1 620.7 412.9 622.4 405.5 627.5 394.5 630.8 384.4 634.6 377.3 635.8 373.1 638.5 368.7 640.8 361.5 644.7 354.1 646.8 346.1 654.8 326.5 658.7 320.6 659.8 315.5 664.6 309.0 667.0 304.2 675.3 295.3 696.6 284.4 698.1 282.9 697.2 278.1 695.5 276.6 593.1 276.9 591.6 277.8 591.3 281.7 594.5 284.1 598.1 284.1 608.8 288.2 612.3 290.6 616.8 295.0 619.5 301.0 619.8 312.3 618.6 314.0 618.6 316.7 614.7 327.7 612.3 332.1 612.3 333.9 603.1 354.4 602.8 357.1 600.8 360.6 598.4 368.4 596.0 372.2 596.0 374.3 593.6 378.5 591.3 385.9 588.9 389.7 588.6 392.1 586.5 396.0 581.5 410.5 579.4 413.8 575.5 425.9 569.9 437.2 569.6 439.6 558.0 467.5 554.2 479.4 550.9 485.3 545.9 500.4 543.8 504.0 543.5 506.4 541.4 509.9 541.1 512.3 539.0 516.2 534.0 530.1 531.9 533.7 531.6 536.1 528.3 543.5 528.3 545.6 526.0 549.4 523.3 557.7 521.2 561.0 520.9 563.4 518.8 566.9 516.2 575.5 513.8 579.4 513.8 580.9 508.5 592.5 506.4 593.6 504.6 592.2 502.5 588.6 499.9 580.9 497.5 576.4 496.6 572.0 484.7 545.6 472.2 512.3 469.6 507.6 467.8 501.3 464.5 495.4 464.2 493.3 459.8 483.5 456.8 472.5 453.0 465.4 445.5 447.3 443.5 439.6 438.7 427.1 432.5 413.5 429.8 404.0 421.8 386.2 420.6 381.4 415.9 369.8 409.9 357.4 398.6 325.3 396.6 322.4 393.6 315.5 392.1 306.0 392.4 301.0 394.2 297.4 397.2 293.9 405.5 289.1 407.8 286.4 412.0 284.7 416.7 284.7 421.5 283.2 423.0 281.1 422.4 277.5 420.9 276.6 291.5 276.6Z M855.4 260.0 854.0 259.4 852.8 260.0 850.7 262.4 836.7 271.3 835.6 272.8 827.8 276.9 826.1 278.7 812.7 287.0 807.1 289.7 803.8 290.3 805.9 295.9 808.0 298.6 811.2 305.4 819.2 317.9 821.9 320.9 823.1 321.2 826.4 319.4 829.3 316.4 828.7 313.4 821.6 303.1 821.3 300.1 821.9 298.6 832.9 289.1 840.0 284.7 854.0 273.4 860.5 269.5 860.8 267.7 859.3 264.8Z M163.0 235.4 157.9 238.9 156.7 241.6 149.0 250.5 148.1 252.9 141.6 260.3 138.3 265.4 138.0 267.1 152.3 274.9 155.2 277.5 162.7 282.0 167.7 286.4 173.3 289.7 176.3 292.7 180.2 295.0 183.4 298.6 184.0 301.6 185.5 302.2 190.0 298.0 192.6 294.2 195.3 287.9 191.5 287.0 185.2 283.2 180.2 278.1 180.2 275.5 183.4 273.1 189.1 272.8 191.7 271.9 206.6 272.2 208.4 271.3 213.4 266.3 215.2 261.2 214.3 260.3 202.4 260.3 187.3 259.1 186.1 258.2 185.8 256.5 186.7 249.3 185.2 244.3 180.2 238.9 172.8 235.1 166.8 234.8Z M165.6 249.6 169.2 249.9 171.6 251.1 175.4 256.8 175.4 263.0 170.7 271.0 161.8 266.5 154.9 259.7 155.5 257.0 159.1 252.9Z M809.1 202.4 807.4 203.0 806.8 205.1 799.1 212.8 796.7 214.0 787.8 222.0 785.7 222.9 780.6 228.0 775.6 234.8 772.9 241.9 772.9 249.0 776.5 257.9 782.7 264.8 786.3 267.4 796.4 270.7 802.9 270.7 814.2 266.8 823.1 258.8 827.2 254.1 842.4 242.5 841.8 240.4 837.0 233.3 833.5 231.2 831.7 233.9 820.7 244.9 814.8 249.3 810.9 253.5 803.5 257.6 798.2 258.5 792.2 256.2 788.4 252.9 786.0 248.7 785.7 246.1 786.3 243.1 788.4 239.8 796.7 230.9 804.1 225.3 809.7 222.6 818.9 214.3 818.6 212.5 814.8 206.9Z M783.6 175.1 774.4 171.0 768.8 171.0 767.0 172.2 764.3 172.2 759.0 174.8 755.1 180.5 753.9 184.0 753.9 187.3 754.8 188.5 754.8 192.3 759.6 203.3 760.8 207.8 760.8 211.3 759.9 213.1 756.0 216.1 751.6 216.4 749.5 215.5 743.0 209.9 738.8 201.8 738.8 200.7 737.3 200.1 734.3 201.8 730.2 206.6 730.2 208.1 734.9 216.1 741.8 222.9 749.8 227.1 755.4 228.3 765.5 227.1 768.8 225.6 773.5 218.8 774.4 209.3 772.3 202.7 767.6 192.3 768.2 187.9 773.2 182.8 774.4 182.2 776.8 182.5 780.9 186.4 784.5 194.1 789.3 191.7 792.2 187.9 791.9 185.5 789.3 180.5Z M224.7 165.3 221.7 165.9 215.8 171.6 212.2 176.3 215.8 182.8 222.0 201.5 224.4 205.4 225.3 209.3 224.7 211.0 222.9 211.3 210.2 206.6 192.9 198.6 190.9 198.6 188.2 200.4 180.5 208.7 180.5 209.9 187.3 215.5 192.9 221.4 194.1 223.8 199.8 229.1 203.0 233.9 209.6 240.4 219.9 255.0 223.2 251.7 225.9 250.5 228.9 247.6 229.7 245.2 214.6 230.3 211.0 225.0 211.0 222.0 213.7 221.1 220.8 223.8 233.9 230.3 237.5 233.0 239.5 232.1 240.1 225.9 238.6 221.7 236.9 219.1 235.1 212.5 228.3 196.8 228.3 191.5 230.6 191.5 233.9 193.5 244.3 203.9 247.3 205.4 258.5 217.0 265.1 212.8 268.9 208.1 268.9 207.2 259.7 200.9 252.6 193.5 247.3 189.4 241.3 182.5 236.9 179.3 228.6 168.9Z M464.5 160.3 461.9 161.5 455.0 161.5 452.4 162.7 448.2 162.7 446.1 163.8 441.7 163.8 438.4 165.3 434.6 165.0 432.2 166.2 428.9 166.2 426.5 167.4 424.2 167.4 422.1 168.6 419.7 168.6 413.2 171.0 405.8 172.5 401.0 174.5 395.1 175.7 378.7 181.7 374.3 184.0 371.9 184.3 366.0 187.6 361.5 188.8 331.3 204.5 300.1 225.0 296.5 228.9 289.4 233.3 284.4 238.3 282.0 239.5 276.3 245.5 274.3 246.4 253.5 267.1 247.3 274.3 245.8 277.5 242.5 280.2 241.3 282.6 236.9 287.0 235.1 290.3 229.4 296.8 209.0 328.3 193.5 358.0 193.2 360.3 186.4 374.6 186.4 376.7 184.0 380.5 182.8 386.2 180.5 391.2 180.5 393.0 176.6 403.1 176.6 405.2 175.4 406.9 174.5 413.5 173.0 416.1 173.3 418.8 171.9 421.8 172.2 423.9 170.7 426.5 170.7 430.4 169.5 432.5 169.8 436.9 168.3 439.6 168.6 444.0 167.1 446.7 167.4 451.8 166.2 454.1 166.2 459.5 165.0 461.9 165.0 470.5 163.8 474.3 163.8 491.5 163.0 494.2 162.7 507.0 163.6 508.8 163.8 514.1 163.6 526.0 163.8 529.5 165.0 532.2 164.7 540.8 166.2 544.1 167.1 559.5 168.6 562.2 168.3 566.3 169.5 568.4 169.5 572.6 170.7 574.7 170.7 578.5 173.0 584.1 173.0 586.5 174.5 589.5 174.2 591.3 175.4 593.4 175.4 596.6 176.6 598.4 177.8 604.3 183.7 619.5 184.0 621.8 186.1 625.7 190.0 637.0 198.3 655.1 210.2 676.5 227.1 702.0 235.7 711.8 236.6 713.9 240.4 717.7 242.2 720.7 250.5 729.0 251.7 731.4 266.0 745.6 280.5 758.7 290.9 767.0 293.0 767.9 296.2 771.1 303.4 775.6 305.7 778.3 332.1 795.2 361.5 810.0 399.2 824.3 406.6 825.8 412.3 828.1 424.8 830.5 431.9 832.9 443.2 835.0 449.1 835.3 451.2 836.2 458.0 836.4 460.1 837.3 470.5 837.6 472.8 838.5 491.8 839.7 524.2 839.1 564.6 835.3 578.2 831.1 599.3 826.1 623.6 817.8 632.5 813.3 640.2 810.9 645.6 807.4 656.9 802.6 679.1 790.7 688.9 781.5 700.8 775.6 707.0 768.2 715.0 763.4 718.6 759.6 724.8 755.4 730.2 749.2 746.8 734.3 749.2 730.5 761.9 716.5 767.9 707.3 775.0 701.4 776.8 698.4 777.4 695.5 781.8 687.4 787.8 679.7 794.3 667.0 799.3 660.4 803.2 650.0 812.4 633.7 818.6 612.9 822.8 603.4 824.6 592.8 828.4 584.1 829.6 579.7 830.8 568.1 832.6 561.9 835.3 546.5 835.3 537.8 837.3 522.4 837.3 514.7 838.5 505.8 838.2 480.3 836.2 466.3 836.2 461.3 834.1 450.3 834.1 444.9 827.8 416.4 823.4 401.6 823.1 398.3 819.5 389.7 817.5 381.1 815.1 376.7 810.3 363.0 801.4 346.1 800.2 342.5 791.9 327.7 789.0 324.1 780.1 308.7 755.1 276.0 732.9 252.9 714.5 236.6 712.7 236.0 708.5 231.5 684.8 214.0 669.6 204.5 654.2 197.1 641.4 190.0 630.8 185.2 594.8 172.2 592.8 172.2 590.4 171.0 572.0 166.2 562.2 165.0 559.5 163.8 554.5 163.8 551.5 162.7 545.6 162.7 543.2 161.5 539.0 161.5 534.9 160.3 523.0 160.3 519.1 159.1 486.5 159.1 477.0 160.3Z M454.7 174.2 487.7 171.6 535.8 172.8 537.8 173.6 553.6 175.1 561.3 177.2 565.4 177.5 566.9 178.4 575.8 179.6 594.2 185.5 597.2 185.8 601.4 187.9 625.7 196.5 632.5 200.1 639.1 202.4 650.3 208.7 653.9 209.9 659.2 213.7 680.9 226.5 694.3 236.0 698.1 239.8 713.0 251.4 728.1 266.5 731.4 268.3 734.3 272.5 744.7 282.9 746.8 286.1 751.9 290.9 757.5 299.2 760.2 301.6 780.6 333.0 794.9 360.3 797.6 367.5 801.1 373.7 801.4 376.4 803.5 379.9 808.3 394.8 810.6 399.8 811.8 405.8 814.2 411.7 814.2 414.4 816.6 420.6 816.6 423.0 817.8 425.1 817.8 428.6 819.2 431.9 818.9 434.6 820.1 436.6 820.1 440.5 821.3 442.6 821.3 448.2 822.5 450.0 822.5 456.2 824.0 458.9 824.0 467.2 825.2 470.2 824.9 485.0 826.1 491.5 826.1 509.3 824.9 512.3 825.2 526.3 824.0 529.8 824.3 539.3 822.5 542.6 822.5 548.2 821.3 550.6 821.6 555.1 820.4 557.4 820.4 561.6 818.9 564.6 819.2 567.2 818.0 569.3 817.8 572.9 816.6 574.7 816.9 577.9 815.7 580.3 815.7 583.0 814.5 584.7 813.3 591.3 810.9 596.6 805.0 615.6 802.6 619.2 801.1 624.8 798.8 628.7 796.4 635.5 780.9 665.5 763.7 691.0 762.8 693.4 751.6 706.7 750.1 709.4 744.1 715.3 742.7 718.0 714.8 745.9 711.8 747.7 707.0 752.4 705.0 753.3 695.8 761.7 667.9 780.9 651.2 790.4 631.9 800.2 627.5 801.4 620.7 805.0 604.9 810.9 599.3 812.1 581.5 818.0 579.1 818.0 577.0 819.2 569.0 820.4 566.6 821.6 562.2 821.6 560.1 822.8 556.0 822.8 553.6 824.0 548.5 824.0 546.2 825.2 539.0 825.2 536.7 826.4 528.0 826.4 525.1 827.5 481.4 827.5 477.9 826.4 468.1 826.4 463.3 825.2 456.2 825.2 453.8 824.0 449.4 824.0 447.3 822.8 437.2 821.6 434.8 820.4 431.6 820.4 407.8 813.3 405.5 813.3 392.1 808.5 390.3 808.5 377.3 802.6 373.7 801.7 339.6 785.4 321.5 773.2 313.4 768.8 289.1 750.1 276.9 737.9 273.4 735.5 258.8 720.4 245.5 705.0 234.5 690.7 231.8 685.7 229.1 682.7 218.8 666.4 212.5 655.4 209.6 648.0 203.6 637.0 192.9 609.4 189.4 594.8 185.8 585.0 185.8 582.7 183.4 577.0 183.1 572.9 180.8 562.2 179.6 559.8 178.4 552.1 175.4 518.8 175.4 481.7 176.6 473.4 177.2 458.3 178.4 455.9 179.6 441.7 182.8 433.4 184.6 419.7 187.6 412.3 189.4 402.5 193.8 390.9 194.1 388.5 203.6 366.6 207.8 359.5 209.6 353.2 211.3 350.8 215.8 340.8 233.6 312.0 243.1 301.0 247.6 293.0 257.3 282.6 260.6 280.2 264.2 273.7 292.4 247.0 298.6 242.8 308.4 233.6 315.8 230.3 333.3 217.3 339.3 214.6 353.8 206.0 379.0 194.1 409.6 184.3 412.9 184.0 422.7 180.2 431.3 179.3 440.2 176.6 452.4 175.1Z M271.9 131.8 261.2 138.9 261.2 139.8 264.2 142.8 265.7 147.2 265.7 150.8 268.3 156.7 268.3 160.9 269.5 163.0 269.5 165.9 270.7 168.0 270.7 170.7 271.9 172.5 271.9 175.7 273.1 177.5 273.1 180.8 274.3 182.8 274.0 186.1 275.5 189.4 275.5 191.7 276.9 193.8 276.9 199.2 277.5 200.1 279.0 200.4 288.5 195.6 285.5 186.7 285.2 181.7 286.4 179.3 289.7 176.0 298.0 171.6 302.5 171.0 306.6 173.0 311.4 179.0 312.9 179.3 321.5 175.4 325.0 172.2 326.2 169.8 316.1 164.4 313.1 161.8 307.5 158.5 293.0 147.5 282.9 141.0 275.5 134.8 273.7 132.1Z M280.8 154.1 288.2 158.8 291.2 162.1 291.2 163.0 287.3 166.8 282.9 168.6 281.4 168.3 279.6 166.2 277.8 160.3 278.1 157.3Z M708.8 122.0 707.9 122.6 706.1 127.9 700.2 139.5 694.9 147.2 692.8 152.0 691.3 153.5 682.7 168.0 678.8 171.9 678.2 174.2 680.3 176.9 683.3 179.0 688.3 181.1 689.8 180.8 694.3 170.7 696.9 167.1 699.0 161.8 704.7 153.5 706.7 152.6 707.9 152.9 710.0 156.1 710.0 168.6 710.9 171.0 711.5 193.5 713.0 196.5 715.3 198.9 719.8 200.9 723.4 198.3 725.4 193.2 732.0 183.1 740.0 172.2 743.0 169.2 748.3 159.7 753.6 154.3 756.3 150.2 752.7 146.6 744.7 141.9 744.1 142.2 743.0 146.6 741.5 148.4 740.3 152.0 736.4 157.0 727.2 172.5 725.7 173.9 724.3 173.9 722.8 170.1 722.5 159.7 721.0 148.7 721.0 139.5 719.5 128.2 717.1 125.0Z M647.4 95.9 645.3 96.2 634.9 101.5 628.1 108.6 623.3 118.7 623.3 121.7 622.1 123.5 621.8 135.4 623.0 137.4 623.3 141.3 626.9 148.1 633.7 155.2 644.1 160.6 654.8 162.1 659.8 161.2 671.7 156.4 675.3 153.2 681.5 144.6 683.3 140.7 684.2 134.2 685.4 130.9 685.7 120.2 684.5 115.8 681.5 111.0 677.4 106.3 672.0 101.8 666.1 98.5 659.2 96.2Z M660.4 108.0 664.3 109.5 668.7 113.1 672.0 119.0 672.0 120.8 673.2 122.9 673.2 129.1 672.0 131.2 671.7 134.5 669.0 139.8 664.9 144.9 658.4 149.3 654.2 150.8 649.7 150.8 642.9 148.1 637.3 142.2 635.5 137.4 635.5 124.4 641.1 115.5 645.9 110.7 652.1 108.3Z M342.2 95.9 336.9 97.4 314.6 108.0 313.1 108.0 299.5 114.6 298.3 115.8 299.2 119.6 303.4 124.7 310.2 121.7 313.4 119.0 317.0 117.5 318.5 117.8 320.9 120.2 325.0 131.2 331.0 143.1 331.3 145.7 335.7 154.1 336.0 156.4 338.4 161.8 338.4 163.6 339.3 164.1 348.2 160.6 351.7 157.3 344.9 144.9 344.6 142.2 337.8 128.2 333.3 116.4 333.0 113.1 335.7 110.1 341.6 108.3 345.8 105.7 344.6 99.7Z M371.9 84.6 360.6 88.2 359.2 89.0 358.9 91.1 360.3 92.9 362.1 97.7 362.1 100.6 364.2 105.4 364.2 108.3 365.4 110.1 366.9 116.9 368.1 118.7 369.0 126.2 371.6 133.0 371.6 134.8 372.8 136.5 374.0 144.3 375.2 145.7 375.8 149.3 377.6 149.6 381.1 149.0 387.7 146.3 388.2 143.7 385.6 133.6 381.4 122.0 375.8 99.1 373.7 85.5Z M588.3 77.2 579.7 81.0 577.0 83.7 575.2 84.3 567.5 94.4 565.2 100.3 565.2 104.2 564.0 106.3 563.7 114.9 564.9 117.2 564.9 121.4 567.5 126.7 574.1 134.5 582.7 139.2 593.1 141.6 605.8 141.6 607.3 140.4 608.5 136.5 607.0 130.6 604.9 130.0 600.2 131.8 591.0 130.6 586.5 128.8 580.9 123.8 578.5 119.3 577.6 114.3 577.9 105.4 579.1 101.8 581.8 98.2 588.6 92.0 593.6 89.3 597.8 88.8 604.9 89.3 612.1 93.2 615.6 97.4 616.8 97.7 620.7 92.3 621.0 87.0 613.5 81.3 607.0 78.4 602.8 77.2Z M424.8 72.7 415.3 74.8 408.4 78.7 402.8 83.4 402.2 85.2 398.9 88.5 395.4 95.9 394.2 107.2 395.4 109.5 395.4 113.7 397.4 120.2 404.0 129.4 408.4 133.0 414.1 135.6 418.2 136.8 428.3 137.1 433.1 136.2 439.9 133.3 447.9 128.2 454.4 121.1 457.7 111.3 457.7 105.7 456.2 94.7 452.1 85.5 444.3 77.8 435.7 73.6 429.2 73.6Z M429.2 83.7 434.8 86.1 441.1 92.3 444.0 98.5 444.3 101.8 445.2 103.3 445.2 108.3 444.0 110.4 444.0 113.1 441.4 118.4 436.9 122.9 428.0 127.0 422.7 127.0 415.3 123.5 409.9 117.2 407.5 112.5 406.9 102.4 407.8 98.0 409.3 95.3 417.3 86.7 422.4 84.3Z M526.6 66.5 522.4 65.3 514.4 65.6 513.2 66.2 513.8 71.2 515.0 73.9 515.6 95.3 515.0 100.3 512.9 103.3 508.8 100.3 495.4 82.2 482.3 67.4 480.6 66.5 472.8 66.5 470.5 67.4 470.2 71.8 471.4 73.9 471.1 125.3 469.6 127.3 469.9 129.1 471.7 129.7 478.5 129.4 482.3 128.2 482.9 127.0 481.4 121.1 481.7 111.3 480.9 97.1 481.4 95.0 484.7 92.3 491.2 98.2 492.7 100.9 497.5 105.7 498.7 108.0 505.2 114.6 509.9 121.7 515.3 127.0 521.2 127.9 524.8 126.7 525.4 124.1 525.1 82.2 527.2 68.3Z M469.6 9.5 467.2 10.7 456.5 10.7 452.7 11.9 444.6 11.9 442.0 13.1 434.6 13.1 431.3 14.2 425.6 14.2 423.9 15.4 418.5 15.4 416.7 16.6 412.0 16.6 409.6 17.8 406.1 17.8 404.0 19.0 400.4 19.0 397.7 20.2 393.9 20.2 382.3 23.7 379.6 23.7 377.6 24.9 375.5 24.9 369.2 27.3 362.7 28.5 357.4 30.9 351.1 32.1 333.3 38.0 328.9 40.4 320.6 42.7 288.8 57.0 267.4 68.0 255.6 75.4 245.2 80.7 219.6 98.0 217.0 100.6 209.9 105.1 207.8 107.5 205.1 108.6 201.5 112.5 199.5 113.4 187.0 124.4 184.6 125.6 176.6 133.9 166.5 142.5 140.4 169.8 137.1 174.5 131.2 180.5 130.3 182.5 126.2 186.4 120.5 194.7 114.3 201.8 90.5 237.5 88.8 241.9 81.0 254.1 78.1 260.9 73.6 267.7 66.2 282.6 64.1 289.1 61.7 293.0 61.4 295.0 52.2 315.2 51.1 320.9 48.7 324.7 48.7 326.5 40.4 349.7 39.2 355.9 36.5 362.4 35.6 369.0 33.2 374.9 33.2 378.5 32.1 380.2 30.9 388.5 29.7 390.3 29.7 393.3 28.2 396.0 28.5 398.6 27.3 401.3 27.3 405.5 26.1 407.5 26.1 412.3 24.6 415.0 24.9 419.7 23.4 422.4 23.4 427.7 22.3 429.8 22.6 436.0 21.4 438.1 21.4 446.7 19.9 450.3 20.5 462.2 18.7 465.7 19.0 490.1 18.1 503.1 19.0 519.7 18.7 533.1 20.2 538.1 19.9 548.8 21.1 552.4 21.1 559.5 22.6 562.8 22.3 569.9 23.4 572.0 23.4 577.6 24.6 579.7 24.6 585.6 26.1 588.3 25.8 591.0 27.0 593.4 27.0 598.1 28.2 600.2 28.5 604.0 29.7 605.8 29.7 609.7 30.9 611.8 30.9 615.3 32.9 621.0 32.9 623.9 34.1 625.7 35.3 633.1 37.7 638.8 38.0 642.3 41.3 650.0 41.3 653.0 49.6 675.3 50.8 680.0 57.9 697.5 60.3 701.7 60.3 703.2 72.1 727.2 72.1 728.4 85.8 753.0 97.7 772.0 113.4 794.9 120.2 802.9 125.0 810.0 130.0 814.8 132.7 818.9 138.0 824.3 141.3 828.7 160.3 848.3 189.1 875.3 213.7 895.5 233.3 908.9 236.0 911.5 264.8 929.7 291.8 944.2 302.2 948.9 324.7 957.6 332.1 961.1 351.4 967.6 382.9 976.6 395.7 978.9 402.8 981.3 411.7 982.5 413.5 983.4 418.8 983.7 421.5 984.9 427.1 985.2 435.4 986.9 442.6 987.2 446.7 988.4 464.5 989.6 468.7 990.5 484.4 991.1 512.9 991.1 536.4 990.2 541.1 989.0 564.6 987.2 566.6 986.3 576.1 985.5 586.2 983.1 603.4 980.7 610.0 978.0 618.9 975.7 638.2 971.8 655.7 965.3 662.2 963.8 671.1 958.7 679.4 956.4 693.7 949.8 699.9 948.4 708.2 943.6 718.0 939.7 723.4 936.2 732.3 932.3 736.4 928.8 747.1 921.9 753.6 918.7 757.5 915.4 772.3 908.0 778.9 901.2 798.2 888.7 805.6 881.0 828.1 862.0 845.4 844.2 849.2 841.5 854.3 834.1 859.6 831.1 861.7 829.0 864.1 823.7 868.2 820.7 870.3 815.4 876.2 810.3 880.4 802.3 888.4 793.1 897.3 779.2 900.3 775.9 903.8 769.4 909.5 763.4 915.7 752.4 918.1 745.0 921.3 740.0 925.5 735.8 927.3 729.0 932.9 718.6 934.7 712.4 943.9 696.1 944.8 690.4 948.6 682.1 951.0 674.1 952.8 671.1 955.2 661.9 957.0 658.9 959.0 648.9 962.6 642.0 965.3 629.6 969.1 621.3 969.1 613.5 972.4 602.0 973.3 593.4 974.5 590.7 974.5 588.0 975.7 584.1 975.7 580.3 977.1 575.5 977.7 562.8 981.6 544.7 980.7 537.8 981.9 501.3 981.0 458.9 978.6 438.7 977.4 435.1 976.6 422.7 975.1 417.0 975.1 414.1 973.9 411.1 972.7 400.1 966.8 373.4 964.4 367.2 961.1 351.1 958.7 345.8 956.1 336.3 954.0 332.1 948.6 315.2 937.1 287.9 933.5 281.4 932.0 276.6 924.0 261.5 920.5 256.8 917.5 250.5 912.1 242.8 905.6 230.6 898.8 221.1 891.7 209.3 881.0 195.0 868.5 180.2 867.9 178.4 860.2 170.4 852.8 161.2 834.1 141.9 814.5 123.8 794.0 107.2 773.8 92.9 768.5 89.9 765.5 87.3 745.6 75.1 730.8 67.4 728.7 65.6 726.3 65.0 706.7 54.6 695.8 49.9 694.3 49.9 687.7 46.3 648.9 32.1 642.9 30.9 633.4 27.3 630.5 27.3 620.4 23.7 616.8 23.7 613.8 22.6 606.7 21.4 603.4 19.9 600.8 19.9 593.1 17.8 588.3 17.8 586.2 16.6 582.7 16.6 580.6 15.4 576.7 15.4 574.4 14.2 558.9 13.1 556.0 11.9 547.0 11.9 545.0 11.0 531.6 10.7 524.5 9.5 498.7 8.9Z M453.8 31.8 487.1 30.0 527.2 30.3 536.4 31.5 545.0 31.5 547.3 32.4 555.4 32.7 560.7 34.1 564.3 34.1 573.8 36.2 592.5 38.6 599.6 41.0 607.9 42.1 615.3 44.5 626.0 46.6 635.5 50.2 653.0 55.2 666.7 60.8 671.4 62.0 676.2 64.7 692.8 71.5 720.4 85.2 726.3 89.0 735.5 93.5 740.9 97.4 747.7 100.6 773.8 118.4 795.2 135.1 815.4 152.9 840.3 177.8 848.0 186.7 849.2 189.1 854.9 194.7 864.6 208.4 867.6 211.0 875.0 220.8 895.8 252.6 908.9 275.7 930.5 324.1 931.7 329.2 936.5 340.8 938.9 349.7 941.2 355.3 942.4 361.2 944.8 367.2 944.8 369.5 947.2 375.2 948.4 382.6 949.5 384.7 949.5 386.8 951.9 393.9 951.9 396.9 953.1 398.9 953.1 402.8 954.3 404.9 954.3 409.0 955.5 411.1 955.5 415.6 956.7 417.6 957.0 422.1 957.9 423.9 957.9 431.0 959.0 433.4 959.0 438.4 960.5 441.7 960.2 449.1 961.4 453.0 961.4 463.6 962.6 466.6 962.9 520.6 961.4 528.3 961.7 539.0 960.2 542.3 960.2 552.7 959.0 555.1 959.0 563.4 957.9 565.7 958.1 571.1 957.0 574.9 957.0 578.5 955.5 581.2 954.3 591.9 953.1 594.2 953.4 597.8 952.2 599.9 952.2 603.1 951.0 604.9 950.7 608.2 949.5 610.3 949.5 612.9 948.4 615.0 948.4 618.3 947.2 620.7 947.2 622.7 943.6 632.8 942.4 640.8 940.0 645.6 938.9 651.5 936.8 656.0 931.7 672.3 922.5 692.5 920.2 699.3 911.8 715.3 911.2 718.3 908.0 722.5 899.7 739.1 897.6 741.5 896.1 745.0 894.0 747.4 885.7 761.7 883.3 764.0 875.6 776.5 873.0 779.2 868.8 785.7 865.8 788.4 861.1 795.8 846.8 812.4 845.1 815.4 833.5 826.7 832.0 829.3 817.5 843.9 810.6 849.5 804.1 856.3 800.8 858.1 792.5 866.4 784.8 871.8 782.1 874.4 780.1 875.3 771.7 882.5 758.1 891.4 755.7 893.7 722.8 913.6 700.5 924.9 694.3 927.3 690.7 929.7 676.8 935.6 674.7 935.9 668.7 939.2 666.4 939.4 659.2 942.7 656.9 943.0 642.3 948.6 636.4 949.8 623.0 954.6 616.8 955.8 614.1 957.3 597.8 960.5 596.0 961.7 591.9 961.7 589.5 962.9 585.6 962.9 583.0 964.1 579.7 964.1 577.3 965.3 572.6 965.3 570.2 966.5 554.8 967.6 552.4 968.8 545.3 968.8 542.6 970.0 532.8 970.0 528.3 971.2 503.7 971.8 500.4 971.2 469.6 970.9 466.9 970.0 456.2 970.0 453.0 968.8 445.2 968.8 443.2 967.6 437.5 967.6 435.1 966.5 430.1 966.5 422.1 964.1 417.3 964.1 414.7 962.9 411.1 962.9 403.1 960.5 400.1 960.5 398.0 959.3 389.4 958.1 383.8 955.8 380.8 955.5 375.5 953.4 373.1 953.4 367.8 951.0 353.5 947.2 333.0 940.0 316.4 932.9 291.2 920.5 288.8 919.9 282.6 915.7 264.8 906.5 228.3 881.9 222.6 876.8 212.5 869.7 202.7 860.8 190.3 851.0 169.8 831.7 155.5 816.9 141.9 800.5 133.3 788.7 129.7 785.4 125.6 778.6 119.0 770.9 116.9 766.4 105.4 748.9 101.8 741.2 98.2 736.1 84.0 708.2 82.2 703.2 78.7 697.2 61.7 655.1 60.0 646.8 51.4 619.2 50.2 610.9 46.6 599.3 45.4 588.0 43.0 578.2 41.9 565.7 41.0 562.8 41.3 554.5 38.6 539.0 36.8 508.2 37.4 469.0 39.8 451.2 39.8 444.9 40.7 442.3 41.0 436.0 42.1 432.5 42.4 424.8 44.5 415.9 45.7 404.9 46.9 401.9 46.9 399.2 48.1 396.6 48.1 393.9 50.5 386.2 51.6 378.7 54.0 372.5 55.5 365.1 59.4 355.6 61.1 347.3 69.5 323.8 81.6 295.0 85.5 287.3 89.0 282.6 91.1 275.2 99.4 261.8 103.6 253.2 110.1 246.4 112.2 240.4 118.4 230.3 127.0 221.1 128.5 217.6 139.8 201.5 150.5 188.8 178.1 159.4 209.3 131.5 214.0 128.5 227.4 117.8 234.5 113.7 247.6 103.9 275.7 86.7 315.8 67.4 330.1 61.4 354.1 53.1 361.8 51.6 391.5 42.7 395.4 42.4 408.7 38.9 419.7 37.4 421.5 36.5 433.4 35.6 437.5 34.1 441.1 34.1 445.8 32.7 450.6 32.7Z"/></svg><span class="vword"><b>V FORMATION</b><small>CONSULTING</small></span></a><span class="vrep">Represented by {e(agency or "V Formation Consulting")}</span></div>
  <div class="idrow">{photo}<div class="idtext">
    <h1>{e(data["name"])}</h1>
    <p class="headline">{e(data.get("headline"))}</p>
    <p class="where">{e(data.get("location"))} · {e(data.get("formats") or "Keynotes, workshops and corporate programs")}</p>
    {f'<div class="tags">{"".join(f"<span class=tag>#{e(t)}</span>" for t in tags)}</div>' if tags else ""}
  </div></div>
  {f'<div class="chips">{"".join(f"<span class=chip>{e(t)}</span>" for t in data.get("topics", []))}</div>' if data.get("topics") else ""}
  <div class="cta"><a class="btn primary" href="#book">{e(data.get("ctaLabel") or ("Book " + first + " as your next speaker"))}</a>{f'<a class="btn secondary" href="{e(sched)}" target="_blank" rel="noopener">Schedule a consult</a>' if sched else f'<a class="btn secondary" href="#book">Request a consult</a>'}<a class="btn secondary" href="{e(pdf_name)}" target="_blank" rel="noopener" download data-pdf>Download PDF</a></div>
</div></header>

<main>
{BANDS}
<div class="band dark book-band" id="book"><div class="wrap">
  <div class="book-h"><div class="sec-h"><h2>Book {e(first)}</h2></div><p class="muted no-print">Booking is handled by {e(agency or "V Formation Consulting")}. Reach the agent directly, or send the details below and we'll reply with availability, format and fees.</p><p class="muted print-only">Booking is handled by {e(agency or "V Formation Consulting")}. Contact the agent for availability, format and fees.</p></div>
  <div style="display:flex;flex-direction:column;gap:10px">{"".join(contact_rows)}</div>
  <div class="cta no-print">{f'<a class="btn gold" href="{e(sched)}" target="_blank" rel="noopener">Schedule a 15-minute consult</a>' if sched else ""}<a class="btn gold" href="mailto:{e(email)}?subject={e(subject_q)}">Email {e(agent or "the agent")}</a><a class="btn" href="{e(pdf_name)}" target="_blank" rel="noopener" download data-pdf>Download the PDF one-sheet</a></div>
  <p class="print-only">To book {e(first)}, call {e(phone)} or email {e(email)}.</p>
  <div class="form-card">
    <h3>Send an inquiry</h3><p class="small muted" style="margin-top:-6px">Fill this in and tap the button. Your email app opens with the inquiry addressed to {e(agent or agency)}, ready to send.</p>
    <form id="inq" class="fgrid" novalidate>
      <label class="f" for="q-name"><span>Your name <span class="star">*</span></span><input id="q-name" class="in" autocomplete="name"></label>
      <label class="f" for="q-org"><span>Organization <span class="star">*</span></span><input id="q-org" class="in" autocomplete="organization"></label>
      <label class="f" for="q-email"><span>Email <span class="star">*</span></span><input id="q-email" class="in" type="email" autocomplete="email"></label>
      <label class="f" for="q-phone">Phone<input id="q-phone" class="in" type="tel" autocomplete="tel"></label>
      <label class="f" for="q-type">Event type<select id="q-type" class="in"><option>Keynote</option><option>Workshop</option><option>Corporate training</option><option>Conference</option><option>Podcast or media</option><option>Other</option></select></label>
      <label class="f" for="q-talk">Talk of interest<select id="q-talk" class="in"><option>Not sure yet</option>{"".join(f"<option>{e(t)}</option>" for t in talk_titles)}</select></label>
      <label class="f" for="q-date">Event date<input id="q-date" class="in" type="date"></label>
      <label class="f" for="q-where">City or virtual<input id="q-where" class="in"></label>
      <label class="f" for="q-size">Audience size<select id="q-size" class="in"><option>Not sure yet</option><option>Under 50</option><option>50–200</option><option>200–500</option><option>500+</option></select></label>
      <label class="f" for="q-budget">Budget range<select id="q-budget" class="in"><option>Prefer to discuss</option><option>Under $10,000</option><option>$10,000–$25,000</option><option>$25,000–$50,000</option><option>$50,000+</option></select></label>
      <label class="f wide" for="q-msg">About your event<textarea id="q-msg" class="in" placeholder="Audience, goals, timing, anything else we should know"></textarea></label>
      <div class="wide"><button class="btn primary" type="submit">Email my inquiry</button></div>
    </form>
    <div id="inq-out" class="out" hidden>
      <p class="small"><b>Your inquiry is ready.</b> If your email app didn't open, tap Open in my email app, or copy it and send it to <span class="sel">{e(email)}</span>{f' or call <span class="sel">{e(phone)}</span>' if phone else ""}. Nothing is sent from this page.</p>
      <pre id="inq-text"></pre>
      <div class="cta"><button class="btn primary" id="inq-copy" type="button">Copy inquiry</button><a class="btn" id="inq-mail" href="#">Open in my email app</a></div>
    </div>
  </div>
</div></div>
{DOCS}{SOURCES}{FEATURE_END}<div class="band light"><div class="wrap"><footer>Profile prepared by {e(agency or "V Formation Consulting")}.</footer></div></div>
</main>
<div id="toast" hidden role="status"></div>
<script>
(() => {{
const AGENT_EMAIL = {json.dumps(email)}, TALENT = {json.dumps(data["name"])};
const $ = s => document.querySelector(s);
function toast(m){{ const t = $("#toast"); t.textContent = m; t.hidden = false; clearTimeout(toast.h); toast.h = setTimeout(() => t.hidden = true, 2800); }}
async function copy(text){{ try {{ await navigator.clipboard.writeText(text); toast("Copied."); }} catch(e){{ toast("Select the text and copy it."); }} }}
document.addEventListener("click", ev => {{ const b = ev.target.closest("[data-copy]"); if (b) copy(b.dataset.copy); }});
const v = id => ($("#" + id).value || "").trim();
$("#inq").addEventListener("submit", ev => {{
  ev.preventDefault();
  if (!v("q-name") || !v("q-org") || !/^\\S+@\\S+\\.\\S+$/.test(v("q-email"))){{ toast("Add your name, organization and a valid email."); return; }}
  const fields = [
    `Name: ${{v("q-name")}}`, `Organization: ${{v("q-org")}}`, `Email: ${{v("q-email")}}`, v("q-phone") && `Phone: ${{v("q-phone")}}`,
    `Event type: ${{v("q-type")}}`, `Talk of interest: ${{v("q-talk")}}`, v("q-date") && `Event date: ${{v("q-date")}}`,
    v("q-where") && `Location: ${{v("q-where")}}`, `Audience size: ${{v("q-size")}}`, `Budget: ${{v("q-budget")}}`
  ].filter(Boolean);
  const text = [`Booking inquiry for ${{TALENT}}`, "", ...fields, ...(v("q-msg") ? ["", v("q-msg")] : [])].join("\\n");
  $("#inq-text").textContent = text;
  $("#inq-mail").href = "mailto:" + AGENT_EMAIL + "?subject=" + encodeURIComponent("Booking inquiry: " + TALENT) + "&body=" + encodeURIComponent(text);
  $("#inq-out").hidden = false;
  try {{ window.location.href = $("#inq-mail").href; }} catch(e) {{}}
  $("#inq-out").scrollIntoView({{behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "nearest"}});
}});
$("#inq-copy").addEventListener("click", () => copy($("#inq-text").textContent));
document.addEventListener("click", async ev => {{
  const a = ev.target.closest("[data-pdf]"); if (!a || !(window.claude && window.claude.use)) return;
  ev.preventDefault();
  try {{
    const dl = await window.claude.use("downloads");
    const blob = await (await fetch(a.getAttribute("href"))).blob();
    if (dl) await dl.save({{filename: a.getAttribute("href"), data: blob}});
    else window.open(a.href, "_blank");
  }} catch(e) {{ if (!e || !["cancelled","declined"].includes(e.code)) toast("The PDF couldn't be saved. Try again."); }}
}});
}})();
</script>
'''
open(out, "w", encoding="utf-8").write(page)
print("wrote", out, len(page))
