#!/usr/bin/env python3
"""The Weekly Drop — static site + teaser email builder.

Usage:
  python3 build.py                 # rebuild every page from data/*.json
  python3 build.py --email ID      # also write email-ID.html (teaser, no images) to stdout path
Each issue is one JSON file in data/ (see docs/example-issue.json for the shape).
Issues are listed newest first by their "order" number; index.html opens the newest one.
"""
import json, glob, os, sys, html

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://markometh.github.io/weekly-drop/"
E = html.escape
F = "font-family:'Helvetica Neue',Helvetica,Arial,sans-serif;"


def load():
    issues = [json.load(open(p, encoding="utf-8")) for p in glob.glob(os.path.join(ROOT, "data", "*.json"))]
    return sorted(issues, key=lambda i: i["order"], reverse=True)


def count(issue):
    n = len(issue["top"])
    for a in issue["areas"]:
        for b in a.get("brands", []):
            n += len(b["items"])
        for p in a.get("parts", []):
            for b in p.get("brands", []):
                n += len(b["items"])
    return n


# ---------------- website ----------------
def card(it, label=None):
    brand = it.get("brand", "")
    img = it.get("img")
    pic = (f'<div class="pic"><span>{E(brand)}</span><img src="{E(img)}" alt="{E(it["name"])}" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()"></div>'
           if img else f'<div class="pic"><span>{E(brand)}</span></div>')
    cat = f'<br><span class="g">{E(it["cat"])}</span>' if it.get("cat") else ""
    st = f'<br><b>{E(it["status"])}</b>' if it.get("status") else ""
    lab = f'<b>{E(label)}</b><br>' if label else ""
    return (f'<article>{pic}<p class="cap">{lab}<b>{E(it["name"])}</b>{cat}<br>{E(it["cw"])}<br>{E(it["price"])} — {E(it["date"])}<br>{E(it["where"])}{st}</p>'
            f'<p class="why">{E(it["why"])}</p><a class="shop" href="{E(it["url"])}">SHOP</a></article>')


def brands(bs):
    return "".join(f'<h4><b>{E(b["name"])}</b> ({len(b["items"])})</h4><div class="grid">{"".join(card(x) for x in b["items"])}</div>' for b in bs)


def nothing(t):
    return f'<p class="none">NOTHING NOTABLE: {E(t)}</p>' if t else ""


def area(a, total):
    body = brands(a.get("brands", []))
    for p in a.get("parts", []):
        body += f'<h5>{E(p["label"])}</h5>' + brands(p.get("brands", [])) + nothing(p.get("nothing"))
    body += nothing(a.get("nothing"))
    return (f'<section id="area{a["n"]}"><p class="ct">0{a["n"]} / 0{total}</p><h2>{E(a["title"])}</h2><p class="sub">{E(a["sub"])}</p><hr>{body}'
            f'<p class="back"><a href="#top">BACK TO INDEX</a></p></section>')


def nav(issues, current, prefix):
    lis = "".join(
        f'<li><a{" class=on" if i["id"] == current else ""} href="{prefix}{E(i["id"])}.html">Issue {E(i["label"])}<span>{E(i["dates"])}</span></a></li>'
        for i in issues)
    return f'<nav><a class="wm" href="{prefix}../index.html">The<br>Weekly<br>Drop</a><p>Issues</p><ul>{lis}</ul></nav>'


def mnav(issues, current):
    lis = "".join(
        f'<li><a{" class=on aria-current=page" if i["id"] == current else ""} href="{E(i["id"])}.html">Issue {E(i["label"])}<span>{E(i["dates"])}</span></a></li>'
        for i in issues)
    return f'<div class="mnav" aria-label="Issues"><ul>{lis}</ul></div>'


