#!/usr/bin/env python3
"""Generate the static pages for Independent Cardiff from businesses.json + collections.json.

Run after any data change:  python3 build.py
Writes: place/<id>/index.html, collections/index.html, collections/<id>/index.html,
        new/index.html, feed.xml, sitemap.xml
index.html (the searchable directory) is hand-written and is not touched.
"""
import json, re, shutil, pathlib, datetime
from html import escape as h
from urllib.parse import quote

ROOT = pathlib.Path(__file__).parent
D = json.loads((ROOT / "businesses.json").read_text())
C = json.loads((ROOT / "collections.json").read_text())["collections"]
META, BIZ = D["meta"], D["businesses"]
SITE = META["site"].rstrip("/")
CATS, FEATS = META["categories"], META.get("features", {})
BY_ID = {b["id"]: b for b in BIZ}
REPO = "https://github.com/LobsterDM/Independent-Cardiff"
SUGGEST_GH = REPO + "/issues/new?template=suggest-business.yml"
SUGGEST_CFG = META.get("suggest", {})
SCHEMA_TYPE = {"restaurant": "Restaurant", "cafe": "CafeOrCoffeeShop", "bar": "BarOrPub", "pub": "BarOrPub", "retail": "Store",
               "takeaway": "FoodEstablishment", "food-shop": "Store", "venue": "EntertainmentBusiness",
               "hair-beauty": "HealthAndBeautyBusiness", "repairs": "LocalBusiness", "pets": "LocalBusiness", "accommodation": "LodgingBusiness"}

# Basic sanity checks so a bad edit fails loudly instead of publishing broken pages.
ids = [b["id"] for b in BIZ]
assert len(ids) == len(set(ids)), "duplicate business id"
for b in BIZ:
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", b["id"]), f"bad id {b['id']}"
    assert b["categories"] and all(c in CATS for c in b["categories"]), f"bad category in {b['id']}"
    assert all(f in FEATS for f in b.get("features", [])), f"unknown feature in {b['id']}"
assert {c for g in META.get("groups", {}).values() for c in g["categories"]} == set(CATS), "every category must sit in exactly one group"
for c in C:
    missing = [i for i in c["items"] if i not in BY_ID]
    assert not missing, f"collection {c['id']} references unknown ids {missing}"

def nice_date(s):
    d = datetime.date.fromisoformat(s)
    return f"{d.day} {d:%B %Y}"

def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")

def safe_url(u):
    return u if isinstance(u, str) and re.match(r"https?://", u) else ""

def ext(url, label, name):
    return f'<a href="{h(url)}" target="_blank" rel="noopener">{label}<span class="sr"> for {h(name)} (opens in a new tab)</span></a>'

