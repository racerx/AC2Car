#!/usr/bin/env python3
"""Turn a wget mirror of the WordPress site into a static site for GitHub Pages.

Usage: python3 tools/build_static.py <mirror>/ac2car.org docs

The mirror comes from:
  wget -r -l 12 -p -E -e robots=off \
    --reject-regex '(wp-json|xmlrpc|replytocom|wp-login|wp-admin|/feed|\\?p=)' https://ac2car.org/
Internal links become relative, so the output works at any address. The output
folder must not exist yet.
"""
import html, json, os, posixpath, re, shutil, sys, urllib.request
from urllib.parse import urljoin, urlsplit, unquote

SITE = "https://ac2car.org"
HOSTS = {"ac2car.org", "www.ac2car.org", "ac2car.com", "www.ac2car.com"}
src, out = sys.argv[1], sys.argv[2]
if os.path.exists(out):
    sys.exit(f"{out} already exists; move it away first")

# ---------- read the mirror ----------
pages, aliases, assets = {}, {}, {}
ids = {}            # WordPress id -> path, for old ?p= and ?page_id= links
for root, _, files in os.walk(src):
    for f in files:
        full = os.path.join(root, f)
        rel = "/" + os.path.relpath(full, src).replace(os.sep, "/")
        rel = rel.split("?")[0]
        if "/trackback/" in rel or rel.endswith(".php") or "?p" in f:
            continue
        if rel.endswith(".html"):
            path = rel[:-len("index.html")] if rel.endswith("/index.html") else rel[:-5] + "/"
            text = open(full, encoding="utf-8").read()
            pages[path] = text
        else:
            assets[rel] = full

def gallery_norm(p):
    m = re.match(r"(/gallery/nggallery/all/[^/]+/)(.*)$", p)
    if not m:
        return p
    base, rest = m.groups()
    if rest.endswith("slideshow/"):
        return base + "slideshow/"
    n = re.search(r"page/(\d+)/", rest)
    return base + (f"page/{n[1]}/" if n and n[1] != "1" else "")

for p in list(pages):
    c = re.search(r'rel="canonical" href="([^"]+)"', pages[p])
    s = re.search(r"rel='shortlink' href='[^']*\?p=(\d+)'", pages[p])
    canon = urlsplit(c[1]).path if c else p
    if s and "nggallery" not in p:
        ids[s[1]] = canon
    g = gallery_norm(p)
    if g != p:
        aliases[p] = g
    elif c and canon != p and canon in pages and "nggallery" not in p and "/page/" not in p:
        aliases[p] = canon
for p in aliases:
    pages.pop(p)
ids["5"] = "/"

missing, dynamic = set(), set()

def resolve(url, page):
    """Return a relative link for an internal URL, or None to leave it alone."""
    raw = html.unescape(url.strip())
    if not raw or raw.startswith(("#", "javascript:", "mailto:", "data:")):
        return None
    u = urlsplit(urljoin(SITE + page, raw))
    if u.scheme not in ("http", "https") or u.hostname not in HOSTS:
        return None
    path = unquote(u.path) or "/"
    q = re.search(r"(?:^|&)(?:p|page_id)=(\d+)", u.query)
    if q and path == "/":
        if q[1] not in ids:
            dynamic.add(raw)
        path = ids.get(q[1], "/")
    if path in ("/feed", "/feed/"):
        path = "/feed.xml"
    elif path not in assets:
        if not path.endswith("/"):
            path += "/"
        path = aliases.get(path, gallery_norm(path))
        path = aliases.get(path, path)
        if path not in pages:
            # excerpts carry links relative to the original post
            top = "/" + path.strip("/").split("/")[-1] + "/"
            path = aliases.get(top, top) if aliases.get(top, top) in pages else path
        if path not in pages:
            missing.add((raw, page))
    rel = posixpath.relpath(path, page if page.endswith("/") else posixpath.dirname(page))
    if path.endswith("/"):
        rel = "./" if rel == "." else rel + "/"
    return html.escape(rel, quote=True) + ("#" + u.fragment if u.fragment else "")

ATTR = re.compile(r"""(\b(?:href|src|data-src|data-thumbnail|action)\s*=\s*)(["'])(.*?)\2""", re.S)
SRCSET = re.compile(r"""(\bsrcset\s*=\s*)(["'])(.*?)\2""", re.S)

def cut(text, pattern, repl=""):
    return re.sub(pattern, repl, text, flags=re.S)