def page(issue, issues):
    total = len(issue["areas"])
    top = "".join(card(it, it.get("label")) for it in issue["top"])
    idx = "".join(f'<li><a href="#area{a["n"]}">0{a["n"]}&nbsp;&nbsp;&nbsp;{E(a["title"])}</a></li>' for a in issue["areas"])
    coming = "".join(
        f'<tr><td colspan="3" class="cat">{E(c["cat"])}</td></tr>' +
        "".join(f'<tr><td>{E(r["day"])}</td><td>{E(r["text"])}</td><td class="r"><a href="{E(r["url"])}">SHOP</a></td></tr>' for r in c["rows"])
        for c in issue["coming"])
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Weekly Drop — Issue {E(issue["label"])}</title><meta name="referrer" content="no-referrer">
<link rel="stylesheet" href="../assets/style.css"></head><body>
{nav(issues, issue["id"], "")}
<main id="top">
<div class="bar"><span>ISSUE {E(issue["label"])}</span><span>{E(issue["dates"])}</span><span>{count(issue)} RELEASES</span></div>
<div class="mast"><h1>The Weekly Drop</h1><p>FOOTWEAR &amp; STREETWEAR</p></div>
{mnav(issues, issue["id"])}
<p class="intro">{E(issue["intro"])}</p>
<div class="grid">{top}</div>
<ul class="index">{idx}</ul>
{"".join(area(a, total) for a in issue["areas"])}
<section><h2>Coming up</h2><table>{coming}</table></section>
<script>(function(){{var a=document.querySelector('.mnav a.on');if(a&&a.parentNode.offsetLeft>window.innerWidth/2){{a.parentNode.parentNode.scrollLeft=a.parentNode.offsetLeft-14}}}})();</script>
<footer>Compiled by Claude — sources linked on each item — prices &amp; dates as reported</footer>
</main></body></html>'''


def index(latest):
    u = f"issues/{latest['id']}.html"
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>The Weekly Drop</title>'
            f'<meta http-equiv="refresh" content="0; url={u}"><link rel="canonical" href="{u}"></head>'
            f'<body style="font-family:Helvetica,Arial,sans-serif"><a href="{u}">The Weekly Drop — latest issue</a></body></html>')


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
                 f'<td valign="top" style="{cap}"><b>{E(t["label"].split(" / ", 1)[-1])}</b><br>{E(t["name"])} — {E(t["cw"])}<br>{E(t["price"])} — {E(t["date"])} — {E(t["where"])}'
                 f'<div style="font-size:11px;line-height:16px;color:#555555;text-transform:none;padding-top:4px;{F}">{E(t["why"])}</div>'
                 f'<div style="padding-top:6px;">{link(t["url"])}</div></td></tr></table></td></tr>')
    e.append(rule() + sp(64) + f'<tr><td style="{title}">IN THIS ISSUE</td></tr>' + sp(24))
    for a in issue["areas"]:
        n = sum(len(b["items"]) for b in a.get("brands", [])) + sum(len(b["items"]) for p in a.get("parts", []) for b in p.get("brands", []))
        tease = issue.get("teaser", {}).get(str(a["n"])) or ("Quiet week" if n == 0 else "")
        e.append(f'<tr><td style="border-top:1px solid #000000;padding:12px 0;{F}"><a href="{url}#area{a["n"]}" style="color:#000000;text-decoration:none;display:block;{cap}">'
                 f'<b>0{a["n"]}&nbsp;&nbsp;&nbsp;{E(a["title"])}</b>&nbsp;({n})<br><span style="color:#555555;">{E(tease)}</span></a></td></tr>')
    e.append(rule() + sp(64) + f'<tr><td style="{title}">COMING UP</td></tr>' + sp(24))
    e.append('<tr><td><table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;table-layout:fixed;">')
    rows = [r for c in issue["coming"] for r in c["rows"]][:5]
    for r in rows:
        e.append(f'<tr><td width="60" valign="top" style="width:60px;border-top:1px solid #000000;padding:8px 0;{cap}">{E(r["day"])}</td>'
                 f'<td valign="top" style="border-top:1px solid #000000;padding:8px 0;{cap}">{E(r["text"])}</td>'
                 f'<td width="60" valign="top" align="right" style="width:60px;border-top:1px solid #000000;padding:8px 0;text-align:right;{cap}">{link(r["url"])}</td></tr>')
    e.append('</table></td></tr>' + rule() + sp(56))
    e.append(f'<tr><td align="center" style="border-top:1px solid #000000;border-bottom:1px solid #000000;padding:22px 0;text-align:center;{F}">'
             f'<a href="{url}" style="color:#000000;text-decoration:underline;font-size:18px;font-weight:700;letter-spacing:0.3px;text-transform:uppercase;{F}">READ THE FULL ISSUE →</a></td></tr>')
    e.append(sp(56) + f'<tr><td align="center" style="text-align:center;font-size:10px;text-transform:uppercase;letter-spacing:0.5px;{F}">COMPILED BY CLAUDE — SOURCES LINKED ON EACH ITEM — PRICES &amp; DATES AS REPORTED</td></tr>' + sp(40))
    e.append('</table></td></tr></table></td></tr></table></body></html>')
    return "".join(e)


def main():
    issues = load()
    if not issues:
        open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(
            '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>The Weekly Drop</title><link rel="stylesheet" href="assets/style.css"></head><body><main style="margin:0 auto">'
            '<div class="mast"><h1>The Weekly Drop</h1><p>FOOTWEAR &amp; STREETWEAR</p></div>'
            '<p class="intro">Issue 01 arrives Monday, 7 December 2026.</p></main></body></html>')
        print("no issues yet")
        return
    os.makedirs(os.path.join(ROOT, "issues"), exist_ok=True)
    for i in issues:
        open(os.path.join(ROOT, "issues", f"{i['id']}.html"), "w", encoding="utf-8").write(page(i, issues))
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(index(issues[0]))
    open(os.path.join(ROOT, ".nojekyll"), "w").write("")
    if "--email" in sys.argv:
        iid = sys.argv[sys.argv.index("--email") + 1]
        issue = next(i for i in issues if i["id"] == iid)
        out = sys.argv[sys.argv.index("--email") + 2] if len(sys.argv) > sys.argv.index("--email") + 2 else f"/tmp/email-{iid}.html"
        open(out, "w", encoding="utf-8").write(email(issue))
        print("email:", out)
    print("built", len(issues), "issue(s); latest:", issues[0]["id"])


if __name__ == "__main__":
    main()
