#!/usr/bin/env python3
"""Draw the 4, 6 and 8 car pages of the track wiring PDF.

Usage: python3 tools/make_track_wiring.py
Needs reportlab, pypdf and pdftoppm (poppler). Pages 1 to 3 repeat the
original 2006 circuit for each pair of drivers, and are also saved as pictures
for the Electrical page. The original drawing, of one pair, is the last page.
"""
import io, os, subprocess
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

PDF = "site/static/plans/track-wiring.pdf"
ONE_PAIR = "tools/track-wiring-one-pair.pdf"
W, H = 792, 612
GREEN, GOLD, INK = "#12a312", "#e6ab12", "#111111"
FEED = ["#1f4fe0", "#d9480f", "#8430b8", "#0e7f95"]          # one color for each pair of drivers
TOP, BUS1, JOIN = 474, 44, 372

def page(c, cars):
    pairs = cars // 2
    names = [("ABCDEFGH"[2 * i], "ABCDEFGH"[2 * i + 1]) for i in range(pairs)]
    def line(colour, *pts, width=2.2):
        c.setStrokeColor(colour); c.setLineWidth(width); c.setLineCap(1); c.setLineJoin(1)
        p = c.beginPath(); p.moveTo(*pts[0])
        for q in pts[1:]: p.lineTo(*q)
        c.drawPath(p)
    def dot(colour, x, y, r=3.6):
        c.setFillColor(colour); c.setStrokeColor("#ffffff"); c.setLineWidth(0.8); c.circle(x, y, r, fill=1)
    def text(x, y, s, size=9, bold=False, colour=INK, at="l"):
        c.setFillColor(colour); c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[at](x, y, s)

    c.setStrokeColor(INK); c.setLineWidth(2.5); c.rect(18, 18, W - 36, H - 36)
    text(34, 560, "AC2Car.com", 26, colour="#a5a5a5")
    text(188, 567, f"Track Wiring Schematic: {cars} cars", 17, True)
    text(188, 551, f"Every pair of drivers has the same circuit. All {cars} cars share one transformer. The last page shows one pair up close.", 9.5)

    # the road, seen from above
    pitch, mid = 30, 34
    road = 2 * pairs * pitch + mid
    x0 = 762 - road
    bottom, top = 74, 500
    c.setFillColor("#e3e4e5"); c.rect(x0, bottom, road, top - bottom, stroke=0, fill=1)
    slots = {(g, i): x0 + pitch / 2 + i * pitch + g * (pairs * pitch + mid) for g in (0, 1) for i in range(pairs)}
    for g, s in enumerate(("Passing lane", "Driving lane")):
        text((slots[g, 0] + slots[g, pairs - 1]) / 2, top + 20, s, 10, True, at="c")

    # drivers, diodes and feeds
    half = {4: 34, 6: 27, 8: 21}[cars]
    pairgap = {4: 190, 6: 124, 8: 92}[cars]
    feeds, taps = [], []
    for i, two in enumerate(names):
        ys = [TOP - i * pairgap - k * 2 * half for k in (0, 1)]
        for k, (name, y) in enumerate(zip(two, ys)):
            taps.append(y)
            line(GREEN, (BUS1, y), (112, y))
            line(FEED[i], (168, y), (JOIN, y))
            c.setFillColor("#ffffff"); c.setStrokeColor(INK); c.setLineWidth(2); c.roundRect(108, y - 10, 64, 20, 3, fill=1)
            order = ["#ffffff", "#e81717", "#111111"]
            for n, fill in enumerate(order if k == 0 else order[::-1]):
                c.setFillColor(fill); c.setStrokeColor(INK); c.setLineWidth(1); c.circle(121 + n * 19, y, 7, fill=1)
            text(108, y + 13.5, f"Driver {name}", 9.5, True)
            c.setFillColor("#ffffff"); c.setStrokeColor(INK); c.setLineWidth(1.8)
            x, s = 290, 1 if k == 0 else -1                      # s: the way the current flows, 1 toward the track
            p = c.beginPath(); p.moveTo(x - 9 * s, y - 9); p.lineTo(x - 9 * s, y + 9); p.lineTo(x + 7 * s, y); p.close(); c.drawPath(p, fill=1)
            c.setFillColor(INK); c.rect(min(x + 7 * s, x + 12 * s), y - 10, 5, 20, stroke=0, fill=1)
        my = sum(ys) / 2
        line(FEED[i], (JOIN, ys[0]), (JOIN, ys[1]))
        line(FEED[i], (JOIN, my), (slots[1, i] + 7, my))
        dot(FEED[i], JOIN, my)
        feeds.append(my)
    text(290, TOP + 15, "1N4004 diodes", 9.5, True, at="c")

    # transformer
    ty = 50
    c.setFillColor("#4b8bdd"); c.setStrokeColor(INK); c.setLineWidth(2.5); c.roundRect(76, ty, 190, 62, 12, fill=1)
    text(171, ty + 34, "AC Transformer", 14, True, at="c"); text(171, ty + 18, "90 watts or more", 9.5, at="c")
    text(83, ty + 38, "1", 14, True); text(253, ty + 38, "2", 14, True)
    line(GREEN, (BUS1, max(taps)), (BUS1, ty + 43), (75, ty + 43), width=3)
    for y in taps[1:]: dot(GREEN, BUS1, y)
    line(GREEN, (267, ty + 43), (slots[1, pairs - 1] - 7, ty + 43), width=3)

    # rails go over the wires; dots show which rail each wire joins
    for (g, i), x in slots.items():
        for side in (-1, 1):
            c.setFillColor(GOLD); c.setStrokeColor(INK); c.setLineWidth(0.9); c.rect(x + side * 7 - 3.5, bottom + 4, 7, top - bottom - 8, fill=1)
        c.setFillColor(INK); c.rect(x - 1.7, bottom, 3.4, top - bottom, stroke=0, fill=1)
        dot(FEED[i], x + 7, feeds[i], 4.6); dot(GREEN, x - 7, ty + 43, 4.6)
        text(x, top + 6, " ".join(names[i]), 9.5, True, FEED[i], "c")
    ax = x0 + pairs * pitch + mid / 2 - 5
    line(INK, (ax, 106), (ax, 156), width=2.5)
    c.setFillColor(INK); p = c.beginPath(); p.moveTo(ax - 6, 154); p.lineTo(ax + 6, 154); p.lineTo(ax, 168); p.close(); c.drawPath(p, fill=1)
    c.saveState(); c.translate(ax + 15, 102); c.rotate(90); text(0, 0, "Direction of travel", 7.5); c.restoreState()

    like = lambda k: ", ".join(n[k] for n in names[:-1]) + " and " + names[-1][k]
    notes = [["A dot is a joint. Lines without a dot only cross.",
              "Terminal 2 joins the left rail of every slot.",
              "Each pair's wire joins the right rail of both its slots."],
             ["Red (brake) terminals stay unconnected. The second driver's station is turned around here.",
              f"On the car wiring schematic, cars {like(0)} are car A, and cars {like(1)} are car B.",
              "At the lane changer, leave gaps in the tape so that left and right rails never touch."]]
    for x, lines in zip((280, 482), notes):
        for n, s in enumerate(lines): text(x, 60 - n * 12, s, 6.9 if x > 300 else 7.4)
    c.showPage()

buf = io.BytesIO()
c = canvas.Canvas(buf, pagesize=(W, H), invariant=1)
for cars in (4, 6, 8): page(c, cars)
c.save()
out = PdfWriter()
for p in PdfReader(buf).pages: out.add_page(p)
out.add_page(PdfReader(ONE_PAIR).pages[0])
out.add_metadata({"/Title": "AC2Car track wiring schematic: 4, 6 and 8 cars"})
with open(PDF + ".new", "wb") as f: out.write(f)
os.replace(PDF + ".new", PDF)
for n, cars in enumerate((4, 6, 8), 1):
    subprocess.run(["pdftoppm", "-r", "150", "-png", "-singlefile", "-f", str(n), "-l", str(n), PDF, f"site/static/images/track-wiring-{cars}-cars"], check=True)
