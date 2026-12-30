#!/usr/bin/env python3
"""One-time import: WordPress API dumps + the old static copy -> site/ sources.

Usage: python3 tools/import_wordpress.py <folder with pages.json, posts.json,
comments.json, categories.json, tags.json> <old static docs folder>
After this has run, edit the files in site/ by hand. Do not run it again.
"""
import html, json, os, re, shutil, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

DUMP, OLD = sys.argv[1], sys.argv[2]
UP = "blog/wp-content/uploads/"
load = lambda n: json.load(open(f"{DUMP}/{n}.json", encoding="utf-8"))

def fix_text(t):
    """Undo UTF-8 text that was once read as Windows-1252."""
    t = html.unescape(t.replace("&lt;", "\0lt;").replace("&gt;", "\0gt;").replace("&amp;", "\0amp;"))
    def dec(m):
        try:
            return b"".join(c.encode("cp1252") if ord(c) > 0x9f or c in "\u20ac" else bytes([ord(c)])
                            for c in m[0]).decode("utf-8")
        except (UnicodeDecodeError, UnicodeEncodeError):
            return m[0]
    t = re.sub("\u00e2\u20ac[\u0080-\uffff]", dec, t)
    t = t.replace("\u00e2\u20ac", "\u201d")
    t = t.replace("\u00c2\u00a0", " ").replace("\u00c2", "").replace("\u00a0", " ")
    return t.replace("\0", "&")

ALT = {
 "2008_0724slotcarpics0002": "Pit lane and grandstands on the White Lake Formula 1 Ring",
 "Lightspace-Area-037": "Router fitted with the round AC2Car router base",
 "_mg_5953": "Overview of Dave's Legends International Raceway",
 "ac2carlanespacingthumb": "Drawing 1: slot routing patterns for AC2Car tracks",
 "ac2carrouterbasethumb": "Drawing 2: AC2Car router base",
 "ac2cartrackwiring-tb": "Track wiring schematic with two controllers, two diodes and an AC transformer",
 "d1": "A pack of cars rounding a banked turn", "d2": "Cars lined up on the grid",
 "d3": "Cars heading down the straight past the pits", "d4": "Northline Raceway seen from above the hairpin",
 "d6": "A yellow sports car in a turn with copper-taped slots", "d7": "The hairpin and lane change area on Northline Raceway",
 "danlc01": "Two chassis passing over a vertical blade lane changer", "danlc02": "A car being steered into the second slot by a vertical blade lane changer",
 "dave-porsche": "Dave's Gulf Porsche 917, number 2", "dlirchangearea": "The lane change area after the Ford Chicane on Legends International Raceway",
 "five": "Checking slot spacing on a freshly routed board", "gallerythumb": "Legends International Raceway under construction",
 "jimmylanechangeredo": "The rebuilt hairpin and lane change area on Northline Raceway", "laneexample": "Plan of a four car track showing the inner and outer way around for each lane",
 "lc01": "The steel frog set in the slot beside a car", "lc02": "Rotating lane changer seen from the solenoid end", "lc03": "Rotating lane changer with its 12 volt solenoid",
 "modernpitentry": "Modern pit lane entry with cars on the main track", "one": "Pencil layout of Legends International Raceway on graph paper",
 "pic7": "A Porsche leaning through a wide unbanked turn", "pitdetail": "Individual pit boxes along the front straight on Legends",
 "pivotarmchanger": "Drawing of a pivoting arm lane changer", "runoff2": "A car running through a copper-taped turn",
 "runoff3": "Cars passing the pits on Legends International Raceway", "two": "Three builders standing inside the wooden frame of a new track",
 "100_0804-small3": "Trans-Am cars on Rick's Vintage Mid-Ohio", "100_0811-small2": "Two Trans-Am cars in the esses on Vintage Mid-Ohio",
 "100_0815-small": "Trans-Am cars passing trees and guardrail on Vintage Mid-Ohio", "100_0828-small3": "A blue Trans-Am car in front of the control tower on Vintage Mid-Ohio",
 "ac2-coppervscarcollsion-correct1": "Correct layout: neither the car lines nor the copper lines touch", "ac2-coppervscarcollsion-incorrect": "Incorrect layout: car lines and copper lines overlap in the bend",
 "ac2vstypical-spacing-040609-lr": "AC2Car slot spacing compared with conventional equal spacing", "funneling-down-for-the-lane-change-area": "Slots funneling together before the lane change area",
 "heading-to-down-small": "Hay bales lining a turn on Larry's San Marino road circuit", "hill-side-ta-daa": "The finished hillside beside the track", "hillside-1": "Foam board hillside being shaped beside the track",
 "pattern-most-used-two-sides-to-run-on": "Slots grouped on two sides of the roadway", "tools-2": "Pink foam scraps stacked as the base of a hillside", "tools-3": "Foam hills and grass taking shape around the track",
 "widening-begins": "Northline Raceway where the slots begin to widen", "widest-at-the-back-banked-turn": "Cars on the widest part of the track, the back banked turn",
 "early-spectator-small": "A sports car beside the guardrail on Larry's track", "guard-rail-small": "Close view of the weathered guardrail behind a Martini car", "mountainside-2-small": "A white sports car passing the mountainside guardrail",
 "32nd-scale-Laguna-Seca-tower-060-1": "1/32 scale Laguna Seca tower", "IMG00155": "Paper sign blanks numbered in three steps", "IMG00156": "A set of finished sponsor signs", "IMG00159": "Weathered Polaroil sign on a trackside wall", "IMG00161": "Weathered Allinquant sign on a trackside wall",
 "jimmy-free-press-article-thumb": "Detroit Free Press story: Dearborn man has one of largest slot car tracks in country",
}
# Sites that no longer exist (checked 2026-12-30): keep the words, drop the link.
DEAD = ("oldslotracer.com", "shop.ebay.com", "avantlink.com", "cenobyte.nl", "gregorybraun.com", "microsoft.com/enable",
        "penelopepitlane", "rmsresins", "slotcars4u", "slotworkshop", "slotmods", "opendsc.org", "fantasyworldhobbies", "wp-login")
