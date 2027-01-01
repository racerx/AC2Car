"""The moving drawing of one lane's power, left to right: transformer, two controllers, one lane with two cars.
There is room for a full wave before the wires divide and before each controller.

The AC wave travels along the wires. Each diode passes one half of it, so the
orange halves reach car 1A and the blue halves reach car 1B. Nothing flows past
a controller until its trigger is pulled. Diodes point the same way as in the
track wiring and car wiring schematics. site.js moves the wave, triggers and
cars; without it, the drawing shows one moment.
"""
import math

MID, A, B = 274, 178, 370           # heights of the live rail and of the two drivers' wires
WAVE, HEIGHT = 100, 23              # length and height of the wave
STEP = 4
ORANGE, BLUE = "#ee6c1f", "#2b8fc4"
CALL = '''<div class="call"><p>Both drivers pull their triggers, so each car runs on its own half.</p><button type="button" hidden>Pause</button></div>'''

BOX, GATE = 412, 546                # middle of the controllers' boxes, and the diodes
SPLIT, JOIN = 242, 650              # where the wire divides and where it comes back together

RAIL, HALF = 15, 40                 # from the slot to each rail, and to the edge of the road

def kidney():
    """The slot: an oval with a dent in the bottom, in even steps. It starts at the left and runs down first, so the rail on the driver's right is outside."""
    fine = []
    for i in range(3000):
        t = math.pi - 2 * math.pi * i / 3000
        dent = 92 * math.exp(-(math.cos(t) / 0.42) ** 2) if math.sin(t) > 0 else 0
        fine.append((970 + 232 * math.cos(t), MID + 132 * math.sin(t) - dent * math.sin(t) ** 2 if math.sin(t) > 0 else MID + 132 * math.sin(t)))
    run = [0]
    for i in range(3000): run.append(run[-1] + math.dist(fine[i], fine[(i + 1) % 3000]))
    n, out, j = round(run[-1] / STEP), [], 0
    for i in range(n):
        while run[j + 1] < run[-1] * i / n: j += 1
        out.append(fine[j % 3000])
    return out

LOOP = kidney()

def beside(i, d):
    """A point d to the driver's right of the slot, and the direction to the driver's left."""
    (ax, ay), (bx, by) = LOOP[i - 3], LOOP[(i + 3) % len(LOOP)]
    n = math.dist((ax, ay), (bx, by)); nx, ny = (by - ay) / n, -(bx - ax) / n
    return LOOP[i][0] - nx * d, LOOP[i][1] - ny * d, nx, ny

def line(d):
    return "M" + "L".join("{:.1f} {:.1f}".format(*beside(i, d)[:2]) for i in range(len(LOOP))) + "Z"

def live_rail(start):
    """The rail all the way round, with a whole number of waves so that the ends meet."""
    pts = [beside(i % len(LOOP), RAIL) for i in range(len(LOOP) + 1)]
    turns = round(len(LOOP) * STEP / WAVE)
    return [(x, y, nx * 0.72, ny * 0.72, start + turns * WAVE * i / len(LOOP)) for i, (x, y, nx, ny) in enumerate(pts)]

def wire(x0, x1, y):
    """A level run of wire: x, y, the direction of the top of the wave, and how far along the wave it is."""
    n = max(1, round((x1 - x0) / STEP))
    return [(x0 + (x1 - x0) * i / n, y, 0, -1, x0 + (x1 - x0) * i / n) for i in range(n + 1)]

def wires():
    """Each level run, and the halves it carries: side of the wave, color, and whose trigger it waits for."""
    a, b = (1, ORANGE), (-1, BLUE)
    out = [(wire(130, SPLIT, MID), [(*a, ""), (*b, "")])]
    for y, who, own in ((A, "a", a), (B, "b", b)):
        out += [(wire(SPLIT, BOX, y), [(*a, ""), (*b, "")]), (wire(BOX, GATE, y), [(*a, who), (*b, who)]), (wire(GATE, JOIN, y), [(*own, who)])]
    feed = wire(JOIN, LOOP[0][0] - RAIL, MID)
    out.append((feed + live_rail(feed[-1][4]), [(*a, "a"), (*b, "b")]))
    return out

def hump(points, side, time=0):
    """The part of the wave on one side of the wire, as a filled shape. site.js has the same sum."""
    top = []
    for x, y, nx, ny, s in points:
        v = max(0, side * math.sin(2 * math.pi * (time - s / WAVE))) * HEIGHT * side
        top.append((x + nx * v, y + ny * v))
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in top + [p[:2] for p in points[::-1]]) + "Z"

def diode(x, y, turn, size=1):
    """Points to the right; turn it by degrees."""
    return f'<g class="part" transform="translate({x} {y}) rotate({turn}) scale({size})"><path d="M-11-13V13L9 0Z"/><path class="bar" d="M11-14V14"/></g>'

