#!/usr/bin/env python3
"""Build AC2Car.com from site/ into an output folder.

Usage: python3 tools/build.py <new or previously built output folder>
Needs only Python 3. Links are relative, so the site works at any address.
"""
import glob, html, json, os, re, shutil, sys
from datetime import date

OUT = sys.argv[1]
SITE = "https://ac2car.com"
MARK = ".built-by-build-py"
if os.path.exists(OUT):
    if not os.path.exists(f"{OUT}/{MARK}"):
        sys.exit(f"{OUT} was not made by this script; choose another folder")
    shutil.rmtree(OUT)
shutil.copytree("site/static", OUT)
open(f"{OUT}/{MARK}", "w").close()
open(f"{OUT}/.nojekyll", "w").close()   # keep files whose names start with "_"

NAV = [("detailed-information/", "How It Works"), ("build/", "Build a Track"), ("gallery/", "Our Tracks"),
       ("questions/", "Questions"), ("posts/", "Blog")]
# the detailed building guides, in reading order; they sit under "Build a Track"
GUIDES = [("electrical/", "Electrical"), ("track-building/", "Track Building"), ("lane-changing/", "Lane Changing")]
esc = lambda s: html.escape(s, quote=True)

def read(path):
    head, body = open(path, encoding="utf-8").read().split("\n", 1)
    return json.loads(head) | {"slug": os.path.basename(path)[:-5], "body": body}