IDS = {"34": "gallery/", "20": "detailed-information/", "6": "electrical/", "31": "track-building/", "29": "lane-changing/", "151": "contact-us/"}

def figure(path, caption=""):
    path = re.sub(r"-\d+x\d+(\.\w+)$", r"\1", path)
    name = os.path.splitext(os.path.basename(path))[0]
    w, h = Image.open(os.path.join(OLD, UP, path)).size
    cap = f"<figcaption>{caption}</figcaption>" if caption else ""
    size = "small" if w <= 360 else "tall" if h > w else "wide"
    return (f'\n<figure class="{size}"><a href="@/{UP}{path}" data-zoom><img src="@/{UP}{path}" width="{w}" height="{h}" '
            f'alt="{html.escape(ALT[name])}" loading="lazy"></a>{cap}</figure>\n')

def split_long(p):
    if len(p) < 900:
        return f"<p>{p}</p>"
    parts, cur, depth = [], "", 0
    for tok in re.split(r"(<[^>]+>|(?<=[.!?]) +(?=[A-Z]))", p):
        if tok.startswith("</"): depth -= 1
        elif tok.startswith("<") and not tok.startswith("<br"): depth += 1
        if tok.isspace() and depth == 0 and len(cur) > 480:
            parts.append(cur); cur = ""
        else:
            cur += tok
    if len(cur) < 160 and parts: parts[-1] += " " + cur
    else: parts.append(cur)
    return "\n".join(f"<p>{x.strip()}</p>" for x in parts)

def link(m):
    href, text = html.unescape(m[1]), m[2]
    if any(d in href for d in DEAD): return text
    q = re.search(r"ac2car\.org/\?page_id=(\d+)", href)
    if q: href = "@/" + IDS[q[1]]
    href = re.sub(r"^https?://(www\.)?ac2car\.org/", "@/", href)
    href = re.sub(r"^(\.\./)+", "@/", href)
    href = {"@/gallery": "@/gallery/", "@/contact/": "@/contact-us/"}.get(href, href)
    href = re.sub(r"^http://(www\.)?(youtube|pololu|lioneltransformer|davestrains)\.com", r"https://www.\2.com", href)
    return f'<a href="{html.escape(href)}">{text}</a>'

def convert(c):
    c = fix_text(c)
    c = re.sub(r"<style.*?</style>", "", c, flags=re.S)
    c = re.sub(r'<img[^>]*(?:avantlink|file:///)[^>]*>', "", c)
    figs = []
    def keep(path, cap=""):
        figs.append(figure(path, cap)); return f"\1{len(figs)-1}\2"
    upl = r'https?://(?:www\.)?ac2car\.org/blog/wp-content/uploads/'
    c = re.sub(r'<div id="attachment_.*?<img[^>]*?src="' + upl + r'([^"]+)".*?<p id="caption[^>]*>(.*?)</p></div>', lambda m: keep(m[1], m[2]), c, flags=re.S)
    c = re.sub(r'(?:<a [^>]*>\s*)?<img[^>]*?src="' + upl + r'([^"]+)"[^>]*>(?:\s*</a>)?', lambda m: keep(m[1]), c)
    c = re.sub(r"<iframe[^>]*youtube\.com/embed/([\w-]+)[^>]*></iframe>", lambda m: f"\3{m[1]}\4", c)
    c = re.sub(r'<a [^>]*?href="([^"]*)"[^>]*>(.*?)</a>', link, c, flags=re.S)
    c = re.sub(r"</?(?:span|div|dl|dt)[^>]*>", "", c)
    c = re.sub(r"<(p|h\d|ul|ol|li|strong)\s[^>]*>", r"<\1>", c)
    c = c.replace("<h4>", "<h2>").replace("</h4>", "</h2>").replace("<h5>", "<h3>").replace("</h5>", "</h3>")
    # the text gives these addresses in full
    c = re.sub(r"(?<![\"/@\w>])(https?://ac2car\.org/)([\w/.-]+)", r'<a href="@/\2">\1\2</a>', c)
    def para(m):
        body = m[1]
        imgs = re.findall("\1\\d+\2|\3[\\w-]+\4", body)
        body = re.sub("\1\\d+\2|\3[\\w-]+\4", " ", body)
        body = re.sub(r"\s+", " ", re.sub(r"^(\s|<br\s*/?>)+|(\s|<br\s*/?>)+$", "", body)).strip()
        text = re.sub(r"<[^>]+>|\s", "", body)
        return "\n".join(imgs) + ("\n" + split_long(body) if text else "")
    c = re.sub(r"<p>(.*?)</p>", para, c, flags=re.S)
    c = re.sub("\1(\\d+)\2", lambda m: figs[int(m[1])], c)
    c = re.sub("\3([\\w-]+)\4", r'\n<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/\1?rel=0" title="Video: @TITLE@" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>\n', c)
    c = re.sub(r'<br[^>]*>\s*(?=<figure|$)', "", c)
    c = re.sub(r"</?strong>\s*</?strong>|<strong></strong>", "", c)
    return re.sub(r"\n{2,}", "\n", c).strip() + "\n"