def page(*, title, desc, path, depth, current, body, ld=None, extra_head=""):
    up = "../" * depth
    nav = [("Directory", up or "./", "home"), ("Collections", f"{up}collections/", "collections"),
           ("Recently added", f"{up}new/", "new"), ("Suggest a business", f"{up}suggest/", "suggest")]
    nav_html = "".join(
        f'<li><a href="{h(u)}"{" aria-current=page" if k == current else ""}>{t}</a></li>'
        for t, u, k in nav)
    ld_html = f'<script type="application/ld+json">{jsonld(ld)}</script>' if ld else ""
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)}</title>
<meta name="description" content="{h(desc)}">
<link rel="canonical" href="{SITE}{path}">
<meta property="og:title" content="{h(title)}"><meta property="og:description" content="{h(desc)}">
<meta property="og:url" content="{SITE}{path}"><meta property="og:type" content="website"><meta property="og:site_name" content="Independent Cardiff">
<link rel="alternate" type="application/rss+xml" title="Independent Cardiff: recently added" href="{SITE}/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;800&family=Barlow:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/site.css">
{ld_html}
{extra_head}
<script data-goatcounter="https://independentcardiff.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="brand" href="{up or './'}">Independent Cardiff</a>
<nav aria-label="Main"><ul class="nav">{nav_html}</ul></nav></div></header>
<main id="main" tabindex="-1"><div class="wrap">
{body}
</div></main>
<footer><div class="wrap">
<p>A directory of Cardiff's local independents. No chains, no ratings. Listings last reviewed {nice_date(META['updated'])}.</p>
<p>Site built and looked after by <a href="https://russelldavies.studio" target="_blank" rel="noopener">Russell Davies Studio<span class="sr"> (opens in a new tab)</span></a>: low-cost websites, maintenance and hosting for small businesses.</p>
</div></footer>
</body>
</html>
"""

def card(b, up, extra=""):
    cats = ", ".join(CATS[c] for c in b["categories"])
    return (f'<li><h3><a href="{up}place/{h(b["id"])}/">{h(b["name"])}</a></h3>'
            f'<p class="meta">{h(cats)} · {h(b["area"])}</p>{extra}<p>{h(b["description"])}</p></li>')

def write(rel, html):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html)

# Clean generated folders so deleted businesses/collections disappear.
for d in ("place", "collections", "new", "suggest"):
    shutil.rmtree(ROOT / d, ignore_errors=True)

in_coll = {}
for c in C:
    for i in c["items"]:
        in_coll.setdefault(i, []).append(c)

# ---- Business pages ----
for b in BIZ:
    up = "../../"
    name = b["name"]
    cats = "".join(f'<li class="cat">{h(CATS[c])}</li>' for c in b["categories"])
    mapurl = "https://www.google.com/maps/search/?api=1&query=" + quote(f"{name}, {b['address']}")
    links = [ext(mapurl, "Map and directions", name)]
    if safe_url(b.get("website")): links.append(ext(b["website"], "Website", name))
    if b.get("instagram"):
        links.append(ext("https://www.instagram.com/" + quote(b["instagram"].lstrip("@")) + "/", "Instagram", name))
    facts = f'<dt>Address</dt><dd>{h(b["address"])}</dd><dt>Area</dt><dd><a href="{up}?area={quote(b["area"])}">{h(b["area"])}</a></dd>'
    if b.get("phone"):
        facts += f'<dt>Phone</dt><dd><a href="tel:{h(re.sub(r"[^0-9+]", "", b["phone"]))}">{h(b["phone"])}</a></dd>'
    if b.get("features"):
        facts += "<dt>Good to know</dt><dd>" + ", ".join(h(FEATS[f]) for f in b["features"]) + "</dd>"
    facts += "<dt>Links</dt><dd>" + " · ".join(links) + "</dd>"
    tags = "".join(f'<li><a href="{up}?tag={quote(t)}"><span class="sr">More places tagged </span>{h(t)}</a></li>' for t in b.get("tags", []))
    body = f"""<nav aria-label="Breadcrumb"><ol class="crumbs"><li><a href="{up}">Directory</a></li><li><a href="{up}?area={quote(b['area'])}">{h(b['area'])}</a></li><li aria-current="page">{h(name)}</li></ol></nav>
