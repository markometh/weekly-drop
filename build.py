#!/usr/bin/env python3
"""The Weekly Drop — static site + teaser email builder.

  python3 build.py                              rebuild the site from data/*.json
  python3 build.py --email 01 /tmp/email.html   also write the image-free teaser mail for issue 01
  python3 build.py --check                      only validate data/*.json

One JSON file per issue in data/ (shape: docs/example-issue.json). Newest = highest "order".
Output: issues/<id>.html, index.html (opens the newest issue), archive.html, search.html, search.json.
Item fields: brand, name, cw, price, date, where, why, url, img?, status?, cat?, label? (Top 3 only), sig? (signature style, Up & coming).
"""
import argparse, glob, html, json, os, shutil, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://markometh.github.io/weekly-drop/"
E = html.escape
ITEM_KEYS = ("brand", "name", "cw", "price", "date", "where", "why", "url")
ISSUE_KEYS = ("id", "label", "order", "dates", "intro", "top", "areas", "coming")


# ---------------- data ----------------
def load():
    issues = [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(ROOT, "data", "*.json")))]
    return sorted(issues, key=lambda i: i["order"], reverse=True)


def area_items(a):
    groups = a.get("brands", []) + [b for p in a.get("parts", []) for b in p.get("brands", [])]
    return [it for b in groups for it in b["items"]]


def all_items(issue):
    return issue["top"] + [it for a in issue["areas"] for it in area_items(a)]


def count(issue):
    return len(all_items(issue))


def brand_names(items):
    return sorted({(it.get("brand") or "").upper() for it in items} - {""})


def validate(issues):
    errors, ids = [], set()
    for i in issues:
        where = f'issue {i.get("id", "?")}'
        missing = [k for k in ISSUE_KEYS if k not in i]
        errors += [f"{where}: missing '{k}'" for k in missing]
        if i.get("id") in ids:
            errors.append(f"{where}: duplicate id")
        ids.add(i.get("id"))
        if missing:
            continue
        seen = set()
        for it in all_items(i):
            errors += [f"{where}: item '{it.get('name', '?')}' missing '{k}'" for k in ITEM_KEYS if not it.get(k)]
            key = (it.get("name", "").lower(), it.get("cw", "").lower())
            if key in seen:
                errors.append(f"{where}: '{it.get('name')}' appears twice")
            seen.add(key)
    return errors


# ---------------- shared page parts ----------------
def head(title, desc, image, rel):
    img = image or f"{SITE}assets/og.png"
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title><meta name="description" content="{E(desc)}"><meta name="referrer" content="no-referrer">'
            f'<meta name="color-scheme" content="light dark"><meta name="theme-color" content="#006B3F">'
            "<script>try{var t=localStorage.getItem('wd-theme');if(t)document.documentElement.dataset.theme=t}catch(e){}</script>"
            f'<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">'
            f'<meta property="og:image" content="{E(img)}"><meta name="twitter:card" content="summary_large_image">'
            f'<link rel="icon" href="{rel}assets/favicon.svg" type="image/svg+xml"><link rel="icon" href="{rel}assets/favicon-32.png" sizes="32x32" type="image/png">'
            f'<link rel="apple-touch-icon" href="{rel}assets/apple-touch-icon.png"><link rel="stylesheet" href="{rel}assets/style.css">'
            f'<script src="{rel}assets/site.js" defer></script></head><body>')


THEME = ('<div class="theme" role="group" aria-label="Colour mode">'
         '<button type="button" data-theme-set="light">Light</button><button type="button" data-theme-set="dark">Dark</button></div>')
FOOT = '<footer>Compiled by Claude — sources linked on each item — prices &amp; dates as reported</footer>'
MAST = '<div class="mast"><h1>The Weekly Drop</h1><p>FOOTWEAR &amp; STREETWEAR</p></div>'


def on(flag):
    return ' class="on" aria-current="page"' if flag else ""


def issue_links(issues, current, rel):
    return "".join(f'<li><a{on(i["id"] == current)} href="{rel}issues/{E(i["id"])}.html">Issue {E(i["label"])}<span>{E(i["dates"])}</span></a></li>'
                   for i in issues)