def controller(x, y, who):
    """Drawn after the controller in the track wiring schematic. y is the bottom of the grip."""
    vents = "".join(f'<path d="M{250+k*74} {118-k*22}l36-10v62l-36 10Z" fill="#dfe8ff"/>' for k in range(4))
    return f'''<g transform="translate({x-29} {y-114}) scale(.12)" stroke-linejoin="round">
<path class="trigger" data-who="{who}" d="M350 445Q385 380 445 385Q480 470 560 520Q440 525 350 445Z" fill="#f3efdc" stroke="#111" stroke-width="16" transform="rotate(46 385 420)"/>
<path d="M175 130L500 30Q580 25 580 85L552 290Q540 350 440 395Q345 430 340 520Q356 620 350 720L340 900Q325 935 200 950Q130 950 130 880L165 560Q165 500 108 455Q150 420 155 330L163 170Q166 138 175 130Z" fill="#1d47b8" stroke="#111" stroke-width="16"/>
<path d="M235 540L305 575L300 900L190 905Z" fill="#163a9c"/>{vents}<circle cx="248" cy="312" r="17" fill="#cfd6e6"/><circle cx="460" cy="250" r="17" fill="#cfd6e6"/><circle cx="243" cy="890" r="15" fill="#cfd6e6"/></g>'''

def car(i, name, colour, up):
    x, y = LOOP[i]; (ax, ay), (bx, by) = LOOP[i - 3], LOOP[i + 3]
    turn = math.degrees(math.atan2(by - ay, bx - ax))
    return f'''<g class="racer" data-who="{name[-1].lower()}" transform="translate({x:.1f} {y:.1f}) rotate({turn:.1f}) scale(.82)"><rect class="glow" x="-60" y="-35" width="120" height="70" rx="22" fill="{colour}" opacity=".5"/>
<path d="M-34-30V30M32-30V30" stroke="#111" stroke-width="18"/><rect x="-53" y="-27" width="106" height="54" rx="17" fill="{colour}" stroke="#111" stroke-width="2"/><path d="M-51-24V24" stroke="#111" stroke-width="5"/>
<path d="M30-20V20" stroke="#111" stroke-width="3"/>{diode(30, 0, -90 if up else 90, .8)}<text transform="translate(-14 0) rotate({-turn:.1f})" y="8" text-anchor="middle" style="fill:#111">{name}</text></g>'''

def drawing():
    lines = wires()
    base = f'<path d="M130 {MID}H{SPLIT}M{JOIN} {A}H{SPLIT}V{B}H{JOIN}ZM{JOIN} {MID}H{LOOP[0][0] - RAIL:.1f}"/>'
    waves = ""
    for pts, halves in lines:
        data = " ".join(",".join(f"{v:.2f}".rstrip("0").rstrip(".") for v in p) for p in pts)
        waves += f'<g class="wave" data-wire="{data}">' + "".join(f'<path data-side="{side}" data-who="{who}" fill="{c}" d="{hump(pts, side)}"/>' for side, c, who in halves) + "</g>"
    top = min(range(len(LOOP)), key=lambda i: abs(LOOP[i][0] - 1060) + LOOP[i][1])
    tx, ty = beside(top, -RAIL)[:2]
    slot = " ".join(f"{x:.1f},{y:.1f}" for x, y in LOOP)
    station = lambda y, t: f'<path d="M{BOX-8} {y-24}V{y-34}" stroke="#111" stroke-width="7"/><g class="part"><rect x="{BOX-62}" y="{y-24}" width="124" height="48" rx="6"/><text x="{BOX}" y="{y+7}" text-anchor="middle">Driver {t}</text></g>'
    return f'''<div class="power" data-wave="{WAVE}" data-height="{HEIGHT}" data-start="{lines[-1][0][-len(LOOP)-1][4]:.1f}" data-slot="{slot}"><svg viewBox="0 0 1250 452" role="img" aria-label="The power for one lane, from left to right. The AC wave leaves the transformer and splits to two controllers. When a driver pulls the trigger, a diode passes that driver’s half of the wave to the lane. Both halves share one rail, and the diode in each car lets in only its own half.">
<path d="{line(0)}" fill="none" stroke="#fff" stroke-width="{2*HALF+5}"/><path d="{line(0)}" fill="none" stroke="#3a3d40" stroke-width="{2*HALF}"/><path d="{line(RAIL)}{line(-RAIL)}" fill="none" stroke="#d98a55" stroke-width="7"/><path d="{line(0)}" fill="none" stroke="#000" stroke-width="4"/>
<path class="back" d="M{tx:.1f} {ty:.1f}V22H69V224"/><circle class="joint" cx="{tx:.1f}" cy="{ty:.1f}" r="6"/>
<g class="wires">{base}</g>{waves}
<g class="part"><rect x="6" y="224" width="126" height="100" rx="14" style="fill:#4b8bdd"/><text x="69" y="268" text-anchor="middle">AC</text><text x="69" y="294" text-anchor="middle">transformer</text></g>
{controller(BOX, A-26, "a")}{controller(BOX, B-26, "b")}<circle cx="{SPLIT}" cy="{MID}" r="6" class="dot"/><circle cx="{JOIN}" cy="{MID}" r="6" class="dot"/>{station(A, "1A")}{station(B, "1B")}{diode(GATE, A, 0)}{diode(GATE, B, 180)}
{car(len(LOOP)*3//4, "1A", ORANGE, True)}{car(len(LOOP)//4, "1B", BLUE, False)}
<g class="names"><text x="{GATE}" y="{A-26}" text-anchor="middle">Diode</text><text x="{GATE}" y="{B-26}" text-anchor="middle">Diode</text>
<text x="970" y="228" text-anchor="middle">Lane 1</text><text x="970" y="254" text-anchor="middle">Both cars share one slot</text>
<text x="690" y="50" text-anchor="middle">Back to the transformer along the other rail</text></g></svg></div>'''