<h1 class="title">{h(name)}</h1>
<ul class="cats" aria-label="Categories">{cats}</ul>
<p class="lede">{h(b['description'])}</p>
<dl class="facts">{facts}</dl>"""
    if tags:
        body += f'<h2 class="sec">Tags</h2><ul class="tags">{tags}</ul>'
    if b["id"] in in_coll:
        body += '<h2 class="sec">Part of</h2><ul class="cards">' + "".join(
            f'<li><h3><a href="{up}collections/{c["id"]}/">{h(c["title"])}</a></h3><p>{h(c["intro"])}</p></li>' for c in in_coll[b["id"]]) + "</ul>"
    same = [x for x in BIZ if x["area"] == b["area"] and x["id"] != b["id"]]
    same.sort(key=lambda x: (not set(x["categories"]) & set(b["categories"]), x["name"]))
    if same:
        body += f'<h2 class="sec">More in {h(b["area"])}</h2><ul class="cards">' + "".join(card(x, up) for x in same[:6]) + "</ul>"
    body += (f'<p class="note">Has {h(name)} closed, moved or changed? '
             f'<a href="{up}suggest/?correct={h(b["id"])}">Tell us about a correction</a>.</p>')
    pc = re.search(r"CF\d{1,2} ?\d[A-Z]{2}", b["address"])
    ld = {"@context": "https://schema.org", "@type": [SCHEMA_TYPE[c] for c in b["categories"]],
          "name": name, "description": b["description"], "url": f"{SITE}/place/{b['id']}/",
          "address": {"@type": "PostalAddress", "streetAddress": b["address"], "addressLocality": "Cardiff",
                      "addressCountry": "GB", **({"postalCode": pc.group(0)} if pc else {})},
          "keywords": ", ".join(b.get("tags", []))}
    same_as = [u for u in [safe_url(b.get("website")),
               ("https://www.instagram.com/" + b["instagram"].lstrip("@") + "/") if b.get("instagram") else ""] if u]
    if same_as: ld["sameAs"] = same_as
    if b.get("phone"): ld["telephone"] = b["phone"]
    cats_txt = " and ".join(CATS[c].lower() for c in b["categories"])
    write(f"place/{b['id']}/index.html", page(
        title=f"{name}, {b['area']} | Independent Cardiff",
        desc=f"{name}: independent {cats_txt} in {b['area']}, Cardiff. {b['description']}"[:300],
        path=f"/place/{b['id']}/", depth=2, current=None, body=body, ld=ld))

# ---- Collections ----
idx = '<h1 class="title">Collections</h1><p class="lede">Hand-picked routes and themes through Cardiff\'s independents. Every place listed is local and independent; none are ranked.</p><h2 class="sec">All collections</h2><ul class="cards">'
for c in C:
    idx += f'<li><h3><a href="{c["id"]}/">{h(c["title"])}</a></h3><p class="meta">{len(c["items"])} places</p><p>{h(c["intro"])}</p></li>'
    items = "".join(
        f'<li><h3><a href="../../place/{h(i)}/">{h(BY_ID[i]["name"])}</a></h3>'
        f'<p class="meta">{h(BY_ID[i]["address"])}</p><p>{h(BY_ID[i]["description"])}</p></li>' for i in c["items"])
    body = (f'<nav aria-label="Breadcrumb"><ol class="crumbs"><li><a href="../../">Directory</a></li><li><a href="../">Collections</a></li><li aria-current="page">{h(c["title"])}</li></ol></nav>'
            f'<h1 class="title">{h(c["title"])}</h1><p class="lede">{h(c["intro"])}</p>'
            f'<h2 class="sec">{len(c["items"])} places</h2><ol class="steps">{items}</ol>')
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": c["title"], "description": c["intro"],
          "itemListElement": [{"@type": "ListItem", "position": n + 1, "url": f"{SITE}/place/{i}/", "name": BY_ID[i]["name"]}
                              for n, i in enumerate(c["items"])]}
    write(f"collections/{c['id']}/index.html", page(title=f"{c['title']} | Independent Cardiff", desc=c["intro"],
          path=f"/collections/{c['id']}/", depth=2, current="collections", body=body, ld=ld))
idx += "</ul>"
write("collections/index.html", page(title="Collections | Independent Cardiff",
      desc="Hand-picked routes and themes through Cardiff's independent shops, food and drink, venues and services.",
      path="/collections/", depth=1, current="collections", body=idx))

# ---- Recently added ----
recent = sorted(BIZ, key=lambda b: (b["added"], b["name"]), reverse=True)
groups = {}
for b in recent:
    groups.setdefault(b["added"], []).append(b)
body = ('<h1 class="title">Recently added</h1><p class="lede">The newest independents in the directory. '
        'Follow along with the <a href="../feed.xml">RSS feed</a>.</p>')
for n, (d, bs) in enumerate(groups.items()):
    if n == 6: break
    label = f"Added {nice_date(d)}" + (" (launch)" if d == META.get("launched") else "")
    body += f'<h2 class="sec">{h(label)}</h2><ul class="cards">' + "".join(card(b, "../") for b in sorted(bs, key=lambda x: x["name"])) + "</ul>"
write("new/index.html", page(title="Recently added | Independent Cardiff",
      desc="The newest local independents added to the Independent Cardiff directory.",
      path="/new/", depth=1, current="new", body=body))

# ---- Suggest / correct form ----
SUGGEST_JS = (ROOT / "assets" / "suggest.js").read_text()
if SUGGEST_CFG.get("endpoint") and SUGGEST_CFG.get("turnstileSiteKey"):
    opts = "".join(f'<option value="{h(b["id"])}">{h(b["name"])} ({h(b["area"])})</option>'
                   for b in sorted(BIZ, key=lambda x: x["name"].lower()))
    cats = "".join(f'<label class="opt"><input type="checkbox" name="categories" value="{h(c)}"> <span>{h(c)}</span></label>'
                   for c in ["Shop / retail", "Food shop or producer", "Restaurant", "Café", "Bar", "Pub", "Takeaway", "Music or arts venue", "Hair & beauty", "Repairs or services", "Pets or vets", "Hotel, B&B or guest house"])
    changes = "".join(f'<option>{h(c)}</option>' for c in ["It has closed", "It has moved", "Details are wrong", "It is part of a chain", "Something else"])
    body = f"""<h1 class="title">Suggest a business</h1>