def sidebar(issues, current, rel, brands=()):
    """Desktop: wordmark, light/dark, search, brand filter (issue pages only), issues, archive."""
    brand = ""
    if brands:
        opts = "".join(f'<option value="{E(n)}">{E(n)}</option>' for n in brands)
        brand = f'<label class="lab" for="brandsel">Sort by brand</label><select id="brandsel"><option value="">All brands</option>{opts}</select>'
    return (f'<nav class="side"><a class="wm" href="{rel}index.html">The<br>Weekly<br>Drop</a>{THEME}'
            f'<form action="{rel}search.html" method="get" role="search"><label class="lab" for="q">Search</label>'
            f'<input id="q" name="q" type="search" placeholder="Jordan 4, Supreme …" autocomplete="off"></form>{brand}'
            f'<p>Issues</p><ul>{issue_links(issues, current, rel)}</ul>'
            f'<ul class="more"><li><a{on(current == "archive")} href="{rel}archive.html">Archive</a></li></ul></nav>')


def frame(issues, current, rel, bar, body, brands=()):
    """Sidebar + page column. Mobile: theme switch top right, swipeable issue menu under the masthead."""
    extra = "".join(f'<li><a{on(current == k)} href="{rel}{k}.html">{t}<span>{s}</span></a></li>'
                    for k, t, s in (("archive", "Archive", "All issues"), ("search", "Search", "All releases")))
    bar_html = "".join(f"<span>{x}</span>" for x in bar)
    return (sidebar(issues, current, rel, brands) +
            f'<div class="wrap"><main id="top"><div class="mtop">{THEME}</div><div class="bar">{bar_html}</div>{MAST}'
            f'<div class="mnav"><ul>{issue_links(issues, current, rel)}{extra}</ul></div>{body}{FOOT}</main></div></body></html>')


def pic(href, brand, img, alt="", new_tab=True):
    tgt = ' target="_blank" rel="noopener"' if new_tab else ""
    im = f'<img src="{E(img)}" alt="{E(alt)}" loading="lazy" onerror="this.remove()">' if img else ""
    return f'<a class="pic" href="{E(href)}"{tgt}><span>{E(brand)}</span>{im}</a>'


# ---------------- issue page ----------------
def card(it, label=None):
    lab = f'<b>{E(label)}</b><br>' if label else ""
    cat = f'<br><span class="g">{E(it["cat"])}</span>' if it.get("cat") else ""
    st = f'<br><b>{E(it["status"])}</b>' if it.get("status") else ""
    return (f'<article data-brand="{E(it["brand"].upper())}">{pic(it["url"], it["brand"], it.get("img"), it["name"])}'
            f'<p class="cap">{lab}<b>{E(it["name"])}</b>{cat}<br>{E(it["cw"])}<br>{E(it["price"])} — {E(it["date"])}<br>{E(it["where"])}{st}</p>'
            + (f'<p class="sig"><b>SIGNATURE</b> — {E(it["sig"])}</p>' if it.get("sig") else "")
            + f'<p class="why">{E(it["why"])}</p><a class="shop" href="{E(it["url"])}" target="_blank" rel="noopener">SHOP</a></article>')


def brand_blocks(bs):
    return "".join(f'<div class="brand"><h4><b>{E(b["name"])}</b> (<span class="n">{len(b["items"])}</span>)</h4>'
                   f'<div class="grid">{"".join(card(x) for x in b["items"])}</div></div>' for b in bs)


def nothing(t):
    return f'<p class="none">NOTHING NOTABLE: {E(t)}</p>' if t else ""


def area(a, total):
    body = brand_blocks(a.get("brands", []))
    body += "".join(f'<div class="part"><h5>{E(p["label"])}</h5>{brand_blocks(p.get("brands", []))}{nothing(p.get("nothing"))}</div>'
                    for p in a.get("parts", []))
    return (f'<section class="area" id="area{a["n"]}"><p class="ct">0{a["n"]} / 0{total}</p><h2>{E(a["title"])}</h2><p class="sub">{E(a["sub"])}</p><hr>'
            f'{body}{nothing(a.get("nothing"))}<p class="nomatch">No releases from this brand in this area.</p>'
            f'<p class="back"><a href="#top">BACK TO TOP</a></p></section>')


