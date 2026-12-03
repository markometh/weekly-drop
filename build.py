#!/usr/bin/env python3
"""The Weekly Drop — static site + teaser email builder.

  python3 build.py                       rebuild the site from data/*.json
  python3 build.py --email NN OUT.html   also write the image-free teaser mail for issue NN

One JSON file per issue in data/ (shape: docs/example-issue.json). Newest = highest "order".
Builds: issues/<id>.html, index.html (newest issue), archive.html, search.html, search.json.
Item fields: brand, name, cw, price, date, where, why, url, img, status?, cat?, label? (Top 3).
"""
import json, glob, os, sys, html

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://markometh.github.io/weekly-drop/"
E = html.escape
F = "font-family:'Helvetica Neue',Helvetica,Arial,sans-serif;"


def load():
    issues = [json.load(open(p, encoding="utf-8")) for p in glob.glob(os.path.join(ROOT, "data", "*.json"))]
    return sorted(issues, key=lambda i: i["order"], reverse=True)


def area_items(a):
    out = []
    for b in a.get("brands", []):
        out += b["items"]
    for p in a.get("parts", []):
        for b in p.get("brands", []):
            out += b["items"]
    return out


def count(issue):
    return len(issue["top"]) + sum(len(area_items(a)) for a in issue["areas"])


def is_raffle(it):
    return bool(it.get("raffle")) or "RAFFLE" in (it.get("status") or "").upper()