def clean(t, page):
    # WordPress plumbing that has no meaning on a static host
    t = cut(t, r'\s*<link rel="(?:pingback|https://api\.w\.org/|EditURI|wlwmanifest)"[^>]*>')
    t = cut(t, r'\s*<link rel="alternate" type="(?:application/json|application/json\+oembed|text/xml\+oembed)"[^>]*>')
    t = cut(t, r'''<link rel="alternate" type="application/rss\+xml" title="[^"]*comments[^"]*"[^>]*>''')
    t = cut(t, r"""\s*<link (?:id='MediaRSS'|rel='shortlink'|rel='dns-prefetch')[^>]*>""")
    t = cut(t, r'\s*<link rel="alternate" type="application/rss\+xml"(?![^>]*all posts)[^>]*>')
    t = cut(t, r'<meta name="generator"[^>]*>')
    t = cut(t, r"<!--\[if IE\]>.*?<!\[endif\]-->")
    t = cut(t, r'<script type="text/javascript">\s*window\._wpemojiSettings.*?</script>')
    t = cut(t, r'<script[^>]*si_captcha\.js[^>]*></script>')
    t = cut(t, r"<!-- begin SI CAPTCHA.*?<!-- end SI CAPTCHA[^>]*-->")
    t = cut(t, r"<link rel='stylesheet' id='contact-form-7-css'[^>]*>")
    t = cut(t, r"<script[^>]*contact-form-7[^>]*></script>")
    t = cut(t, r"<script[^>]*id='contact-form-7-js-extra'>.*?</script>")
    t = cut(t, r"\s*<!-- (?:Dynamic page generated|Cached page generated|super cache|Compression).*?-->")
    # login, commenting and trackbacks
    t = cut(t, r'<!-- meta -->\s*<div class="widget">.*?</ul>\s*</div>')
    t = cut(t, r'<div id="comment_login" class="messagebox">.*?</div>',
            '<div class="messagebox">Comments are closed.</div>')
    t = cut(t, r'<span class="add(?:comment|trackback)">.*?</span>')
    t = cut(t, r'<div class="act">.*?</div>')
    t = cut(t, r'<a\b[^>]*wp-login\.php[^>]*>(.*?)</a>', r"\1")
    # this copy of the wiring diagram sat on an old host; the site has its own
    t = t.replace("http://www.opendsc.org/ac2car/wp-content/", SITE + "/blog/wp-content/")
    # insecure embeds are blocked on an https page
    t = t.replace('src="http://www.youtube.com', 'src="https://www.youtube.com')
    # the site name is blank in WordPress, which leaves titles empty
    t = re.sub(r"<title>\s*(.*?)\s*</title>",
               lambda m: f"<title>AC2Car {m[1]}</title>" if m[1] else "<title>AC2Car</title>", t, flags=re.S)
    canon = re.search(r'<link rel="canonical"[^>]*>', t)
    if canon:
        t = t.replace(canon[0], "@@CANON@@")
    t = ATTR.sub(lambda m: m[1] + m[2] + (resolve(m[3], page) or m[3]) + m[2], t)
    t = SRCSET.sub(lambda m: m[1] + m[2] + ", ".join(
        " ".join([resolve(x.split()[0], page) or x.split()[0]] + x.split()[1:])
        for x in m[3].split(",") if x.strip()) + m[2], t)
    t = re.sub(r"@import url\(\s*(\S+?)\s*\)", lambda m: f"@import url({resolve(m[1], page) or m[1]})", t)
    if canon:
        t = t.replace("@@CANON@@", canon[0])
    # the search box goes to the static search page
    up = posixpath.relpath("/search", page)
    t = re.sub(r'(<div id="searchbox">\s*<form action=")[^"]*"', rf'\1{up}/"', t)
    return t

def write(path, data):
    dest = os.path.join(out, path.lstrip("/"))
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(data)

def stub(target_rel, target_abs):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Redirecting</title>'
            f'<link rel="canonical" href="{SITE}{target_abs}">'
            f'<meta http-equiv="refresh" content="0; url={target_rel}"></head>'
            f'<body><a href="{target_rel}">This page has moved.</a></body></html>\n')