def issue_page(issue, issues):
    areas = issue["areas"]
    idx = "".join(f'<li><a href="#area{a["n"]}">0{a["n"]}&nbsp;&nbsp;&nbsp;{E(a["title"])}<span>{len(area_items(a))}</span></a></li>' for a in areas)
    secs = "".join(f'<a href="#area{a["n"]}">0{a["n"]}<span> {E(a["title"])}</span></a>' for a in areas)
    coming = "".join(
        f'<tr><td colspan="3" class="cat">{E(c["cat"])}</td></tr>' +
        "".join(f'<tr><td>{E(r["day"])}</td><td>{E(r["text"])}</td><td class="r"><a href="{E(r["url"])}" target="_blank" rel="noopener">SHOP</a></td></tr>'
                for r in c["rows"])
        for c in issue["coming"])
    body = (f'<p class="intro">{E(issue["intro"])}</p>'
            f'<div class="grid top">{"".join(card(it, it.get("label")) for it in issue["top"])}</div>'
            f'<ul class="index">{idx}</ul><div class="tools"><div class="secs">{secs}</div></div>'
            f'{"".join(area(a, len(areas)) for a in areas)}'
            f'<section><h2>Coming up</h2><table>{coming}</table></section>')
    img = issue["top"][0].get("img") if issue["top"] else None
    bar = (f'ISSUE {E(issue["label"])}', E(issue["dates"]), f"{count(issue)} RELEASES")
    return (head(f'The Weekly Drop — Issue {issue["label"]} ({issue["dates"]})', issue["intro"], img, "../")
            + frame(issues, issue["id"], "../", bar, body, brand_names(it for a in areas for it in area_items(a))))


def index_page(latest):
    u = f"issues/{latest['id']}.html"
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>The Weekly Drop</title>'
            f'<meta http-equiv="refresh" content="0; url={u}"><link rel="canonical" href="{u}"><link rel="icon" href="assets/favicon.svg" type="image/svg+xml"></head>'
            f'<body><a href="{u}">The Weekly Drop — latest issue</a></body></html>')


def holding_page():
    return (head("The Weekly Drop", "Weekly footwear & streetwear releases.", None, "") +
            f'<div class="wrap"><main id="top" class="solo">{MAST}<p class="intro">Issue 01 arrives Monday, 7 December 2026.</p></main></div></body></html>')


# ---------------- archive + search ----------------
def archive_page(issues):
    tiles = ""
    for i in issues:
        t = i["top"][0] if i["top"] else {}
        href = f'issues/{i["id"]}.html'
        tiles += (f'<article>{pic(href, t.get("brand", ""), t.get("img"), new_tab=False)}'
                  f'<p class="cap"><b>Issue {E(i["label"])}</b><br>{E(i["dates"])}<br>{count(i)} releases</p>'
                  f'<p class="why">{E(i["intro"])}</p><a class="shop" href="{E(href)}">READ ISSUE</a></article>')
    body = f'<h2 class="pt">Archive</h2><hr><div class="grid">{tiles}</div>'
    return (head("The Weekly Drop — Archive", "Every issue of The Weekly Drop.", None, "")
            + frame(issues, "archive", "", ("ARCHIVE", f"{len(issues)} ISSUES", "&nbsp;"), body))


def search_index(issues):
    return [dict(n=it["name"], b=it["brand"], c=it.get("cw", ""), p=it.get("price", ""), d=it.get("date", ""), w=it.get("where", ""),
                 s=it.get("status", ""), u=it["url"], m=it.get("img", ""), a=section, i=i["id"], l=i["label"])
            for i in issues
            for section, items in [("Top 3", i["top"])] + [(a["title"], area_items(a)) for a in i["areas"]]
            for it in items]


def search_page(issues):
    opts = "".join(f"<option>{E(n)}</option>" for n in brand_names(it for i in issues for it in all_items(i)))
    body = ('<h2 class="pt">Search</h2><hr>'
            '<label class="vh" for="qm">Search releases</label><input id="qm" type="search" placeholder="Jordan 4, Supreme …" autocomplete="off">'
            f'<label class="vh" for="bm">Sort by brand</label><select id="bm"><option value="">All brands</option>{opts}</select>'
            '<p class="none" id="info">Loading…</p><div class="grid" id="res"></div>')
    return (head("The Weekly Drop — Search", "Search every release in The Weekly Drop.", None, "")
            + frame(issues, "search", "", ("SEARCH", "ALL ISSUES", "&nbsp;"), body))


