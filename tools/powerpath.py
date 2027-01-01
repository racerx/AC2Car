"""The moving drawing of one lane's power, left to right: transformer, two controllers, one lane with two cars.

The AC wave travels along the wires. Each diode passes one half of it, so the
orange halves reach car 1A and the blue halves reach car 1B. Nothing flows past
a controller until its trigger is pulled. Diodes point the same way as in the
track wiring and car wiring schematics. site.js moves the wave, triggers and
cars; without it, the drawing shows one moment.
"""
import math

MID, A, B = 274, 178, 370           # heights of the live rail and of the two drivers' wires
WAVE, HEIGHT = 110, 23              # length and height of the wave
STEP = 4
ORANGE, BLUE = "#ee6c1f", "#2b8fc4"
ROAD = (640, 1110)                  # the lane, from left to right
CALL = '''<div class="call"><p>Both drivers pull their triggers, so each car runs on its own half.</p><button type="button" hidden>Pause</button></div>'''

SPLIT, JOIN = 190, 590              # where the wire divides and where it comes back together

def wire(x0, x1, y):
    """A level run of wire: x, y, the direction of the top of the wave, and how far along the wave it is."""
    n = max(1, round((x1 - x0) / STEP))
    return [(x0 + (x1 - x0) * i / n, y, 0, -1, x0 + (x1 - x0) * i / n) for i in range(n + 1)]

def wires():
    """Each level run, and the halves it carries: side of the wave, color, and whose trigger it waits for."""
    a, b = (1, ORANGE), (-1, BLUE)
    out = [(wire(140, SPLIT, MID), [(*a, ""), (*b, "")])]
    for y, who, own in ((A, "a", a), (B, "b", b)):
        out += [(wire(SPLIT, 330, y), [(*a, ""), (*b, "")]), (wire(330, 440, y), [(*a, who), (*b, who)]), (wire(440, JOIN, y), [(*own, who)])]
    out.append((wire(JOIN, ROAD[1], MID), [(*a, "a"), (*b, "b")]))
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

def car(x, name, colour, up):
    return f'''<g class="racer" data-who="{name[-1].lower()}" transform="translate({x} 254)"><rect class="glow" x="-60" y="-35" width="120" height="70" rx="22" fill="{colour}" opacity=".5"/>
<path d="M-34-30V30M32-30V30" stroke="#111" stroke-width="18"/><rect x="-53" y="-27" width="106" height="54" rx="17" fill="{colour}" stroke="#111" stroke-width="2"/><path d="M-51-24V24" stroke="#111" stroke-width="5"/>
<path d="M30-20V20" stroke="#111" stroke-width="3"/>{diode(30, 0, -90 if up else 90, .8)}<text x="-14" y="8" text-anchor="middle" style="fill:#111">{name}</text></g>'''

def drawing():
    lines = wires()
    base = f'<path d="M140 {MID}H{SPLIT}M{JOIN} {A}H{SPLIT}V{B}H{JOIN}ZM{JOIN} {MID}H{ROAD[0]}"/>'
    waves = ""
    for pts, halves in lines:
        data = " ".join(",".join(f"{v:.2f}".rstrip("0").rstrip(".") for v in p) for p in pts)
        waves += f'<g class="wave" data-wire="{data}">' + "".join(f'<path data-side="{side}" data-who="{who}" fill="{c}" d="{hump(pts, side)}"/>' for side, c, who in halves) + "</g>"
    l, r = ROAD
    station = lambda y, t: f'<path d="M322 {y-24}V{y-34}" stroke="#111" stroke-width="7"/><g class="part"><rect x="268" y="{y-24}" width="124" height="48" rx="6"/><text x="330" y="{y+7}" text-anchor="middle">Driver {t}</text></g>'
    return f'''<div class="power" data-wave="{WAVE}" data-height="{HEIGHT}" data-road="{l},{r}"><svg viewBox="0 0 1120 412" role="img" aria-label="The power for one lane, from left to right. The AC wave leaves the transformer and splits to two controllers. When a driver pulls the trigger, a diode passes that driver’s half of the wave to the lane. Both halves share one rail, and the diode in each car lets in only its own half.">
<defs><clipPath id="lane"><rect x="{l}" y="190" width="{r-l}" height="128"/></clipPath></defs>
<path d="M{l} 194H{r}V314H{l}Z" fill="#3a3d40"/><path d="M{l} 194H{r}M{l} 314H{r}" stroke="#fff" stroke-width="3"/><path d="M{l} 234H{r}M{l} {MID}H{r}" stroke="#d98a55" stroke-width="9"/><path d="M{l} 254H{r}" stroke="#000" stroke-width="5"/>
<path class="back" d="M{r-14} 234V22H75V224"/><circle class="joint" cx="{r-14}" cy="234" r="6"/>
<g class="wires">{base}</g>{waves}
<g class="part"><rect x="8" y="224" width="134" height="100" rx="14" style="fill:#4b8bdd"/><text x="75" y="268" text-anchor="middle">AC</text><text x="75" y="294" text-anchor="middle">transformer</text></g>
{controller(330, A-26, "a")}{controller(330, B-26, "b")}<circle cx="{SPLIT}" cy="{MID}" r="6" class="dot"/><circle cx="{JOIN}" cy="{MID}" r="6" class="dot"/>{station(A, "1A")}{station(B, "1B")}{diode(440, A, 0)}{diode(440, B, 180)}
<g clip-path="url(#lane)">{car(790, "1A", ORANGE, True)}{car(1000, "1B", BLUE, False)}</g>
<g class="names"><text x="440" y="{A-26}" text-anchor="middle">Diode</text><text x="440" y="{B-26}" text-anchor="middle">Diode</text>
<text x="{(l+r)/2:g}" y="346" text-anchor="middle">Lane 1: both cars share one slot</text>
<text x="720" y="50" text-anchor="middle">Back to the transformer along the other rail</text></g></svg></div>'''