def save(kind, slug, meta, body):
    with open(f"site/content/{kind}/{slug}.html", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(meta, ensure_ascii=False) + "\n" + body)

cats = {c["id"]: c for c in load("categories")}
tags = {t["id"]: t for t in load("tags")}
comments = {}
for c in sorted(load("comments"), key=lambda c: c["date"]):
    comments.setdefault(c["post"], []).append({"name": fix_text(c["author_name"]), "date": c["date"][:10], "html": fix_text(c["content"]["rendered"]).strip()})
for x in load("pages"):
    if x["slug"] in ("gallery", "posts"): continue
    save("pages", x["slug"], {"title": fix_text(x["title"]["rendered"]), "updated": x["modified"][:10]}, convert(x["content"]["rendered"]))
for x in load("posts"):
    t = re.sub(r"\s+", " ", fix_text(x["title"]["rendered"]))
    save("posts", x["slug"], {"title": t, "date": x["date"][:10],
        "categories": [[cats[i]["slug"], fix_text(cats[i]["name"])] for i in x["categories"]],
        "tags": [[tags[i]["slug"], fix_text(tags[i]["name"])] for i in x["tags"]],
        "comments": comments.get(x["id"], [])}, convert(x["content"]["rendered"]).replace("@TITLE@", html.escape(t)))

# ---------- galleries ----------
page = open(f"{OLD}/gallery/index.html", encoding="utf-8").read()
NEW = {"jimmys-northline-raceway": ("img_1446", "Jimmy"), "daves-legends-international-raceway": ("new-hillside-011", "Dave"),
       "james-white-lake-formula-1-ring": ("march2009-ss-4-lr", "James")}
galleries, jobs = [], []
for block in re.findall(r'<div class="ngg-album">(.*?)ngg-album-gallery-image-counter', page, re.S):
    slug = re.search(r"all/([\w-]+?)-click-to-view-gallery", block)[1]
    title = fix_text(re.search(r'<div class="ngg-albumtitle"><a[^>]*>(.*?)</a>', block, re.S)[1]).replace(" (Click to view Gallery)", "").strip()
    desc = fix_text(re.search(r'<div class="ngg-description">\s*<p>(.*?)</p>', block, re.S)[1])
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", desc) if p.strip()]
    d = f"{OLD}/blog/wp-content/gallery/{slug}"
    names = sorted(f[:-4] for f in os.listdir(d) if f.endswith(".png"))
    galleries.append({"slug": slug, "title": title, "owner": NEW[slug][1], "cover": NEW[slug][0], "story": paras, "photos": []})
    for n in names:
        jobs.append((f"{d}/{n}.png", f"site/static/photos/{slug}", n))
def shrink(job):
    src, dst, n = job
    os.makedirs(dst, exist_ok=True)
    im = Image.open(src).convert("RGB")
    im.save(f"{dst}/{n}.webp", quality=84, method=4)
    size = im.size
    im.thumbnail((400, 400)); im.save(f"{dst}/{n}-s.webp", quality=78, method=4)
    return dst.split("/")[-1], n, size
if __name__ == "__main__":
    with ProcessPoolExecutor() as ex:
        for slug, n, size in ex.map(shrink, jobs):
            next(g for g in galleries if g["slug"] == slug)["photos"].append([n, *size])
    json.dump(galleries, open("site/content/galleries.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for root, _, files in os.walk(os.path.join(OLD, UP)):
        for f in files:
            if re.search(r"-\d+x\d+\.\w+$", f): continue
            rel = os.path.relpath(os.path.join(root, f), OLD)
            os.makedirs(os.path.dirname(f"site/static/{rel}"), exist_ok=True)
            shutil.copyfile(os.path.join(root, f), f"site/static/{rel}")