# ---------------- teaser email (no images, table layout, inline styles) ----------------
FONT = "font-family:'Helvetica Neue',Helvetica,Arial,sans-serif;"
CAP = f"font-size:11px;line-height:16px;text-transform:uppercase;letter-spacing:0.3px;{FONT}"
TITLE = f"font-size:40px;line-height:38px;font-weight:700;text-transform:uppercase;letter-spacing:-1.2px;{FONT}"
LINE = "border-top:1px solid #000000;"
UNSUB = "mailto:marko.meth@gmail.com?subject=Unsubscribe%20The%20Weekly%20Drop&amp;body=STOP"


def sp(h):
    return f'<tr><td height="{h}" style="height:{h}px;font-size:0;line-height:0;">&nbsp;</td></tr>'


def rule():
    return f'<tr><td style="{LINE}font-size:0;line-height:0;height:1px;">&nbsp;</td></tr>'


def link(url, text="SHOP"):
    return f'<a href="{E(url)}" style="color:#000000;text-decoration:underline;{FONT}">{text}</a>'


def email(issue, site=SITE):
    url = f"{site}issues/{issue['id']}.html"
    cell = "font-size:10px;letter-spacing:0.5px;white-space:nowrap;"
    e = [f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Weekly Drop {E(issue["label"])}</title></head>'
         f'<body style="margin:0;padding:0;background:#FFFFFF;color:#000000;{FONT}"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="width:100%;background:#FFFFFF;"><tr><td align="center">'
         f'<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="width:100%;max-width:640px;"><tr><td style="padding:0 20px;{FONT}">'
         f'<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;color:#000000;{FONT}">',
         sp(16), f'<tr><td align="center" style="text-align:center;font-size:10px;letter-spacing:0.5px;padding-bottom:10px;{FONT}">{link(url, "VIEW ONLINE WITH IMAGES")}</td></tr>',
         f'<tr><td style="{LINE}border-bottom:1px solid #000000;padding:8px 0;{FONT}"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="table-layout:fixed;width:100%;"><tr>'
         f'<td width="33%" style="width:33%;text-align:left;{cell}">ISSUE {E(issue["label"])}</td>'
         f'<td width="34%" align="center" style="width:34%;text-align:center;{cell}">{E(issue["dates"])}</td>'
         f'<td width="33%" align="right" style="width:33%;text-align:right;{cell}">{count(issue)} RELEASES</td></tr></table></td></tr>',
         sp(56), f'<tr><td align="center" style="text-align:center;font-size:46px;line-height:44px;font-weight:700;text-transform:uppercase;letter-spacing:-1.5px;{FONT}">THE WEEKLY DROP</td></tr>',
         f'<tr><td align="center" style="text-align:center;font-size:10px;text-transform:uppercase;letter-spacing:1px;padding-top:10px;{FONT}">FOOTWEAR &amp; STREETWEAR</td></tr>', sp(56),
         f'<tr><td align="center" style="text-align:center;font-size:11px;line-height:16px;text-transform:uppercase;letter-spacing:0.5px;{FONT}">{E(issue["intro"])}</td></tr>', sp(64),
         f'<tr><td style="{TITLE}">TOP 3</td></tr>', sp(24)]
    for k, t in enumerate(issue["top"], 1):
        who = (t.get("label") or t["brand"]).split(" / ", 1)[-1]
        e.append(f'<tr><td style="{LINE}padding:12px 0;{FONT}"><table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;table-layout:fixed;"><tr>'
                 f'<td width="56" valign="top" style="width:56px;font-size:28px;line-height:26px;font-weight:700;letter-spacing:-1px;{FONT}">{k}</td>'
                 f'<td valign="top" style="{CAP}"><b>{E(who)}</b><br>{E(t["name"])} — {E(t["cw"])}<br>{E(t["price"])} — {E(t["date"])} — {E(t["where"])}'
                 f'<div style="font-size:11px;line-height:16px;color:#555555;text-transform:none;padding-top:4px;{FONT}">{E(t["why"])}</div>'
                 f'<div style="padding-top:6px;">{link(t["url"])}</div></td></tr></table></td></tr>')
    e += [rule(), sp(64), f'<tr><td style="{TITLE}">IN THIS ISSUE</td></tr>', sp(24)]
    for a in issue["areas"]:
        n = len(area_items(a))
        tease = issue.get("teaser", {}).get(str(a["n"])) or ("Quiet week" if n == 0 else "")
        e.append(f'<tr><td style="{LINE}padding:12px 0;{FONT}"><a href="{url}#area{a["n"]}" style="color:#000000;text-decoration:none;display:block;{CAP}">'
                 f'<b>0{a["n"]}&nbsp;&nbsp;&nbsp;{E(a["title"])}</b>&nbsp;({n})<br><span style="color:#555555;">{E(tease)}</span></a></td></tr>')
    e += [rule(), sp(64), f'<tr><td style="{TITLE}">COMING UP</td></tr>', sp(24),
          '<tr><td><table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;table-layout:fixed;">']
    for r in [r for c in issue["coming"] for r in c["rows"]][:5]:
        e.append(f'<tr><td width="60" valign="top" style="width:60px;{LINE}padding:8px 0;{CAP}">{E(r["day"])}</td>'
                 f'<td valign="top" style="{LINE}padding:8px 0;{CAP}">{E(r["text"])}</td>'
                 f'<td width="60" valign="top" align="right" style="width:60px;{LINE}padding:8px 0;text-align:right;{CAP}">{link(r["url"])}</td></tr>')
    e += ['</table></td></tr>', rule(), sp(56),
          f'<tr><td align="center" style="{LINE}border-bottom:1px solid #000000;padding:22px 0;text-align:center;{FONT}">'
          f'<a href="{url}" style="color:#000000;text-decoration:underline;font-size:18px;font-weight:700;letter-spacing:0.3px;text-transform:uppercase;{FONT}">READ THE FULL ISSUE →</a></td></tr>',
          sp(56), f'<tr><td align="center" style="text-align:center;font-size:10px;text-transform:uppercase;letter-spacing:0.5px;{FONT}">COMPILED BY CLAUDE — SOURCES LINKED ON EACH ITEM — PRICES &amp; DATES AS REPORTED</td></tr>',
          sp(24), f'<tr><td align="center" style="{LINE}padding-top:16px;text-align:center;font-size:10px;line-height:15px;letter-spacing:0.5px;color:#555555;{FONT}">'
          f'YOU GET THIS BECAUSE YOU ARE ON THE WEEKLY DROP LIST.<br>'
          f'<a href="{UNSUB}" style="color:#000000;text-decoration:underline;font-weight:700;{FONT}">UNSUBSCRIBE</a>'
          f' &nbsp;—&nbsp; OR SIMPLY REPLY &ldquo;STOP&rdquo;.</td></tr>',
          sp(40), '</table></td></tr></table></td></tr></table></body></html>']
    return "".join(e)


