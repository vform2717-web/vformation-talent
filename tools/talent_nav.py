"""Adds a bar to the top of every public talent page: "All talent" (back to the roster page) and a menu to jump to any other talent.
Safe to run again: the old bar is replaced. Usage: python3 -I talent_nav.py <site folder>"""
import html, json, os, re, sys

START, END = "<!--vf-nav-->", "<!--/vf-nav-->"
CSS = """<style>
.vf-nav{background:#120720;color:#F1EAF8;font:600 14px/1.2 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;position:sticky;top:0;z-index:40;border-bottom:1px solid #3A2A55}
.vf-nav .vfn-in{background:none;border:0;width:auto;max-width:1100px;margin:0 auto;padding:8px max(16px,env(safe-area-inset-left,0px));display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.vf-nav a{color:#F1EAF8;text-decoration:none}
.vf-nav .vfn-all{display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:0 12px;border-radius:999px;border:1px solid #5B4A78}
.vf-nav .vfn-all:hover{border-color:#E3B94C;color:#E3B94C}
.vf-nav summary:hover,.vf-nav details[open] summary{background:#F0CC6A;color:#1E0B33}
.vf-nav .vfn-sp{flex:1}
.vf-nav details{position:relative}
.vf-nav summary{list-style:none;font:inherit;font-weight:700;cursor:pointer;display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:0 14px;border-radius:999px;background:#E3B94C;color:#1E0B33}
.vf-nav summary::-webkit-details-marker{display:none}
.vf-nav .vfn-menu{position:absolute;right:0;top:calc(100% + 6px);min-width:260px;max-height:70vh;overflow:auto;background:#1B1228;border:1px solid #3A2A55;border-radius:12px;box-shadow:0 14px 34px rgba(0,0,0,.4);padding:6px;display:flex;flex-direction:column}
.vf-nav .vfn-menu a{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;font-weight:500}
.vf-nav .vfn-menu a:hover{background:#2A1B40}
.vf-nav .vfn-menu a[aria-current]{color:#E3B94C;font-weight:700}
.vf-nav .vfn-menu img,.vf-nav .vfn-menu .vfn-ini{width:34px;height:34px;border-radius:50%;object-fit:cover;object-position:center top;flex:none;background:#2A1B40;display:grid;place-items:center;font-size:12px}
@media print{.vf-nav{display:none}}
</style>"""
JS = """<script>(function(){var d=document.querySelector(".vf-nav details");if(!d)return;document.addEventListener("pointerdown",function(e){if(d.open&&!d.contains(e.target))d.open=false});document.addEventListener("keydown",function(e){if(e.key==="Escape")d.open=false})})();</script>"""


def bar(roster, me):
    e = html.escape
    items = []
    for r in roster:
        ph = f'<img src="../{r["slug"]}/photo.jpg" alt="" loading="lazy">' if r.get("photo") else f'<span class="vfn-ini">{e("".join(w[0] for w in r["name"].split()[:2]).upper())}</span>'
        cur = ' aria-current="page"' if r["slug"] == me else ""
        items.append(f'<a href="../{r["slug"]}/"{cur}>{ph}<span>{e(r["name"])}</span></a>')
    return (f'{START}{CSS}<nav class="vf-nav" aria-label="V Formation talent"><div class="vfn-in">'
            f'<a class="vfn-all" href="../">&larr; All talent</a><span class="vfn-sp"></span>'
            f'<details><summary>Browse talent ({len(roster)}) &#9662;</summary><div class="vfn-menu">{"".join(items)}</div></details>'
            f'</div></nav>{JS}{END}')


def run(site):
    roster = json.load(open(os.path.join(site, "api", "talent.json"), encoding="utf-8"))["talent"]
    for r in roster:
        p = os.path.join(site, r["slug"], "index.html")
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        s = re.sub(re.escape(START) + ".*?" + re.escape(END), "", s, flags=re.S)
        i = s.find("<body>")
        if i < 0:
            continue
        i += len("<body>")
        s = s[:i] + "\n" + bar(roster, r["slug"]) + s[i:]
        # the logo at the top of a talent page goes back to the page with all talent
        s = s.replace('<a class="vlogo" href="https://vformationconsulting.com/" target="_blank" rel="noopener" aria-label="V Formation Consulting">',
                      '<a class="vlogo" href="../" aria-label="All V Formation talent">')
        open(p, "w", encoding="utf-8").write(s)
        print("nav added", r["slug"])


if __name__ == "__main__":
    run(sys.argv[1])
