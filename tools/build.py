#!/usr/bin/env python3
"""Build AC2Car.com from site/ into an output folder.

Usage: python3 tools/build.py <new or previously built output folder>
Needs only Python 3. Links are relative, so the site works at any address.
"""
import glob, html, json, os, posixpath, re, shutil, sys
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

UP = "@/blog/wp-content/uploads/2009/03/"
NAV = [("detailed-information/", "How It Works"), ("track-building/", "Track Building"), ("lane-changing/", "Lane Changing"),
       ("electrical/", "Electrical"), ("gallery/", "Our Tracks"), ("posts/", "Blog")]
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
    current = next((u for u, _ in NAV if url.startswith(u)), "posts/" if head == "post" else None)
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

def redirect(url, target):
    rel = posixpath.relpath("/" + target, "/" + url) + ("/" if target.endswith("/") or not target else "")
    os.makedirs(f"{OUT}/{url}", exist_ok=True)
    with open(f"{OUT}/{url}index.html", "w", encoding="utf-8") as fh:
        fh.write(f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Moved</title><link rel="canonical" href="{SITE}/{target}">'
                 f'<meta http-equiv="refresh" content="0; url={rel}"></head><body><a href="{rel}">This page has moved.</a></body></html>\n')

def titlebar(h1, sub=""):
    return f'<div class="title"><div class="wrap"><h1>{h1}</h1>{f"<p>{sub}</p>" if sub else ""}</div></div>'

pages = {p["slug"]: p for p in map(read, glob.glob("site/content/pages/*.html"))}
posts = sorted(map(read, glob.glob("site/content/posts/*.html")), key=lambda p: (p["date"], p["slug"]), reverse=True)
galleries = json.load(open("site/content/galleries.json", encoding="utf-8"))
search = []