# ---------------- build ----------------
def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--email", nargs=2, metavar=("ID", "OUT"), help="write the teaser mail for issue ID to OUT")
    ap.add_argument("--site", default=SITE, help="base URL used for links in the email")
    ap.add_argument("--check", action="store_true", help="only validate the data files")
    args = ap.parse_args()

    issues = load()
    errors = validate(issues)
    if errors:
        sys.exit("Data errors:\n  " + "\n  ".join(errors))
    if args.check:
        print(f"ok: {len(issues)} issue(s)")
        return

    shutil.rmtree(os.path.join(ROOT, "issues"), ignore_errors=True)   # drop pages of removed issues
    for f in ("archive.html", "search.html", "search.json"):
        if os.path.exists(os.path.join(ROOT, f)):
            os.remove(os.path.join(ROOT, f))
    write(".nojekyll", "")
    if not issues:
        write("index.html", holding_page())
        print("no issues yet — holding page written")
        return
    for i in issues:
        write(f"issues/{i['id']}.html", issue_page(i, issues))
    write("index.html", index_page(issues[0]))
    write("archive.html", archive_page(issues))
    write("search.html", search_page(issues))
    write("search.json", json.dumps(search_index(issues), ensure_ascii=False, separators=(",", ":")))
    if args.email:
        iid, out = args.email
        issue = next((i for i in issues if i["id"] == iid), None)
        if not issue:
            sys.exit(f"no issue with id {iid}")
        open(out, "w", encoding="utf-8").write(email(issue, args.site))
        print("email:", out)
    print(f"built {len(issues)} issue(s); latest: {issues[0]['id']}")


if __name__ == "__main__":
    main()
