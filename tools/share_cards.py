"""Link-preview images and tags for the public talent site.

Makes a 1200x630 share.jpg for every talent page and one for the roster page,
then points the pages' Open Graph / Twitter tags at them, so a link pasted into
iMessage, WhatsApp, LinkedIn, Slack or Facebook shows a large designed preview.

Usage: python3 -I share_cards.py <site dir> <base url>   (also called by build_site.py)
"""
import glob, hashlib, html, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1200, 630
e = lambda s: html.escape(str(s or ""), quote=True)


def img_size(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


def pick_photo(site, slug):
    """The headshot, unless it is small and a large, roughly square stage photo exists."""
    head = os.path.join(site, slug, "photo.jpg")
    best = head if os.path.isfile(head) else ""
    hw = min(img_size(head)) if best else 0
    if hw < 380:
        for p in sorted(glob.glob(os.path.join(site, slug, "photos", "*.jpg"))):
            w, h = img_size(p)
            if min(w, h) >= 900 and 0.6 <= w / h <= 1.4 and min(w, h) > hw:
                best, hw = p, min(w, h)
    return best


def split_hl(line):
    a, _, b = str(line).partition("|")
    return (a.strip(), b.strip()) if b else ("", a.strip())


FONTS = f"""@font-face{{font-family:Anton;src:url("file://{HERE}/fonts/Anton-Regular.ttf")}}
@font-face{{font-family:DMS;src:url("file://{HERE}/fonts/DMSans.ttf");font-weight:100 1000}}"""

BASE_CSS = FONTS + """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1200px;height:630px;overflow:hidden}
body{background:linear-gradient(150deg,#1E0B33 0%,#2E1150 62%,#3a1663 100%);color:#fff;font-family:DMS,sans-serif;position:relative}
.brand{display:flex;align-items:center;gap:14px}
.brand img{width:58px;height:58px}
.brand b{display:block;font-weight:800;letter-spacing:.16em;font-size:19px;line-height:1}
.brand small{display:block;color:#E3B94C;font-weight:700;letter-spacing:.42em;font-size:11.5px;margin-top:6px}
.cta{display:inline-flex;align-items:center;gap:10px;background:#E3B94C;color:#1E0B33;font-weight:800;font-size:23px;
 padding:0 30px;height:60px;border-radius:999px;box-shadow:0 10px 30px rgba(0,0,0,.35)}
"""

TALENT_CSS = BASE_CSS + """
.ph{position:absolute;left:0;top:0;width:560px;height:630px;overflow:hidden;background:#140724}
.ph img{width:100%;height:100%;object-fit:cover;object-position:center 22%}
.ph:after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(30,11,51,0) 62%,rgba(30,11,51,.85) 92%,#22103a 100%)}
.gold-edge{position:absolute;left:556px;top:0;width:6px;height:630px;background:linear-gradient(#E3B94C,#F4D78A,#E3B94C)}
.side{position:absolute;left:600px;top:0;width:560px;height:630px;display:flex;flex-direction:column;padding:44px 0 42px}
h1{font-family:Anton,sans-serif;font-weight:400;text-transform:uppercase;line-height:.98;letter-spacing:.01em;margin-top:24px;color:#fff}
.hd{font-size:23px;line-height:1.42;color:#e6dcf5;margin-top:14px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.stats{display:flex;gap:14px;margin-top:20px}
.st{flex:1;min-width:0;border:1.5px solid rgba(227,185,76,.45);border-radius:14px;padding:12px 14px;background:rgba(255,255,255,.04)}
.st b{display:block;font-family:Anton,sans-serif;font-weight:400;color:#E3B94C;font-size:30px;line-height:1.05;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.st span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:16px;line-height:1.3;padding-bottom:2px;color:#d9cdea;margin-top:5px}
.foot{margin-top:auto}
"""


def talent_html(r, photo):
    name = r.get("name", "")
    words = name.split()
    longest = max((len(w) for w in words), default=1)
    size = 84 if longest <= 8 else 74 if longest <= 10 else 62
    name_html = "<br>".join(e(w) for w in words[:3]) if len(words) <= 3 else e(name)
    hls = [split_hl(h) for h in (r.get("highlights") or [])][:2]
    stats = "".join(f'<div class="st"><b>{e(a or "★")}</b><span>{e(b)}</span></div>' for a, b in hls if a or b)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{TALENT_CSS}</style></head><body>
<div class="ph">{f'<img src="file://{e(photo)}">' if photo else ''}</div><div class="gold-edge"></div>
<div class="side">
 <div class="brand"><img src="file://{HERE}/../brand/vf-seal-gold.svg"><div><b>V FORMATION</b><small>TALENT</small></div></div>
 <h1 style="font-size:{size}px">{name_html}</h1>
 <p class="hd">{e(r.get("headline"))}</p>
 {f'<div class="stats">{stats}</div>' if stats else ''}
 <div class="foot"><span class="cta">View profile &amp; book &rarr;</span></div>
</div></body></html>"""


ROSTER_CSS = BASE_CSS + """
.top{position:absolute;left:56px;top:44px;right:56px;display:flex;justify-content:space-between;align-items:center}
.tag{font-weight:700;letter-spacing:.14em;font-size:15px;color:#E3B94C;text-transform:uppercase}
h1{position:absolute;left:56px;top:124px;font-family:Anton,sans-serif;font-weight:400;font-size:64px;line-height:1;text-transform:uppercase;letter-spacing:.01em}
h1 em{font-style:normal;color:#E3B94C}
.row{position:absolute;left:56px;right:56px;top:214px;display:flex;gap:18px;justify-content:center}
.p{flex:1;max-width:240px;display:flex;flex-direction:column;align-items:stretch}
.p .im{height:272px;border-radius:18px;overflow:hidden;border:3px solid #E3B94C;background:#140724;box-shadow:0 14px 34px rgba(0,0,0,.4)}
.p img{width:100%;height:100%;object-fit:cover;object-position:center 22%}
.p b{margin-top:12px;font-weight:800;font-size:21px;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bottom{position:absolute;left:56px;right:56px;bottom:40px;display:flex;justify-content:space-between;align-items:center}
.bottom p{font-size:21px;color:#e6dcf5}
.more{display:grid;place-items:center;height:272px;border-radius:18px;border:3px dashed rgba(227,185,76,.6);font-family:Anton,sans-serif;font-size:54px;color:#E3B94C}
"""


def roster_html(people):
    shown = people[:5] if len(people) <= 5 else people[:4]
    img = lambda ph: '<img src="file://' + e(ph) + '">' if ph else ""
    cells = "".join(f'<div class="p"><div class="im">{img(ph)}</div><b>{e(r["name"])}</b></div>' for r, ph in shown)
    if len(people) > len(shown):
        cells += f'<div class="p"><div class="more">+{len(people) - len(shown)}</div><b>more talent</b></div>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{ROSTER_CSS}</style></head><body>
<div class="top"><div class="brand"><img src="file://{HERE}/../brand/vf-seal-gold.svg"><div><b>V FORMATION</b><small>CONSULTING</small></div></div><span class="tag">Speakers &middot; Athletes &middot; Leaders</span></div>
<h1>Our talent <em>roster</em></h1>
<div class="row">{cells}</div>
<div class="bottom"><p>{len(people)} speakers ready to book for your next event</p><span class="cta">See all talent &rarr;</span></div>
</body></html>"""


def render(jobs):
    """jobs: list of (html text, output jpg)."""
    with tempfile.TemporaryDirectory() as tmp:
        spec = []
        for i, (doc, out) in enumerate(jobs):
            p = os.path.join(tmp, f"{i}.html")
            open(p, "w", encoding="utf-8").write(doc)
            spec.append({"html": p, "out": os.path.abspath(out)})
        sp = os.path.join(tmp, "jobs.json")
        json.dump(spec, open(sp, "w"))
        subprocess.run(["node", os.path.join(HERE, "share_shot.js"), sp], check=True)


def set_tags(page_path, url, img_url, img_alt, title, desc):
    page = open(page_path, encoding="utf-8").read()
    page = re.sub(r'\n?<!--vf-share-->.*?<!--/vf-share-->', "", page, flags=re.S)
    page = re.sub(r'\n?<meta (?:property|name)="(?:og:image[^"]*|og:title|og:description|og:url|og:type|og:site_name|twitter:[^"]*)"[^>]*>', "", page)
    tags = (f'<!--vf-share--><meta property="og:type" content="website">\n<meta property="og:site_name" content="V Formation Consulting">\n'
            f'<meta property="og:url" content="{e(url)}">\n<meta property="og:title" content="{e(title)}">\n<meta property="og:description" content="{e(desc)}">\n'
            f'<meta property="og:image" content="{e(img_url)}">\n<meta property="og:image:secure_url" content="{e(img_url)}">\n'
            f'<meta property="og:image:type" content="image/jpeg">\n<meta property="og:image:width" content="{W}">\n<meta property="og:image:height" content="{H}">\n'
            f'<meta property="og:image:alt" content="{e(img_alt)}">\n<meta name="twitter:card" content="summary_large_image">\n'
            f'<meta name="twitter:title" content="{e(title)}">\n<meta name="twitter:description" content="{e(desc)}">\n<meta name="twitter:image" content="{e(img_url)}">\n'
            f'<link rel="image_src" href="{e(img_url)}"><!--/vf-share-->')
    page = re.sub(r"<head>\s*", lambda m: "<head>\n" + tags + "\n", page, count=1)
    open(page_path, "w", encoding="utf-8").write(page)


def short(text, n=150):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0] + "…"


def run(site, base):
    site = os.path.abspath(site)
    roster = json.load(open(os.path.join(site, "api", "talent.json"), encoding="utf-8")).get("talent", [])
    people, jobs = [], []
    for r in roster:
        slug = r["slug"]
        if not os.path.isfile(os.path.join(site, slug, "index.html")):
            continue
        ph = pick_photo(site, slug)
        people.append((r, ph))
        jobs.append((talent_html(r, ph), os.path.join(site, slug, "share.jpg")))
    if people:
        jobs.append((roster_html(people), os.path.join(site, "share.jpg")))
    render(jobs)
    ver = lambda p: hashlib.sha1(open(p, "rb").read()).hexdigest()[:10]
    for r, _ in people:
        slug = r["slug"]
        img = os.path.join(site, slug, "share.jpg")
        set_tags(os.path.join(site, slug, "index.html"), f"{base}{slug}/", f"{base}{slug}/share.jpg?v={ver(img)}",
                 f"{r['name']}, represented by V Formation Consulting",
                 f"{r['name']} | Book through V Formation", short(r.get("headline")))
    if people and os.path.isfile(os.path.join(site, "index.html")):
        names = ", ".join(r["name"] for r, _ in people)
        set_tags(os.path.join(site, "index.html"), base, f"{base}share.jpg?v={ver(os.path.join(site, 'share.jpg'))}",
                 f"V Formation talent: {names}", "V Formation Talent Roster",
                 short(f"Book {names}. Speakers, athletes and leaders represented by V Formation Consulting.", 190))
    edit_pages(site, base, people, ver)
    print("share images:", len(jobs))


def edit_pages(site, base, people, ver):
    """<slug>/edit/: a link with the talent's preview that opens their own ID card (only invited people get in)."""
    try:
        links = json.load(open(os.path.join(site, "site.json"), encoding="utf-8")).get("editLinks", {})
    except Exception:
        links = {}
    for r, _ in people:
        slug, to = r["slug"], links.get(r["slug"], "")
        if not re.match(r"^https://claude\.ai/artifact/[A-Za-z0-9_-]+$", to or ""):
            continue
        first = r["name"].split()[0]
        img = f"{base}{slug}/share.jpg?v={ver(os.path.join(site, slug, 'share.jpg'))}"
        d = os.path.join(site, slug, "edit")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "index.html")
        open(p, "w", encoding="utf-8").write(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>{e(r['name'])} | Update your V Formation profile</title>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#1E0B33;color:#fff;font:17px -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;text-align:center;padding:24px}}a{{color:#1E0B33;background:#E3B94C;font-weight:800;text-decoration:none;padding:14px 26px;border-radius:999px;display:inline-block;margin-top:18px}}</style>
<script>location.replace({json.dumps(to)});</script></head><body><div><p>Opening {e(first)}'s V Formation ID card&hellip;</p><a href="{e(to)}">Open my ID card</a></div></body></html>""")
        set_tags(p, f"{base}{slug}/edit/", img, f"{r['name']}, represented by V Formation Consulting",
                 f"{r['name']} | Update your V Formation profile",
                 f"{first}, tap to open your Talent ID Card and make updates. Only you can edit it.")


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