# ---------------- shared page parts ----------------
def head(title, desc, image, rel):
    img = image or f"{SITE}assets/og.png"
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta name="referrer" content="no-referrer">
<meta name="color-scheme" content="light dark"><script>try{{var t=localStorage.getItem('wd-theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script><meta name="theme-color" content="#006B3F">
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{E(img)}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{rel}assets/favicon.svg" type="image/svg+xml"><link rel="icon" href="{rel}assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{rel}assets/apple-touch-icon.png"><link rel="stylesheet" href="{rel}assets/style.css"></head><body>'''


THEME = ('<div class="theme" role="group" aria-label="Colour mode">'
         '<button type="button" data-theme-set="light">Light</button><button type="button" data-theme-set="dark">Dark</button></div>')


def nav(issues, current, rel, brands_=None):
    """Desktop sidebar: wordmark, light/dark, search, brand filter (issue pages), issues, archive."""
    lis = "".join(
        f'<li><a{" class=on aria-current=page" if i["id"] == current else ""} href="{rel}issues/{E(i["id"])}.html">Issue {E(i["label"])}<span>{E(i["dates"])}</span></a></li>'
        for i in issues)
    srch = (f'<form class="sf" action="{rel}search.html" method="get" role="search"><label class="lab" for="q">Search</label>'
            f'<input id="q" name="q" type="search" placeholder="Jordan 4, Supreme …" autocomplete="off"></form>')
    brand = ""
    if brands_:
        opts = "".join(f'<option value="{E(n)}">{E(n)}</option>' for n in brands_)
        brand = f'<label class="lab" for="brandsel">Sort by brand</label><select id="brandsel"><option value="">All brands</option>{opts}</select>'
    arch = f'<ul class="more"><li><a{" class=on" if current == "archive" else ""} href="{rel}archive.html">Archive</a></li></ul>'
    return (f'<nav class="side"><a class="wm" href="{rel}index.html">The<br>Weekly<br>Drop</a>{THEME}{srch}{brand}'
            f'<p>Issues</p><ul>{lis}</ul>{arch}</nav>')


def mnav(issues, current, rel):
    """Mobile issue menu under the masthead (swipeable)."""
    lis = "".join(
        f'<li><a{" class=on aria-current=page" if i["id"] == current else ""} href="{rel}issues/{E(i["id"])}.html">Issue {E(i["label"])}<span>{E(i["dates"])}</span></a></li>'
        for i in issues)
    lis += "".join(f'<li><a{" class=on" if current == k else ""} href="{rel}{k}.html">{t}<span>{s}</span></a></li>'
                   for k, t, s in (("archive", "Archive", "All issues"), ("search", "Search", "All releases")))
    return f'<div class="mnav" aria-label="Issues"><ul>{lis}</ul></div>'


def mtop():
    return f'<div class="mtop">{THEME}</div>'


def mast():
    return '<div class="mast"><h1>The Weekly Drop</h1><p>FOOTWEAR &amp; STREETWEAR</p></div>'


FOOT = '<footer>Compiled by Claude — sources linked on each item — prices &amp; dates as reported</footer>'
MNAV_JS = "<script>(function(){function set(t){document.documentElement.dataset.theme=t;try{localStorage.setItem('wd-theme',t)}catch(e){}mark()}function mark(){var t=document.documentElement.dataset.theme||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.querySelectorAll('[data-theme-set]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.themeSet===t)})}document.querySelectorAll('[data-theme-set]').forEach(function(b){b.addEventListener('click',function(){set(b.dataset.themeSet)})});mark()})();</script><script>(function(){var a=document.querySelector('.mnav a.on');if(a&&a.parentNode.offsetLeft>window.innerWidth/2){a.parentNode.parentNode.scrollLeft=a.parentNode.offsetLeft-14}})();</script>"


# ---------------- issue page ----------------
def card(it, label=None):
    brand, url, img = it.get("brand", ""), it["url"], it.get("img")
    inner = f'<span>{E(brand)}</span>' + (f'<img src="{E(img)}" alt="{E(it["name"])}" loading="lazy" onerror="this.remove()">' if img else "")
    pic = f'<a class="pic" href="{E(url)}" target="_blank" rel="noopener" aria-label="{E(it["name"])} — shop">{inner}</a>'
    cat = f'<br><span class="g">{E(it["cat"])}</span>' if it.get("cat") else ""
    st = f'<br><b>{E(it["status"])}</b>' if it.get("status") else ""
    lab = f'<b>{E(label)}</b><br>' if label else ""
    attrs = f' data-brand="{E(brand.upper())}"'
    return (f'<article{attrs}>{pic}<p class="cap">{lab}<b>{E(it["name"])}</b>{cat}<br>{E(it["cw"])}<br>{E(it["price"])} — {E(it["date"])}<br>{E(it["where"])}{st}</p>'
            f'<p class="why">{E(it["why"])}</p><a class="shop" href="{E(url)}" target="_blank" rel="noopener">SHOP</a></article>')


def brands(bs):
    return "".join(f'<div class="brand"><h4><b>{E(b["name"])}</b> (<span class="n">{len(b["items"])}</span>)</h4>'
                   f'<div class="grid">{"".join(card(x) for x in b["items"])}</div></div>' for b in bs)


def nothing(t):
    return f'<p class="none">NOTHING NOTABLE: {E(t)}</p>' if t else ""


def area(a, total):
    body = brands(a.get("brands", []))
    for p in a.get("parts", []):
        body += f'<div class="part"><h5>{E(p["label"])}</h5>' + brands(p.get("brands", [])) + nothing(p.get("nothing")) + '</div>'
    body += nothing(a.get("nothing"))
    return (f'<section class="area" id="area{a["n"]}"><p class="ct">0{a["n"]} / 0{total}</p><h2>{E(a["title"])}</h2><p class="sub">{E(a["sub"])}</p><hr>'
            f'{body}<p class="nomatch">No releases from this brand in this area.</p><p class="back"><a href="#top">BACK TO TOP</a></p></section>')


def toolbar(issue, rel):
    secs = "".join(f'<a href="#area{a["n"]}" title="{E(a["title"])}">0{a["n"]}<span> {E(a["title"])}</span></a>' for a in issue["areas"])
    return f'<div class="tools" id="tools"><div class="secs">{secs}</div></div>'


def brand_names(issue):
    return sorted({(it.get("brand") or "").upper() for a in issue["areas"] for it in area_items(a)} - {""})


FILTER_JS = """<script>(function(){
var s=document.getElementById('brandsel');if(!s)return;
s.addEventListener('change',function(){var v=s.value;
 document.querySelectorAll('.area article').forEach(function(a){a.hidden=!!v&&a.dataset.brand!==v});
 document.querySelectorAll('.area .brand').forEach(function(b){var n=b.querySelectorAll('article:not([hidden])').length;b.hidden=n===0;b.querySelector('.n').textContent=n});
 document.querySelectorAll('.area').forEach(function(x){var n=x.querySelectorAll('article:not([hidden])').length;x.classList.toggle('empty',!!v&&n===0);x.classList.toggle('filtered',!!v)});
 if(v){var f=document.querySelector('.area article:not([hidden])');if(f)f.closest('.area').scrollIntoView({behavior:'smooth'})}
});})();</script>"""


def page(issue, issues):
    total = len(issue["areas"])
    top = "".join(card(it, it.get("label")) for it in issue["top"])
    idx = "".join(f'<li><a href="#area{a["n"]}">0{a["n"]}&nbsp;&nbsp;&nbsp;{E(a["title"])}<span>{len(area_items(a))}</span></a></li>' for a in issue["areas"])
    coming = "".join(
        f'<tr><td colspan="3" class="cat">{E(c["cat"])}</td></tr>' +
        "".join(f'<tr><td>{E(r["day"])}</td><td>{E(r["text"])}</td><td class="r"><a href="{E(r["url"])}" target="_blank" rel="noopener">SHOP</a></td></tr>' for r in c["rows"])
        for c in issue["coming"])
    img = issue["top"][0].get("img") if issue["top"] else None
    return (head(f'The Weekly Drop — Issue {issue["label"]} ({issue["dates"]})', issue["intro"], img, "../")
            + nav(issues, issue["id"], "../", brand_names(issue)) +
            f'''<div class="wrap"><main id="top">{mtop()}
<div class="bar"><span>ISSUE {E(issue["label"])}</span><span>{E(issue["dates"])}</span><span>{count(issue)} RELEASES</span></div>
{mast()}{mnav(issues, issue["id"], "../")}
<p class="intro">{E(issue["intro"])}</p>
<div class="grid top">{top}</div>
<ul class="index">{idx}</ul>
{toolbar(issue, "../")}
{"".join(area(a, total) for a in issue["areas"])}
<section><h2>Coming up</h2><table class="cu">{coming}</table></section>
{FOOT}</main></div>{MNAV_JS}{FILTER_JS}</body></html>''')


def index(latest):
    u = f"issues/{latest['id']}.html"
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>The Weekly Drop</title>'
            f'<meta http-equiv="refresh" content="0; url={u}"><link rel="canonical" href="{u}"><link rel="icon" href="assets/favicon.svg" type="image/svg+xml"></head>'
            f'<body style="font-family:Helvetica,Arial,sans-serif"><a href="{u}">The Weekly Drop — latest issue</a></body></html>')


# ---------------- archive + search ----------------
def archive(issues):
    tiles = ""
    for i in issues:
        t = i["top"][0] if i["top"] else {}
        img = t.get("img")
        pic = f'<span>{E(t.get("brand", ""))}</span>' + (f'<img src="{E(img)}" alt="" loading="lazy" onerror="this.remove()">' if img else "")
        tiles += (f'<article><a class="pic" href="issues/{E(i["id"])}.html">{pic}</a><p class="cap"><b>Issue {E(i["label"])}</b><br>{E(i["dates"])}<br>{count(i)} releases</p>'
                  f'<p class="why">{E(i["intro"])}</p><a class="shop" href="issues/{E(i["id"])}.html">READ ISSUE</a></article>')
    return (head("The Weekly Drop — Archive", "Every issue of The Weekly Drop.", None, "") + nav(issues, "archive", "") +
            f'<div class="wrap"><main id="top">{mtop()}<div class="bar"><span>ARCHIVE</span><span>{len(issues)} ISSUES</span><span>&nbsp;</span></div>{mast()}{mnav(issues, "archive", "")}'
            f'<h2 class="pt">Archive</h2><hr><div class="grid">{tiles}</div>{FOOT}</main></div>{MNAV_JS}</body></html>')


def search_index(issues):
    rows = []
    for i in issues:
        for it in i["top"]:
            rows.append((i, "Top 3", it))
        for a in i["areas"]:
            for it in area_items(a):
                rows.append((i, a["title"], it))
    return [dict(n=it["name"], b=it.get("brand", ""), c=it.get("cw", ""), p=it.get("price", ""), d=it.get("date", ""),
                 w=it.get("where", ""), s=it.get("status", ""), u=it["url"], m=it.get("img", ""), a=area_,
                 i=i["id"], l=i["label"]) for i, area_, it in rows]


SEARCH_JS = """<script>(function(){
var data=[],q=document.getElementById('q'),qm=document.getElementById('qm'),bm=document.getElementById('bm'),out=document.getElementById('res'),info=document.getElementById('info');
function esc(s){return String(s||'').replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function show(){
 var t=(this&&this.value!==undefined?this.value:q.value).trim().toLowerCase();if(this===qm)q.value=qm.value;else qm.value=q.value;
 var br=bm?bm.value:'';
 if(t.length<2&&!br){out.innerHTML='';info.textContent=data.length+' releases across all issues. Type at least 2 letters or pick a brand.';return}
 var w=t.length<2?[]:t.split(/\\s+/),hit=data.filter(function(r){var h=(r.n+' '+r.b+' '+r.c+' '+r.w+' '+r.s+' '+r.a).toLowerCase();return (!br||String(r.b).toUpperCase()===br)&&w.every(function(x){return h.indexOf(x)>-1})});
 info.textContent=hit.length+' result'+(hit.length===1?'':'s');
 out.innerHTML=hit.slice(0,90).map(function(r){return '<article><a class="pic" href="'+esc(r.u)+'" target="_blank" rel="noopener"><span>'+esc(r.b)+'</span>'+(r.m?'<img src="'+esc(r.m)+'" alt="" loading="lazy" onerror="this.remove()">':'')+'</a>'+
  '<p class="cap"><b>'+esc(r.n)+'</b><br>'+esc(r.c)+'<br>'+esc(r.p)+' — '+esc(r.d)+'<br>'+esc(r.w)+(r.s?'<br><b>'+esc(r.s)+'</b>':'')+'</p>'+
  '<p class="why"><a href="issues/'+esc(r.i)+'.html">Issue '+esc(r.l)+'</a> · '+esc(r.a)+'</p><a class="shop" href="'+esc(r.u)+'" target="_blank" rel="noopener">SHOP</a></article>'}).join('');
}
fetch('search.json').then(function(r){return r.json()}).then(function(d){data=d;var u=new URLSearchParams(location.search).get('q');if(u){q.value=u;qm.value=u}show.call(q)})
 .catch(function(){info.textContent='Search index could not be loaded.'});
q.form.addEventListener('submit',function(e){e.preventDefault()});q.addEventListener('input',show);qm.addEventListener('input',show);bm.addEventListener('change',function(){show.call(qm)});(innerWidth>800?q:qm).focus();
})();</script>"""


def all_brands(issues):
    return sorted({(it.get("brand") or "").upper() for i in issues for it in i["top"] + [x for a in i["areas"] for x in area_items(a)]} - {""})


def search(issues):
    return (head("The Weekly Drop — Search", "Search every release in The Weekly Drop.", None, "") + nav(issues, "search", "") +
            f'<div class="wrap"><main id="top">{mtop()}<div class="bar"><span>SEARCH</span><span>ALL ISSUES</span><span>&nbsp;</span></div>{mast()}{mnav(issues, "search", "")}'
            f'<h2 class="pt">Search</h2><hr><label class="vh" for="qm">Search releases</label>'
            f'<input id="qm" class="mq" type="search" placeholder="Jordan 4, Supreme …" autocomplete="off">'
            f'<label class="vh" for="bm">Sort by brand</label><select id="bm" class="mq"><option value="">All brands</option>{"".join(f"<option>{E(n)}</option>" for n in all_brands(issues))}</select>'
            f'<p class="none" id="info">Loading…</p>'
            f'<div class="grid" id="res"></div>{FOOT}</main></div>{MNAV_JS}{SEARCH_JS}</body></html>')


def holding():
    return (head("The Weekly Drop", "Weekly footwear & streetwear releases.", None, "") +
            '<div class="wrap"><main id="top" class="solo">' + mast() +
            '<p class="intro">Issue 01 arrives Monday, 7 December 2026.</p></main></div></body></html>')


# ---------------- teaser email (no images) ----------------
def sp(h):
    return f'<tr><td height="{h}" style="height:{h}px;font-size:0;line-height:0;">&nbsp;</td></tr>'


def rule():
    return '<tr><td style="border-top:1px solid #000000;font-size:0;line-height:0;height:1px;">&nbsp;</td></tr>'


def link(url, text="SHOP"):
    return f'<a href="{E(url)}" style="color:#000000;text-decoration:underline;{F}">{text}</a>'


def email(issue):
    url = f"{SITE}issues/{issue['id']}.html"
    cap = f"font-size:11px;line-height:16px;text-transform:uppercase;letter-spacing:0.3px;{F}"
    title = f"font-size:40px;line-height:38px;font-weight:700;text-transform:uppercase;letter-spacing:-1.2px;{F}"
    e = [f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Weekly Drop {E(issue["label"])}</title></head>'
         f'<body style="margin:0;padding:0;background:#FFFFFF;color:#000000;{F}"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="width:100%;background:#FFFFFF;"><tr><td align="center">'
         f'<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="width:100%;max-width:640px;"><tr><td style="padding:0 20px;{F}">'
         f'<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;color:#000000;{F}">']
    e.append(sp(16) + f'<tr><td align="center" style="text-align:center;font-size:10px;letter-spacing:0.5px;padding-bottom:10px;{F}">{link(url, "VIEW ONLINE WITH IMAGES")}</td></tr>')
    e.append(f'<tr><td style="border-top:1px solid #000000;border-bottom:1px solid #000000;padding:8px 0;{F}"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="table-layout:fixed;width:100%;"><tr>\n'
             f'<td width="33%" style="width:33%;font-size:10px;letter-spacing:0.5px;text-align:left;white-space:nowrap;">ISSUE {E(issue["label"])}</td>\n'
             f'<td width="34%" align="center" style="width:34%;font-size:10px;letter-spacing:0.5px;text-align:center;white-space:nowrap;">{E(issue["dates"])}</td>\n'
             f'<td width="33%" align="right" style="width:33%;font-size:10px;letter-spacing:0.5px;text-align:right;white-space:nowrap;">{count(issue)} RELEASES</td>\n</tr></table></td></tr>')
    e.append(sp(56) + f'<tr><td align="center" style="text-align:center;font-size:46px;line-height:44px;font-weight:700;text-transform:uppercase;letter-spacing:-1.5px;{F}">THE WEEKLY DROP</td></tr>'
             f'<tr><td align="center" style="text-align:center;font-size:10px;text-transform:uppercase;letter-spacing:1px;padding-top:10px;{F}">FOOTWEAR &amp; STREETWEAR</td></tr>' + sp(56))
    e.append(f'<tr><td align="center" style="text-align:center;font-size:11px;line-height:16px;text-transform:uppercase;letter-spacing:0.5px;{F}">{E(issue["intro"])}</td></tr>' + sp(64))
    e.append(f'<tr><td style="{title}">TOP 3</td></tr>' + sp(24))
    for k, t in enumerate(issue["top"]):
        e.append(f'<tr><td style="border-top:1px solid #000000;padding:12px 0;{F}"><table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;table-layout:fixed;"><tr>'
                 f'<td width="56" valign="top" style="width:56px;font-size:28px;line-height:26px;font-weight:700;letter-spacing:-1px;{F}">{k + 1}</td>'
                 f'<td valign="top" style="{cap}"><b>{E(t.get("label", t.get("brand", "")).split(" / ", 1)[-1])}</b><br>{E(t["name"])} — {E(t["cw"])}<br>{E(t["price"])} — {E(t["date"])} — {E(t["where"])}'
                 f'<div style="font-size:11px;line-height:16px;color:#555555;text-transform:none;padding-top:4px;{F}">{E(t["why"])}</div>'
                 f'<div style="padding-top:6px;">{link(t["url"])}</div></td></tr></table></td></tr>')
    e.append(rule() + sp(64) + f'<tr><td style="{title}">IN THIS ISSUE</td></tr>' + sp(24))
    for a in issue["areas"]:
        n = len(area_items(a))
        tease = issue.get("teaser", {}).get(str(a["n"])) or ("Quiet week" if n == 0 else "")
        e.append(f'<tr><td style="border-top:1px solid #000000;padding:12px 0;{F}"><a href="{url}#area{a["n"]}" style="color:#000000;text-decoration:none;display:block;{cap}">'
                 f'<b>0{a["n"]}&nbsp;&nbsp;&nbsp;{E(a["title"])}</b>&nbsp;({n})<br><span style="color:#555555;">{E(tease)}</span></a></td></tr>')
    e.append(rule() + sp(64) + f'<tr><td style="{title}">COMING UP</td></tr>' + sp(24))
    e.append('<tr><td><table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;table-layout:fixed;">')
    for r in [r for c in issue["coming"] for r in c["rows"]][:5]:
        e.append(f'<tr><td width="60" valign="top" style="width:60px;border-top:1px solid #000000;padding:8px 0;{cap}">{E(r["day"])}</td>'
                 f'<td valign="top" style="border-top:1px solid #000000;padding:8px 0;{cap}">{E(r["text"])}</td>'
                 f'<td width="60" valign="top" align="right" style="width:60px;border-top:1px solid #000000;padding:8px 0;text-align:right;{cap}">{link(r["url"])}</td></tr>')
    e.append('</table></td></tr>' + rule() + sp(56))
    e.append(f'<tr><td align="center" style="border-top:1px solid #000000;border-bottom:1px solid #000000;padding:22px 0;text-align:center;{F}">'
             f'<a href="{url}" style="color:#000000;text-decoration:underline;font-size:18px;font-weight:700;letter-spacing:0.3px;text-transform:uppercase;{F}">READ THE FULL ISSUE →</a></td></tr>')
    e.append(sp(56) + f'<tr><td align="center" style="text-align:center;font-size:10px;text-transform:uppercase;letter-spacing:0.5px;{F}">COMPILED BY CLAUDE — SOURCES LINKED ON EACH ITEM — PRICES &amp; DATES AS REPORTED</td></tr>' + sp(40))
    e.append('</table></td></tr></table></td></tr></table></body></html>')
    return "".join(e)


def w(path, text):
    open(os.path.join(ROOT, path), "w", encoding="utf-8").write(text)


def main():
    issues = load()
    os.makedirs(os.path.join(ROOT, "issues"), exist_ok=True)
    w(".nojekyll", "")
    if not issues:
        w("index.html", holding())
        print("no issues yet")
        return
    for i in issues:
        w(f"issues/{i['id']}.html", page(i, issues))
    w("index.html", index(issues[0]))
    w("archive.html", archive(issues))
    w("search.html", search(issues))
    w("search.json", json.dumps(search_index(issues), ensure_ascii=False, separators=(",", ":")))
    if "--email" in sys.argv:
        k = sys.argv.index("--email")
        iid = sys.argv[k + 1]
        out = sys.argv[k + 2] if len(sys.argv) > k + 2 else f"/tmp/email-{iid}.html"
        open(out, "w", encoding="utf-8").write(email(next(i for i in issues if i["id"] == iid)))
        print("email:", out)
    print("built", len(issues), "issue(s); latest:", issues[0]["id"])


if __name__ == "__main__":
    main()
