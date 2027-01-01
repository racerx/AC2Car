#!/usr/bin/env python3
"""Make the small pictures for the home page's Plans and schematics list.

Usage: python3 tools/make_plan_thumbs.py
Needs pdftoppm (poppler) and Pillow. Only run it again if a plan's PDF changes.
"""
import io, subprocess
from PIL import Image

UP = "site/static/blog/wp-content/uploads/2009/03"
SIZE = (480, 360)
# file: page, turn (degrees counterclockwise), crop as left, top, right, bottom in points after turning
PLANS = {"ac2cartrackwiring": (1, 0, (100, 78, 668, 542)),
         "ac2carcarwiring": (1, 0, (20, 84, 582, 480)),
         "ac2carlanespacing": (1, -90, (26, 14, 770, 590)),
         "ac2carrouterbase": (1, 90, (26, 14, 770, 590)),
         "ac2carverticallanechange": (11, 0, (92, 72, 520, 354)),
         "AC2CarLapTimer": (1, 0, (45, 12, 615, 430))}
DPI = 200
for name, (page, turn, box) in PLANS.items():
    png = subprocess.run(["pdftoppm", "-r", str(DPI), "-png", "-f", str(page), "-l", str(page), f"{UP}/{name}.pdf"], check=True, stdout=subprocess.PIPE).stdout
    im = Image.open(io.BytesIO(png)).convert("RGB")
    if turn:
        im = im.rotate(turn, expand=True)
    im = im.crop([round(v * DPI / 72) for v in box])
    if page == 1:   # drawings: show all of it on white
        im.thumbnail(SIZE, Image.LANCZOS)
        out = Image.new("RGB", SIZE, "white")
        out.paste(im, ((SIZE[0] - im.width) // 2, (SIZE[1] - im.height) // 2))
    else:           # photo: fill the frame
        w = round(im.height * 4 / 3)
        x = (im.width - w) // 2
        out = im.crop((x, 0, x + w, im.height)).resize(SIZE, Image.LANCZOS)
    out.save(f"{UP}/{name}-thumb.jpg", quality=82, optimize=True)
