"""The moving drawing of four cars on a small AC2Car road course.

The course crosses over itself on a bridge. It turns as much to the left as to
the right, so the two ways around come out within half a percent of each other. site.js moves the
cars along the slot paths drawn here.
"""
import math

N = 400                 # points per lap; point 0 is the lane changer
INCH = 7                # drawing units per inch of 1/32 scale road
SPREAD = {(1, "L"): -2.4375, (2, "L"): -1.4375, (1, "R"): 1.4375, (2, "R"): 2.4375}   # inches from the middle of an 8 inch road
NECK = {1: -0.5, 2: 0.5}                                                               # where the road narrows
COURSE = [(520, 394), (600, 388), (664, 336), (668, 250), (612, 190), (552, 138), (520, 72), (440, 46), (364, 88), (308, 190), (262, 292),
          (190, 376), (104, 382), (52, 318), (66, 236), (112, 176), (104, 100), (160, 46), (238, 78), (300, 176), (352, 286), (410, 392)]
CARS = [("Orange", "#ee6c1f", 1), ("Blue", "#4aa8d4", 1), ("Yellow", "#f4c531", 2), ("Green", "#45a75a", 2)]

CALL = '''<div class="call"><p>Blue is stuck behind Yellow in the driving lane, so Green and Orange go by in the passing lane.</p><button type="button" hidden>Pause</button></div>'''      # the caption and button, placed by the page

def centre():
    fine, n = [], len(COURSE)
    for i in range(n):                                   # smooth closed curve through the points
        p0, p1, p2, p3 = (COURSE[(i + k) % n] for k in (-1, 0, 1, 2))
        knots = [0]
        for a, b in ((p0, p1), (p1, p2), (p2, p3)): knots.append(knots[-1] + math.dist(a, b) ** 0.5)
        t0, t1, t2, t3 = knots
        mix = lambda a, b, ta, tb, t: tuple(((tb - t) * u + (t - ta) * v) / (tb - ta) for u, v in zip(a, b))
        for k in range(60):
            t = t1 + (t2 - t1) * k / 60
            a1, a2, a3 = mix(p0, p1, t0, t1, t), mix(p1, p2, t1, t2, t), mix(p2, p3, t2, t3, t)
            fine.append(mix(mix(a1, a2, t0, t2, t), mix(a2, a3, t1, t3, t), t1, t2, t))
    for _ in range(500):                                 # round off the joins
        fine = [tuple((a + 2 * b + c) / 4 for a, b, c in zip(fine[i - 1], fine[i], fine[(i + 1) % len(fine)])) for i in range(len(fine))]
    run = [0]
    for i in range(len(fine)): run.append(run[-1] + math.dist(fine[i], fine[(i + 1) % len(fine)]))
    out, j = [], 0
    for i in range(N):                                   # even spacing
        want = run[-1] * i / N
        while run[j + 1] < want: j += 1
        f = (want - run[j]) / (run[j + 1] - run[j])
        out.append(tuple(a + (b - a) * f for a, b in zip(fine[j], fine[(j + 1) % len(fine)])))
    return out

MID = centre()

def normal(i):
    (ax, ay), (bx, by) = MID[i - 1], MID[(i + 1) % N]
    d = math.dist((ax, ay), (bx, by))
    return -(by - ay) / d, (bx - ax) / d                 # to the driver's right

OUT, IN, WIDE = 0.006, 0.985, 0.04       # where the road opens out after the lane changer, and where it closes in
ease = lambda x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, x)))
def spread(i):
    """0 where the road is narrow, 1 where the slots are fully apart."""
    s = i / N
    return ease((s - OUT) / WIDE) if s < 0.5 else ease((IN - s) / WIDE)

def side(inches):
    return [(x + normal(i)[0] * inches(i) * INCH, y + normal(i)[1] * inches(i) * INCH) for i, (x, y) in enumerate(MID)]

def slot(lane, way):
    return side(lambda i: NECK[lane] + (SPREAD[lane, way] - NECK[lane]) * spread(i))

def length(ps):
    return sum(math.dist(ps[i - 1], ps[i]) for i in range(len(ps)))

def d(ps, close=True):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in ps) + ("Z" if close else "")

def crossing():
    """The two points of the lap where the course meets itself."""
    _, a, b = min((math.dist(MID[a], MID[b]), a, b) for a in range(N) for b in range(a + 60, min(N, a + N - 60)))
    return a, b