def plain(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

def clip(t, n=170):
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"

def day(iso):
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"

urls = []
def write(url, title, content, desc="", head="", index=True):
    """url is '' for home or 'folder/'. '@/' in content means the site root."""
    current = "build/" if url in dict(GUIDES) else next((u for u, _ in NAV if url.startswith(u)), "posts/" if head == "post" else None)
    nav = "".join(f'<a href="@/{u}"{" aria-current=page" if u == current else ""}>{n}</a>' for u, n in NAV)
    robots = "" if index else '<meta name="robots" content="noindex">'
    doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">{robots}
<link rel="canonical" href="{SITE}/{url}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:image" content="{SITE}/photos/jimmys-northline-raceway/img_1446.webp">
<link rel="alternate" type="application/rss+xml" title="AC2Car" href="@/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Jost:wght@400;500;600&display=swap">
<link rel="stylesheet" href="@/style.css">
<script src="@/site.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap">
<a class="logo" href="@/"><img src="@/logo.png" width="328" height="82" alt="AC2Car home"></a>
<button class="menu" type="button" aria-expanded="false" aria-controls="nav">Menu</button>
<nav class="nav" id="nav" aria-label="Main">{nav}</nav>
</div></header>
<main id="main">
{content}
</main>
<footer class="bottom"><div class="wrap">
<p>AC2Car.com, the home of AC2Car racing</p>
<nav aria-label="More"><a href="@/testimonials/">Testimonials</a><a href="@/contact-us/">Contact</a><a href="@/search/">Search</a><a href="@/feed.xml">RSS</a><a href="https://github.com/racerx/AC2Car">GitHub</a></nav>
</div></footer>
</body>
</html>
'''
    up = "../" * url.count("/")
    doc = doc.replace('"@/"', f'"{up or "./"}"').replace("@/", up)
    os.makedirs(f"{OUT}/{url}", exist_ok=True)
    with open(f"{OUT}/{url}index.html", "w", encoding="utf-8") as fh:
        fh.write(doc)
    if index: urls.append(url)

def titlebar(h1, sub=""):
    return f'<div class="title"><div class="wrap"><h1>{h1}</h1>{f"<p>{sub}</p>" if sub else ""}</div></div>'

pages = {p["slug"]: p for p in map(read, sorted(glob.glob("site/content/pages/*.html")))}
posts = sorted(map(read, glob.glob("site/content/posts/*.html")), key=lambda p: (p["date"], p["slug"]), reverse=True)
galleries = json.load(open("site/content/galleries.json", encoding="utf-8"))
search = []

def guide_nav(url):
    if url not in dict(GUIDES): return ""
    return 'Part of <a href="@/build/">Build a track</a>. Guides: ' + ", ".join(
        f"<b>{n}</b>" if u == url else f'<a href="@/{u}">{n}</a>' for u, n in GUIDES)

# ---------- information pages ----------
for slug, p in pages.items():
    if slug in ("about", "detailed-information"): continue   # both are used inside other pages
    title, body = p["title"], p["body"]
    heads = []
    def anchor(m):
        key = re.sub(r"[^a-z0-9]+", "-", plain(m[1]).lower()).strip("-")
        heads.append((key, plain(m[1])))
        return f'<h2 id="{key}">{m[1]}</h2>'
    body = re.sub(r"<h2>(.*?)</h2>", anchor, body)
    toc = ""
    if len(heads) > 3:
        toc = '<nav aria-label="On this page"><b>On this page</b>' + "".join(f'<a href="#{k}">{esc(t)}</a>' for k, t in heads) + "</nav>"
    text = plain(re.sub(r"<figure.*?</figure>", "", p["body"], flags=re.S))
    write(f"{slug}/", f"{title} | AC2Car", titlebar(title, guide_nav(f"{slug}/")) +
          f'<div class="wrap page{" toc" if toc else ""}"><div class="prose">{body}</div>{toc}</div>', p.get("description") or clip(text))
    search.append({"url": f"{slug}/", "title": title, "text": text})

# ---------- blog ----------
allcats = sorted({tuple(c) for p in posts for c in p["categories"]}, key=lambda c: c[1])
alltags = sorted({tuple(t) for p in posts for t in p["tags"]}, key=lambda t: t[1])

def listing(url, title, items, current=None):
    cats = '<ul class="filter">' + f'<li><a href="@/posts/"{"" if current else " aria-current=page"}>All</a></li>' + "".join(
        f'<li><a href="@/category/{s}/"{" aria-current=page" if s == current else ""}>{esc(n)}</a></li>' for s, n in allcats) + "</ul>"
    rows = "".join(f'<li><a href="@/{p["slug"]}/">{esc(p["title"])}</a><p>{day(p["date"])}</p></li>' for p in items)
    write(url, f"{title} | AC2Car", titlebar(esc(title)) + f'<div class="wrap page"><div>{cats}<ul class="list">{rows}</ul></div></div>',
          f"{title}: news, questions and answers from the AC2Car track builders.")

listing("posts/", "Blog", posts)
for s, n in allcats: listing(f"category/{s}/", n, [p for p in posts if [s, n] in p["categories"]], s)
for s, n in alltags: listing(f"tag/{s}/", f"Posts tagged {n}", [p for p in posts if [s, n] in p["tags"]], "-")
for p in posts:
    links = ", ".join(f'<a href="@/category/{s}/">{esc(n)}</a>' for s, n in p["categories"])
    tags = ", ".join(f'<a href="@/tag/{s}/">{esc(n)}</a>' for s, n in p["tags"])
    talk = ""
    if p["comments"]:
        talk = "<h2>Comments</h2>" + "".join(f'<div class="comment"><b>{esc(c["name"])}</b>, {day(c["date"])}{c["html"]}</div>' for c in p["comments"])
    text = plain(re.sub(r"<figure.*?</figure>", "", p["body"], flags=re.S)) or p["title"]
    write(p["slug"] + "/", f'{p["title"]} | AC2Car', titlebar(esc(p["title"]), f'{day(p["date"])} in {links}') +
          f'<div class="wrap page"><article class="prose">{p["body"]}{talk}{f"<p class=meta>Tags: {tags}</p>" if tags else ""}</article></div>', clip(text), head="post")
    search.append({"url": p["slug"] + "/", "title": p["title"], "text": text})

# ---------- galleries ----------
FACT = {"jimmys-northline-raceway": "Runs 8 cars", "daves-legends-international-raceway": "Runs 6 cars", "james-white-lake-formula-1-ring": "Four lanes, 140 feet each"}
def facts(g):
    return '<dl class="facts">' + "".join(f"<div><dt>{esc(t)}</dt><dd>{esc(n)}</dd></div>" for n, t in g["facts"]) + "</dl>"
def corners(g):
    return '<ul class="corners">' + "".join(f"<li>{esc(c)}</li>" for c in g["corners"]) + "</ul>"
rows = "".join(f'''<section class="track"><a class="pic" href="@/gallery/{g["slug"]}/" tabindex="-1" aria-hidden="true"><img src="@/photos/{g["slug"]}/{g["cover"]}.webp" alt="" width="640" height="427"></a>
<div><h2><a href="@/gallery/{g["slug"]}/">{esc(g["title"])}</a></h2>{facts(g)}<p>{esc(clip(g["story"][0], 230))}</p><p><a href="@/gallery/{g["slug"]}/">See {len(g["photos"])} photos and read the story</a></p></div></section>''' for g in galleries)
write("gallery/", "Our Tracks | AC2Car", '<div class="lead slim"><div class="wrap"><h1>Our tracks</h1><p>Three home tracks built with AC2Car, full of corners borrowed from real circuits.</p></div></div>'
      f'<div class="wrap tracklist">{rows}</div>', "Photos and stories from three AC2Car tracks.")
for k, g in enumerate(galleries):
    base, size_of, i = f'@/photos/{g["slug"]}/', {n: (w, h) for n, w, h in g["photos"]}, 0
    assert sorted(size_of) == sorted(n for _, names in g["groups"] for n in names), f'{g["slug"]}: each photo must be in one group'
    album = ""
    for title, names in g["groups"]:
        pics = ""
        for n in names:
            i += 1
            w, h = size_of[n]
            pics += (f'<a href="{base}{n}.webp" data-zoom="{esc(title)}" style="--r:{w/h:.3f}"><img src="{base}{n}-s.webp" srcset="{base}{n}-s.webp {min(400, round(400*w/h)) if w >= h else 300}w, {base}{n}.webp {w}w" '
                     f'sizes="(max-width:44rem) 50vw, 24rem" alt="{esc(g["title"])}: {esc(title.lower())}, photo {i}" width="{w}" height="{h}" loading="lazy"></a>')
        album += f"<h3>{esc(title)}</h3><div class=rows>{pics}</div>"
    story = "".join(f"<p>{esc(p)}</p>" for p in g["story"])
    pw, ph = size_of[g["plan"]]
    others = "".join(f'<a href="@/gallery/{o["slug"]}/"><img src="@/photos/{o["slug"]}/{o["cover"]}.webp" alt="" width="640" height="427" loading="lazy"><span>{esc(o["title"])}<small>{FACT[o["slug"]]}</small></span></a>' for o in galleries if o is not g)
    write(f'gallery/{g["slug"]}/', f'{g["title"]} | AC2Car', f'''<div class="hero"><img src="{base}{g["cover"]}.webp" alt="" width="{size_of[g["cover"]][0]}" height="{size_of[g["cover"]][1]}">
<div><h1>{esc(g["title"])}</h1>{facts(g)}<div class="buttons"><a class="button" href="#photos">See {len(g["photos"])} photos</a><a class="button line" href="#story">Read the story</a></div></div></div>
<section class="band white" id="story"><div class="wrap story"><div class="prose"><h2>The story of the track</h2>{story}</div>
<aside><h3>Corners to look for</h3>{corners(g)}<a href="{base}{g["plan"]}.webp"><img src="{base}{g["plan"]}.webp" alt="The layout of {esc(g["title"])}" width="{pw}" height="{ph}" loading="lazy"></a></aside></div></section>
<section class="band dark" id="photos"><div class="wrap wide"><h2>Photos</h2>{album}</div></section>
<div class="tracks pair">{others}</div>''', clip(g["story"][0]))
    search.append({"url": f'gallery/{g["slug"]}/', "title": g["title"], "text": " ".join(g["story"])})

# ---------- home ----------
def road(y, inches, slots, label):
    """A strip of track drawn to scale: 15 units to the inch."""
    k = 15
    out = [f'<rect x="0" y="{y}" width="560" height="{inches*k}" fill="#3a3d40"/>',
           f'<path d="M0 {y+1}H560M0 {y+inches*k-1}H560" stroke="#fff" stroke-width="2"/>']
    for s in slots:
        c = y + s * k
        out.append(f'<path d="M0 {c-3}H560M0 {c+3}H560" stroke="#d98a55" stroke-width="3.4"/><path d="M0 {c}H560" stroke="#000" stroke-width="2"/>')
    out.append(f'<text x="0" y="{y-12}" fill="currentColor" font-size="22" font-weight="600">{label}</text>')
    return "".join(out)
def slots(n):
    """Slot centers in inches for a 1/32 road with n slots, from Drawing 1."""
    one = [1.5 + 0.0625 + i for i in range(n // 2)]            # 1/8 slot + 7/8 gap = 1 inch apart
    width = 2 * 1.5 + 2.75 + n * 0.125 + (n - 2) * 0.875
    return width, one + [width - x for x in reversed(one)]
s2 = [2.125 + 3.25 * i for i in range(4)]
diagram = ('<svg class="scale" viewBox="0 0 560 420" role="img" aria-label="Two strips of track at the same scale. AC2Car is 8 inches wide, a conventional track is 14 inches wide.">'
           + road(34, 8, slots(4)[1], "AC2Car: 8 inches") + road(204, 14, s2, "Conventional: 14 to 16 inches") + "</svg>")
y, strips = 34, ""
for n in (4, 6, 8):
    w, c = slots(n)
    strips += road(y, w, c, f"{n} cars: {w:g} inches")
    y += w * 15 + 52
roads = f'<svg class="scale" viewBox="0 0 560 {y-50:g}" role="img" aria-label="Roads for 4, 6 and 8 cars at the same scale. Each has two groups of slots with a passing gap in the middle.">{strips}</svg>'

def wave():
    """Two swings of AC: the upper half powers car A, the lower half car B."""
    import math
    pts = [(40 + i * 2.4, 150 - 95 * math.sin(i / 200 * 4 * math.pi)) for i in range(201)]
    line = lambda ps: "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in ps)
    out = '<path d="M40 150H520" stroke="#8b8f92" stroke-width="2"/>'
    for k in range(4):
        half = pts[k * 50:k * 50 + 51]
        out += f'<path d="{line(half)}Z" fill="{("#ee6c1f", "#2b7fa8")[k % 2]}"/>'
    out += f'<path d="{line(pts)}" fill="none" stroke="currentColor" stroke-width="3"/>'
    out += '<g font-size="22" font-weight="600"><text x="100" y="38" text-anchor="middle" fill="#a8430a">Car A</text><text x="220" y="280" text-anchor="middle" fill="#1f6486">Car B</text><text x="340" y="38" text-anchor="middle" fill="#a8430a">Car A</text><text x="460" y="280" text-anchor="middle" fill="#1f6486">Car B</text></g>'
    return f'<svg class="scale" viewBox="20 10 520 285" role="img" aria-label="A wave of alternating current. The upper halves power car A and the lower halves power car B.">{out}</svg>'

def loop():
    """One lane seen from above: two slots around the track that meet before the lane changer."""
    outer = "M330 326H440A110 133 0 0 0 440 60H120A110 133 0 0 0 120 326H170C190 326 195 300 215 300H270C300 300 300 326 330 326Z"
    inner = "M330 274H440A58 81 0 0 0 440 112H120A58 81 0 0 0 120 274H170C190 274 195 300 215 300H270C300 300 300 274 330 274Z"
    both = lambda c, w: f'<path d="{outer}" fill="none" stroke="{c}" stroke-width="{w}"/><path d="{inner}" fill="none" stroke="{c}" stroke-width="{w}"/>'
    car = lambda fill, path, d, name: (f'<g><rect x="-17" y="-9" width="34" height="18" rx="5" fill="{fill}"/><rect x="-6" y="-7" width="11" height="14" rx="3" fill="#fff" opacity=".75"/>'
                                       f'<animateMotion dur="{d}" repeatCount="indefinite" rotate="auto" path="{path}"/></g>')
    road_ = '<path d="M120 86H440A84 107 0 0 1 440 300H120A84 107 0 0 1 120 86Z" fill="none" stroke="#3a3d40" stroke-width="92"/>'
    return ('<svg class="scale loop" viewBox="-30 20 620 375" role="img" aria-label="A lane with two slots, one on the outside of the road and one on the inside. They join at the lane changer, where each driver picks a side.">'
            + road_ + both("#d98a55", 9) + both("#000", 3) + '<circle cx="270" cy="300" r="9" fill="#fff" stroke="#ee6c1f" stroke-width="5"/>'
            + car("#ee6c1f", outer, "9s", "A") + car("#4aa8d4", inner, "8s", "B")
            + '<g font-size="21" font-weight="600" fill="currentColor" text-anchor="middle"><text x="280" y="186">Inside or outside?</text><text x="280" y="212">You pick every lap</text><text x="270" y="384">Lane changer</text></g></svg>')

strip = "".join(f'<a href="@/gallery/{g["slug"]}/"><img src="@/photos/{g["slug"]}/{g["cover"]}.webp" alt="" width="640" height="427"><span>{esc(g["title"])}<small>{FACT[g["slug"]]}</small></span></a>' for g in galleries)
PLANS = [("track-wiring", "Track wiring"), ("car-wiring", "Car wiring"), ("slot-spacing", "Slot spacing, drawing 1"),
         ("router-base", "Router base, drawing 2"), ("vertical-lane-changers", "Vertical lane changers"), ("lap-counter", "Lap counter")]
def size(f):
    b = os.path.getsize(f"site/static/plans/{f}.pdf")
    return f"{b/1e6:.1f} MB" if b > 1e6 else f"{round(b/1e3)} KB"
plans = "".join(f'<li><a href="@/plans/{f}.pdf"><img src="@/plans/{f}.jpg" alt="" width="480" height="360" loading="lazy"><b>{t}</b><span>PDF, {size(f)}</span></a></li>' for f, t in PLANS)
recent = "".join(f'<li><a href="@/{p["slug"]}/">{esc(p["title"])}</a><p>{day(p["date"])}</p></li>' for p in posts[:4])
FREEP = "https://www.freep.com/picture-gallery/news/local/michigan/detroit/2022/03/31/dearborn-man-has-one-largest-slot-car-tracks-country/7208230001/"
write("", "AC2Car: A system for realistic racing with passing for scale models", f'''
<div class="tracks">{strip}</div>
<div class="lead"><div class="wrap">
<h1>AC2Car: A system for realistic racing with passing for scale models</h1>
</div>
<div class="rails" aria-hidden="true"></div>
<div class="wrap">
<p>AC2Car doubles the number of regular slot cars you can race on a home track, each with its own controller. You can build it yourself at home, with a bit of ingenuity and very little expense.</p>
<div class="buttons"><a class="button" href="@/detailed-information/">See how it works</a><a class="button line" href="@/build/">Build a track</a></div>
</div></div>
<section class="band white"><div class="wrap"><h2>How it works</h2><div class="three">
<div>{wave()}<h3>Two drivers share a lane</h3><p>A train transformer and a few diodes give each car its own half of the power. You don’t need digital cars.</p></div>
<div>{loop()}<h3>Pick your side every lap</h3><p>Press a button at the lane changer to take the inside, or stay outside. That is how you pass.</p></div>
<div>{diagram}<h3>Fit almost twice the track</h3><p>The narrower road leaves room for almost double the length of track in the same space.</p></div>
</div><p class="more"><a href="@/detailed-information/">Read the full explanation, with a comparison table</a></p></div></section>
<section class="band"><div class="wrap"><h2>Where to start</h2><div class="tiles start">
<a href="@/detailed-information/"><img src="@/images/d1.jpg" alt="" loading="lazy"><b>I’m new to this</b><span>What AC2Car is, how it compares and what it’s like to drive.</span></a>
<a href="@/build/"><img src="@/images/two.jpg" alt="" loading="lazy"><b>I want to build one</b><span>A parts list, six steps and all the plans.</span></a>
<a href="@/gallery/"><img src="@/photos/james-white-lake-formula-1-ring/march2009-overview-lr.webp" alt="" loading="lazy"><b>Show me the tracks</b><span>Photos and stories from three home tracks.</span></a>
<a href="@/questions/"><img src="@/images/dave-porsche.jpg" alt="" loading="lazy"><b>I have a question</b><span>Cars, transformers, controllers and racing.</span></a>
</div></div></section>
<section class="band white" id="plans"><div class="wrap"><h2>Plans and schematics</h2><ul class="plans">{plans}</ul></div></section>
<section class="band dark"><div class="wrap two">
<div><h2>A day with Jimmy Attard</h2><p>A short documentary about Jimmy’s Northline Raceway.</p><p><a href="{FREEP}">See Jimmy’s track in the Detroit Free Press</a></p></div>
<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/3TlExU8j984?rel=0" title="Video: A Day with Jimmy Attard" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>
</div></section>
<section class="band white"><div class="wrap"><h2>Why we built this site</h2><div class="prose columns">{pages["about"]["body"]}</div></div></section>
<section class="band dark"><div class="wrap"><blockquote>“AC2Car is VERY fun! It is like every one of my cars is a new car to learn to drive on this track.”<footer>Rob. <a href="@/testimonials/">Read more from drivers</a></footer></blockquote></div></section>
<section class="band"><div class="wrap"><h2>From the blog</h2><ul class="list">{recent}</ul><p><a href="@/posts/">All posts</a></p></div></section>
''', "A system for realistic racing with passing for scale models. Plans, schematics and track building advice for home racers.")
GUIDE = [("how-it-works", "detailed-information/", "How AC2Car works", "Two drivers share each lane with their own controllers, and every lane has two ways around the track. See how AC2Car works and how it compares."),
         ("build", "build/", "Build a track", "What you need to try AC2Car, six steps to a finished track, slot spacing, and all the plans and schematics."),
         ("questions", "questions/", "Questions", "Short answers about AC2Car cars, transformers, controllers, racing and building.")]
parts = {"wave": wave(), "loop": loop(), "roads": roads, "plans": plans, "original": re.sub(r"<(/?)h2>", r"<\1h3>", pages["detailed-information"]["body"])}
for name, url, title, desc in GUIDE:
    body = re.sub(r"\{\{(\w+)\}\}", lambda m: parts[m[1]], open(f"site/content/guide/{name}.html", encoding="utf-8").read())
    write(url, f"{title} | AC2Car", body, desc)
    search.append({"url": url, "title": title, "text": plain(re.sub(r"<(svg|figure).*?</\1>", "", body, flags=re.S))})
search.append({"url": "", "title": "Home", "text": plain(pages["about"]["body"])})

# old ?p= and ?page_id= links arrive at the home page
ids = json.load(open("site/content/old-ids.json"))
home = open(f"{OUT}/index.html", encoding="utf-8").read()
home = home.replace("</head>", "<script>(function(){var m=" + json.dumps(ids) + ",q=/[?&](?:p|page_id)=(\\d+)/.exec(location.search);if(q&&m[q[1]])location.replace(m[q[1]])})()</script>\n</head>", 1)
open(f"{OUT}/index.html", "w", encoding="utf-8").write(home)

# ---------- search, feed, sitemap ----------
write("search/", "Search | AC2Car", titlebar("Search") + '''<div class="wrap page"><div>
<form class="search" action="./"><input type="search" id="s" name="s" aria-label="Search the site"><button>Search</button></form>
<p id="status" role="status"></p><ul class="list" id="results"></ul></div></div>''', "Search AC2Car.com", index=False)
json.dump(search, open(f"{OUT}/search/index.json", "w", encoding="utf-8"), ensure_ascii=False)
items = "".join(f'<item><title>{esc(p["title"])}</title><link>{SITE}/{p["slug"]}/</link><guid>{SITE}/{p["slug"]}/</guid><pubDate>{date.fromisoformat(p["date"]):%a, %d %b %Y} 12:00:00 +0000</pubDate>'
                f'<description>{esc(clip(plain(p["body"]) or p["title"], 300))}</description></item>\n' for p in posts[:10])
open(f"{OUT}/feed.xml", "w", encoding="utf-8").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>AC2Car</title><link>{SITE}/</link><description>News and questions from the AC2Car track builders</description>\n{items}</channel></rss>\n')
open(f"{OUT}/sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}/{u}</loc></url>" for u in urls) + "</urlset>\n")

# ---------- page not found, and addresses from the WordPress site ----------
# GitHub Pages shows 404.html for any missing address, so the old addresses are
# sent on from there instead of each needing its own folder. First match wins.
MOVED = [[r"^(?:blog/)?wp-content/uploads/2009/03/" + old + r"\.pdf$", f"plans/{new}.pdf"] for old, new in (
             ("ac2cartrackwiring", "track-wiring"), ("ac2carcarwiring", "car-wiring"), ("ac2carlanespacing", "slot-spacing"),
             ("ac2carrouterbase", "router-base"), ("ac2carverticallanechange", "vertical-lane-changers"), ("AC2CarLapTimer", "lap-counter"))]
MOVED += [[r"^(?:blog/)?wp-content/uploads/\d+/\d+/([^/]+)$", "images/$1"],
          [r"^gallery/nggallery/all/(.+?)-click-to-view-gallery(?:/.*)?$", "gallery/$1/"],
          [r"^(how-to-make-dave-beaties-weathered-signs)/.+$", "$1/"],
          [r"^posts/(?:contact|contact-us)$", "contact-us/"],
          [r"^posts/(detailed-information|electrical|gallery|lane-changing|track-building)$", "$1/"],
          [r"^(?:posts/page/\d+|author/.+|20\d\d/\d\d(?:/page/\d+)?)$", "posts/"],
          [r"^contact$", "contact-us/"], [r"^about$", ""], [r"^feed$", "feed.xml"]]
open(f"{OUT}/404.html", "w", encoding="utf-8").write(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Page not found | AC2Car</title>
<script>(function(){{var p=location.pathname.replace(/^\\/+|(\\/index\\.html|\\/+)$/g,""),m={json.dumps(MOVED)};
for(var i=0;i<m.length;i++){{var r=new RegExp(m[i][0]);if(r.test(p)){{location.replace("/"+p.replace(r,m[i][1])+location.hash);return}}}}}})()</script>
</head><body style="background:#0b0b0c;color:#fff;font:1.25rem/1.6 Futura,system-ui,sans-serif;padding:10vh 8vw"><h1>We can’t find that page</h1><p><a style="color:#a7d3e8" href="{SITE}/">Go to the AC2Car home page</a></p></body></html>
''')
print(len(urls), "pages")