# ---------- write pages ----------
index = []
MAIN = re.compile(r'(<div id="main">).*?(</div>\s*<!-- main END -->)', re.S)
for page, text in sorted(pages.items()):
    t = clean(text, page)
    if page == "/":
        t = t.replace("</head>", "<script>(function(){var m=" + json.dumps(ids, sort_keys=True) +
            ",q=/[?&](?:p|page_id)=(\\d+)/.exec(location.search);"
            "if(q&&m[q[1]]&&m[q[1]]!=='/')location.replace('.'+m[q[1]]);})();</script>\n</head>", 1)
    if page == "/contact-us/":
        ask = "<p>Still have some questions or want to leave us a comment?</p>"
        assert ask in t
        t = t.replace(ask, ask + '\n<p>Visit the <a href="https://github.com/racerx/AC2Car">AC2Car project on GitHub</a>.</p>')
    write(page + "index.html", t)
    if page in ids.values():
        h = re.search(r'<div class="post" id="post-\d+">\s*<h2>(.*?)</h2>.*?<div class="content">(.*?)<div class="fixed"></div>\s*</div>\s*(?:<div class="under">|</div>)', t, re.S)
        if h:
            strip = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
            index.append({"url": page.lstrip("/"), "title": strip(h[1]), "text": strip(h[2])})

for a, target in aliases.items():
    if a not in pages:
        write(a + "index.html", stub(posixpath.relpath(target, a) + "/", target))

# ---------- search page ----------
SEARCH = '''<div id="main">
	<div class="post"><h2>Search</h2><div class="content"><p id="search-status">Search needs JavaScript.</p><ul id="search-results"></ul><div class="fixed"></div></div></div>
<script src="search.js"></script>
'''
tpl = clean(pages["/contact-us/"], "/search/")
tpl = MAIN.sub(lambda m: SEARCH + m[2], tpl)
tpl = cut(tpl, r'<link rel="canonical"[^>]*>', '<meta name="robots" content="noindex" />')
tpl = tpl.replace("Contact Us</title>", "Search</title>").replace(" current_page_item", "")
write("search/index.html", tpl)
write("search/index.json", json.dumps(index, ensure_ascii=False, indent=0))
write("search/search.js", '''(function () {
  var q = (new URLSearchParams(location.search).get("s") || "").trim();
  var status = document.getElementById("search-status");
  var list = document.getElementById("search-results");
  if (!q) { status.textContent = "Type a word in the search box above."; return; }
  var words = q.toLowerCase().split(/\\s+/);
  status.textContent = "Searching...";
  fetch("index.json").then(function (r) { return r.json(); }).then(function (docs) {
    var hits = docs.filter(function (d) {
      var hay = (d.title + " " + d.text).toLowerCase();
      return words.every(function (w) { return hay.indexOf(w) !== -1; });
    });
    status.textContent = hits.length + " result" + (hits.length === 1 ? "" : "s") + " for \\"" + q + "\\"";
    hits.forEach(function (d) {
      var li = document.createElement("li"), a = document.createElement("a"), p = document.createElement("p");
      var at = Math.max(0, d.text.toLowerCase().indexOf(words[0]) - 60);
      a.href = "../" + d.url; a.textContent = d.title;
      p.textContent = (at ? "..." : "") + d.text.slice(at, at + 200) + "...";
      li.appendChild(a); li.appendChild(p); list.appendChild(li);
    });
  }).catch(function () { status.textContent = "Search is not available right now."; });
})();
''')

# ---------- feed, 404, assets ----------
req = urllib.request.Request(SITE + "/feed/", headers={"User-Agent": "static-export"})
feed = urllib.request.urlopen(req).read().decode("utf-8")
feed = feed.replace(SITE + "/feed/", SITE + "/feed.xml").replace("http://ac2car.org", SITE)
feed = re.sub(r"\s*<(?:wfw:commentRss|slash:comments|comments|generator)>.*?</(?:wfw:commentRss|slash:comments|comments|generator)>", "", feed)
write("feed.xml", feed)
write("feed/index.html", stub("../feed.xml", "/feed.xml"))
write("404.html", '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>AC2Car: page not found</title></head>'
      '<body><h1>Page not found</h1><p><a href="https://ac2car.org/">Go to the AC2Car home page</a></p></body></html>\n')
write(".nojekyll", "")   # Jekyll would drop photos whose names start with "_"

SKIP = ("/blog/wp-content/plugins/contact-form-7/", "/blog/wp-content/plugins/si-captcha", "/robots.txt")
n = 0
for rel, full in assets.items():
    if rel.startswith(SKIP):
        continue
    dest = os.path.join(out, rel.lstrip("/"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copyfile(full, dest)
    n += 1

print(f"{len(pages)} pages, {len(aliases)} redirects, {n} assets, {len(index)} searchable")
for m in sorted(missing):
    print("MISSING", *m)
for d in sorted(dynamic):
    print("UNMAPPED", d)