def car(name, colour, lane, i, way):
    ps = slot(lane, way)
    (x, y), (px, py), (qx, qy) = ps[i % N], ps[(i - 2) % N], ps[(i + 2) % N]
    return (f'<g class="car" data-name="{name}" data-lane="{lane}" transform="translate({x:.1f} {y:.1f}) rotate({math.degrees(math.atan2(qy - py, qx - px)):.1f})">'
            f'<rect x="-19" y="-8.5" width="38" height="17" rx="6" fill="{colour}" stroke="#111" stroke-width="1.2"/><path d="M-9-6H3Q7 0 3 6H-9Q-12 0-9-6Z" fill="#16181a"/><path d="M-18-8V8" stroke="#111" stroke-width="3"/></g>')

def drawing():
    half = lambda i: 2.1 + 1.9 * spread(i)
    left, right = side(lambda i: -half(i)), side(half)
    ways = [(1, "L"), (1, "R"), (2, "L"), (2, "R")]
    def road(a=0, b=N, close=True, deck=False):
        cut = (lambda ps: ps) if close else (lambda ps: ps[a:b])
        edges = d(cut(left), close), d(cut(right), close)
        fill = d(left) + d(right) if close else d(left[a:b] + right[a:b][::-1])
        out = f'<path d="{fill}" fill="#3a3d40" fill-rule="evenodd"/>' if not close else ""
        if close:                                        # short pieces, because the course crosses itself
            out = "".join(f'<path d="{d([left[i], left[(i+1)%N], left[(i+2)%N], right[(i+2)%N], right[(i+1)%N], right[i]])}"/>' for i in range(0, N, 1))
            out = f'<g fill="#3a3d40">{out}</g>'
        rim = "#d5d5d1" if deck else "#fff"
        out += "".join(f'<path d="{e}" fill="none" stroke="{rim}" stroke-width="{4 if deck else 2}"/>' for e in edges)
        for w, c in ((6, "#d98a55"), (2, "#000")):
            out += "".join(f'<path d="{d(cut(slot(*k)), close)}" fill="none" stroke="{c}" stroke-width="{w}"/>' for k in ways)
        return out
    a, b = crossing()
    r = 17
    start = [("Yellow", 0.47, "R"), ("Blue", 0.443, "R"), ("Green", 0.487, "L"), ("Orange", 0.433, "L")]
    spec = {n: (c, l) for n, c, l in CARS}
    cars = "".join(car(n, *spec[n], round(s * N), w) for n, s, w in start)
    guides = "".join(f'<path class="slot" data-way="{l}{w}" d="{d(slot(l, w))}"/>' for l, w in ways)
    (lx, ly), (nx, ny) = MID[0], normal(0)
    labels = ""                                          # the driving lane is on the driver's right
    for text, i, off, y in (("Passing lane", 46, -2, 268), ("Driving lane", 38, 2, 306)):
        x0, y0 = MID[i][0] + normal(i)[0] * off * INCH, MID[i][1] + normal(i)[1] * off * INCH
        labels += (f'<path d="M578 {y - 6}L{x0:.1f} {y0:.1f}" stroke="#111" stroke-width="5"/><path d="M578 {y - 6}L{x0:.1f} {y0:.1f}" stroke="#fff" stroke-width="2"/><circle cx="{x0:.1f}" cy="{y0:.1f}" r="5" fill="#fff" stroke="#111" stroke-width="1.5"/>'
                   f'<text x="570" y="{y}" font-size="20" font-weight="600" text-anchor="end">{text}</text>')
    return f'''<div class="race" data-over="{a - r},{a + r}"><svg class="scale" viewBox="0 0 724 452" role="img" aria-label="A small road course seen from above, with a bridge. Two cars are stuck in the driving lane while two others go by in the passing lane.">
<g fill="none" stroke="none">{guides}</g>{road()}
<path d="M{lx+nx*22:.1f} {ly+ny*22:.1f}L{lx-nx*22:.1f} {ly-ny*22:.1f}" stroke="#ee6c1f" stroke-width="5"/>
<g class="low">{cars}</g><g>{road(a - r, a + r, False, True)}</g><g class="high"></g>
<text x="{lx:.0f}" y="{ly+44:.0f}" font-size="20" font-weight="600" text-anchor="middle">Lane changer</text>{labels}</svg></div>'''

if __name__ == "__main__":
    for lane in (1, 2): print("lane", lane, *(f"{w}: {length(slot(lane, w)) / INCH / 12:.2f} ft" for w in "LR"))
    print("crossing", crossing(), [MID[i] for i in crossing()])
    turn = lambda i: abs((math.atan2(*reversed([q - p for p, q in zip(MID[i], MID[(i+3) % N])])) - math.atan2(*reversed([q - p for p, q in zip(MID[i-3], MID[i])])) + math.pi) % (2 * math.pi) - math.pi)
    lap = length(MID)
    print("lap", lap, "tightest radius", min((3 * lap / N / max(turn(i), 1e-6), i) for i in range(N)))