# ---------- information pages ----------
NAMES = {"detailed-information": "How It Works"}
for slug, p in pages.items():
    if slug == "about": continue
    title, body, n = NAMES.get(slug, p["title"]), p["body"], 0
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
    write(f"{slug}/", f"{title} | AC2Car", titlebar(title) +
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
def tile(g):
    return (f'<a href="@/gallery/{g["slug"]}/"><img src="@/photos/{g["slug"]}/{g["cover"]}.webp" alt="" width="640" height="427" loading="lazy">'
            f'<b>{esc(g["title"])}</b><span>{len(g["photos"])} photos</span></a>')
write("gallery/", "Our Tracks | AC2Car", titlebar("Our Tracks", "Each one has a story about what inspired us to make it.") +
      '<div class="wrap page"><div class="tiles">' + "".join(map(tile, galleries)) + "</div></div>", "Photos and stories from three AC2Car tracks.")
for g in galleries:
    base = f'@/photos/{g["slug"]}/'
    pics = "".join(f'<a href="{base}{n}.webp" data-zoom><img src="{base}{n}-s.webp" alt="{esc(g["title"])}, photo {i}" width="{w}" height="{h}" loading="lazy"></a>'
                   for i, (n, w, h) in enumerate(g["photos"], 1))
    story = "".join(f"<p>{esc(p)}</p>" for p in g["story"])
    write(f'gallery/{g["slug"]}/', f'{g["title"]} | AC2Car', titlebar(esc(g["title"]), f'{len(g["photos"])} photos. <a href="#story">Read the story of the track</a>') +
          f'<div class="wrap page"><div><div class="photos">{pics}</div><div class="prose story" id="story"><h2>The story of the track</h2>{story}</div></div></div>', clip(g["story"][0]))
    search.append({"url": f'gallery/{g["slug"]}/', "title": g["title"], "text": " ".join(g["story"])})
    old = f'gallery/nggallery/all/{g["slug"]}-click-to-view-gallery/'
    subs = ["", "slideshow/", "thumbnails/"]
    subs += [f"thumbnails/page/{i}/" for i in (1, 2, 3)] + [f"page/{i}/{v}" for i in (1, 2, 3) for v in ("", "slideshow/", "thumbnails/")]
    for sub in subs: redirect(old + sub, f'gallery/{g["slug"]}/')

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
s1 = [1.5625, 2.5625, 5.4375, 6.4375]          # 1 1/2 edge, 7/8 between slots, 2 3/4 to pass
s2 = [2.125 + 3.25 * i for i in range(4)]
diagram = ('<svg class="scale" viewBox="0 0 560 420" role="img" aria-label="Two strips of track at the same scale. AC2Car is 8 inches wide, a conventional track is 14 inches wide.">'
           + road(34, 8, s1, "AC2Car: 8 inches") + road(204, 14, s2, "Conventional: 14 to 16 inches") + "</svg>")
FACT = {"jimmys-northline-raceway": "Runs 8 cars", "daves-legends-international-raceway": "Runs 6 cars", "james-white-lake-formula-1-ring": "Four lanes, 140 feet each"}
strip = "".join(f'<a href="@/gallery/{g["slug"]}/"><img src="@/photos/{g["slug"]}/{g["cover"]}.webp" alt="" width="640" height="427"><span>{esc(g["title"])}<small>{FACT[g["slug"]]}</small></span></a>' for g in galleries)
TOPICS = [("detailed-information/", "d1.jpg", "How It Works", "Twice the cars, a narrower road and longer laps."),
          ("track-building/", "two.jpg", "Track Building", "Slot spacing, turns, banking and the router base."),
          ("lane-changing/", "jimmylanechangeredo.jpg", "Lane Changing", "Three kinds of lane changer you can make at home."),
          ("electrical/", "dave-porsche.jpg", "Electrical", "The circuit, the transformer, the diodes and the schematics.")]
topics = "".join(f'<a href="@/{u}"><img src="{UP}{i}" alt="" loading="lazy"><b>{t}</b><span>{d}</span></a>' for u, i, t, d in TOPICS)
PLANS = [("ac2cartrackwiring", "Track wiring"), ("ac2carcarwiring", "Car wiring"), ("ac2carlanespacing", "Slot spacing, drawing 1"),
         ("ac2carrouterbase", "Router base, drawing 2"), ("ac2carverticallanechange", "Vertical lane changers"), ("AC2CarLapTimer", "Lap counter")]
def size(f):
    b = os.path.getsize(f"site/static/blog/wp-content/uploads/2009/03/{f}.pdf")
    return f"{b/1e6:.1f} MB" if b > 1e6 else f"{round(b/1e3)} KB"
plans = "".join(f'<li><a href="{UP}{f}.pdf"><img src="{UP}{f}-thumb.jpg" alt="" width="480" height="360" loading="lazy"><b>{t}</b><span>PDF, {size(f)}</span></a></li>' for f, t in PLANS)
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
<div class="buttons"><a class="button" href="@/detailed-information/">See how it works</a><a class="button line" href="#plans">Get the plans</a></div>
</div></div>
<section class="band white"><div class="wrap two">
<div><h2>Nearly twice the track in the same space</h2>
<p>Both of these tracks run four 1/32 scale cars, and both are drawn to the same scale.</p>
<p>AC2Car groups its slots on either side of the road and leaves 2¾ inches in the middle for passing. The narrower road leaves room for almost double the length of track in the same floor space.</p>
<p><a href="@/track-building/">Work out your slot spacing</a></p></div>
{diagram}
</div></section>
<section class="band"><div class="wrap"><h2>Build your own</h2><div class="tiles">{topics}</div></div></section>
<section class="band white" id="plans"><div class="wrap"><h2>Plans and schematics</h2><ul class="plans">{plans}</ul></div></section>
<section class="band dark"><div class="wrap two">
<div><h2>A day with Jimmy Attard</h2><p>A short documentary about Jimmy’s Northline Raceway.</p><p><a href="{FREEP}">See Jimmy’s track in the Detroit Free Press</a></p></div>
<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/3TlExU8j984?rel=0" title="Video: A Day with Jimmy Attard" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>
</div></section>
<section class="band white"><div class="wrap"><h2>Why we built this site</h2><div class="prose columns">{pages["about"]["body"]}</div></div></section>
<section class="band dark"><div class="wrap"><blockquote>“AC2Car is VERY fun! It is like every one of my cars is a new car to learn to drive on this track.”<footer>Rob. <a href="@/testimonials/">Read more from drivers</a></footer></blockquote></div></section>
<section class="band"><div class="wrap"><h2>From the blog</h2><ul class="list">{recent}</ul><p><a href="@/posts/">All posts</a></p></div></section>
''', "A system for realistic racing with passing for scale models. Plans, schematics and track building advice for home racers.")
search.append({"url": "", "title": "Home", "text": plain(pages["about"]["body"])})

# old ?p= and ?page_id= links arrive at the home page
ids = json.load(open("site/content/old-ids.json"))
home = open(f"{OUT}/index.html", encoding="utf-8").read()
home = home.replace("</head>", "<script>(function(){var m=" + json.dumps(ids) + ",q=/[?&](?:p|page_id)=(\\d+)/.exec(location.search);if(q&&m[q[1]])location.replace(m[q[1]])})()</script>\n</head>", 1)
open(f"{OUT}/index.html", "w", encoding="utf-8").write(home)

# ---------- search, old addresses, feed, sitemap ----------
write("search/", "Search | AC2Car", titlebar("Search") + '''<div class="wrap page"><div>
<form class="search" action="./"><input type="search" id="s" name="s" aria-label="Search the site"><button>Search</button></form>
<p id="status" role="status"></p><ul class="list" id="results"></ul></div></div>''', "Search AC2Car.com", index=False)
json.dump(search, open(f"{OUT}/search/index.json", "w", encoding="utf-8"), ensure_ascii=False)
for a, b in {"contact/": "contact-us/", "about/": "", "author/admin/": "posts/", "author/admin/page/2/": "posts/", "posts/page/2/": "posts/", "2009/04/": "posts/", "2009/04/page/2/": "posts/",
             "2009/05/": "posts/", "2010/06/": "posts/", "2013/05/": "posts/", "feed/": "feed.xml",
             **{f"posts/{x}/": f"{y}/" for x, y in (("contact", "contact-us"), ("detailed-information", "detailed-information"), ("electrical", "electrical"), ("gallery", "gallery"), ("lane-changing", "lane-changing"), ("track-building", "track-building"))},
             **{f"how-to-make-dave-beaties-weathered-signs/{x}/": "how-to-make-dave-beaties-weathered-signs/" for x in ("32nd-scale-laguna-seca-tower-060-1", "img00155", "img00156", "img00159", "img00161")}}.items():
    redirect(a, b)
items = "".join(f'<item><title>{esc(p["title"])}</title><link>{SITE}/{p["slug"]}/</link><guid>{SITE}/{p["slug"]}/</guid><pubDate>{date.fromisoformat(p["date"]):%a, %d %b %Y} 12:00:00 +0000</pubDate>'
                f'<description>{esc(clip(plain(p["body"]) or p["title"], 300))}</description></item>\n' for p in posts[:10])
open(f"{OUT}/feed.xml", "w", encoding="utf-8").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>AC2Car</title><link>{SITE}/</link><description>News and questions from the AC2Car track builders</description>\n{items}</channel></rss>\n')
open(f"{OUT}/sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}/{u}</loc></url>" for u in urls) + "</urlset>\n")
open(f"{OUT}/404.html", "w").write(f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Page not found | AC2Car</title></head><body style="background:#0b0b0c;color:#fff;font:1.25rem/1.6 Futura,system-ui,sans-serif;padding:10vh 8vw"><h1>We can’t find that page</h1><p><a style="color:#a7d3e8" href="{SITE}/">Go to the AC2Car home page</a></p></body></html>\n')
print(len(urls), "pages")