<p class="lede">Know a local independent business in Cardiff that should be listed, from shops and cafés to pubs, venues and repairers? Or spotted something out of date? Tell us here. You don't need an account.</p>
<div id="summary" class="errsum" tabindex="-1" hidden></div>
<form id="sform" class="form" novalidate data-endpoint="{h(SUGGEST_CFG['endpoint'])}">
<fieldset><legend>What would you like to do?</legend>
<label class="opt"><input type="radio" name="kind" value="suggestion" checked> <span>Suggest a new business</span></label>
<label class="opt"><input type="radio" name="kind" value="correction"> <span>Correct an existing listing</span></label></fieldset>
<div id="f-suggestion">
<div class="field" id="w-name"><label class="lab" for="name">Business name <span class="req">(required)</span></label><p class="err" id="name-err" hidden></p><input type="text" id="name" maxlength="120" autocomplete="off"></div>
<fieldset class="field" id="w-categories" aria-describedby="categories-hint"><legend>What kind of business is it? <span class="req">(required)</span></legend><span class="hint" id="categories-hint">Choose all that apply.</span><p class="err" id="categories-err" hidden></p>{cats}</fieldset>
<div class="field" id="w-address"><label class="lab" for="address">Address or street <span class="req">(required)</span></label><span class="hint" id="address-hint">As much as you know, for example "Albany Road, Roath".</span><p class="err" id="address-err" hidden></p><input type="text" id="address" maxlength="200" autocomplete="off" aria-describedby="address-hint"></div>
<div class="field"><label class="lab" for="link">Website or social media <span class="req">(optional)</span></label><input type="url" id="link" maxlength="300" inputmode="url" autocomplete="off"></div>
<div class="field"><label class="lab" for="about">What's it like? <span class="req">(optional)</span></label><span class="hint" id="about-hint">A line or two on what they sell or serve.</span><textarea id="about" maxlength="1500" aria-describedby="about-hint"></textarea></div>
<div class="field" id="w-independent"><p class="err" id="independent-err" hidden></p><label class="opt"><input type="checkbox" id="independent"> <span>As far as I know, this business is locally owned and not part of a chain. <span class="req">(required)</span></span></label></div>
</div>
<div id="f-correction" hidden>
<div class="field" id="w-business"><label class="lab" for="business">Which business? <span class="req">(required)</span></label><p class="err" id="business-err" hidden></p><select id="business"><option value="">Choose a business</option>{opts}</select></div>
<div class="field" id="w-change"><label class="lab" for="change">What's changed? <span class="req">(required)</span></label><p class="err" id="change-err" hidden></p><select id="change"><option value="">Choose one</option>{changes}</select></div>
<div class="field" id="w-details"><label class="lab" for="details">Details <span class="req">(required)</span></label><span class="hint" id="details-hint">What should it say instead? A link to a source helps us check.</span><p class="err" id="details-err" hidden></p><textarea id="details" maxlength="2000" aria-describedby="details-hint"></textarea></div>
</div>
<div class="hp" aria-hidden="true"><label for="company">Leave this field empty</label><input type="text" id="company" tabindex="-1" autocomplete="off"></div>
<div class="field" id="w-robot" tabindex="-1"><p class="lab" id="robot-label">Quick check that you're a person</p><p class="err" id="robot-err" hidden></p><div class="cf-turnstile" data-sitekey="{h(SUGGEST_CFG['turnstileSiteKey'])}" data-theme="auto" data-language="en-GB"></div><script>if(innerWidth<380)document.querySelector('.cf-turnstile').dataset.size='compact'</script></div>
<p class="privacy">What you send is posted publicly in our project's GitHub repository so we can keep track of it. Please don't include personal details. Every suggestion is checked before it's listed.</p>
<button type="submit" id="send">Send</button>
<p id="status" role="status"></p>
</form>
<div id="done" class="done" hidden><h2 tabindex="-1" id="done-h">Thank you</h2><p id="done-msg"></p><p><a href="./">Send another</a> · <a href="../">Back to the directory</a></p></div>
<script>{SUGGEST_JS}</script>"""
    extra = '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>'
else:
    body = f"""<h1 class="title">Suggest a business</h1>
<p class="lede">Know a local independent business in Cardiff that should be listed, or spotted something out of date?</p>
<p class="note">Our new suggestion form is being set up. For now, please <a href="{h(SUGGEST_GH)}" target="_blank" rel="noopener">suggest a business on GitHub<span class="sr"> (opens in a new tab)</span></a> or <a href="{h(REPO + '/issues/new?template=correction.yml')}" target="_blank" rel="noopener">report a correction<span class="sr"> (opens in a new tab)</span></a>.</p>"""
    extra = ""
write("suggest/index.html", page(title="Suggest a business | Independent Cardiff",
      desc="Suggest a local independent business in Cardiff for the directory, or report a correction.",
      path="/suggest/", depth=1, current="suggest", body=body, extra_head=extra))

# ---- RSS ----
def rfc822(s):
    return datetime.datetime.fromisoformat(s + "T09:00:00+00:00").strftime("%a, %d %b %Y %H:%M:%S +0000")
items = "".join(
    f"<item><title>{h(b['name'])} ({h(b['area'])})</title><link>{SITE}/place/{b['id']}/</link>"
    f"<guid isPermaLink=\"true\">{SITE}/place/{b['id']}/</guid><pubDate>{rfc822(b['added'])}</pubDate>"
    f"<description>{h(b['description'])}</description></item>" for b in recent[:40])
(ROOT / "feed.xml").write_text(
    f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
    f"<title>Independent Cardiff: recently added</title><link>{SITE}/</link>"
    f'<atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>'
    f"<description>New local independent shops, food and drink, venues and services in Cardiff.</description>"
    f"<language>en-gb</language><lastBuildDate>{rfc822(META['updated'])}</lastBuildDate>{items}</channel></rss>\n")

# ---- Sitemap ----
urls = [("/", META["updated"]), ("/collections/", META["updated"]), ("/new/", META["updated"]), ("/suggest/", META["updated"])]
urls += [(f"/collections/{c['id']}/", META["updated"]) for c in C]
urls += [(f"/place/{b['id']}/", b.get("checked", b["added"])) for b in BIZ]
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n")

print(f"Built {len(BIZ)} business pages, {len(C)} collections, recently added, feed.xml, sitemap.xml")
