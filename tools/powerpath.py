"""The moving drawing of one lane's power: transformer, two controllers, one shared rail, two cars.

The AC wave travels down the wires. Each diode lets through one half of it, so
the orange halves reach car 1A and the blue halves reach car 1B. Diodes point
the same way as in the track wiring and car wiring schematics. site.js moves the
wave along the wires drawn here; without it, the drawing shows one moment.
"""
import math

MID, A, B = 250, 130, 370           # the middle of the drawing, and the two drivers' columns
WAVE, HEIGHT = 120, 23              # length and height of the wave
STEP = 4
ORANGE, BLUE = "#ee6c1f", "#2b8fc4"
CALL = '''<div class="call"><p>Slowed down a lot: the real wave repeats 60 times a second on 60 Hz house power. M is the motor.</p><button type="button" hidden>Pause</button></div>'''

def curve(x0, y0, x1, y1):
    k, out = (y1 - y0) * 0.55, []
    for i in range(61):
        t = i / 60; u = 1 - t
        out.append((u**3 * x0 + 3 * u * u * t * x0 + 3 * u * t * t * x1 + t**3 * x1,
                    u**3 * y0 + 3 * u * u * t * (y0 + k) + 3 * u * t * t * (y1 - k) + t**3 * y1))
    return out

def wire(points, start):
    """Even steps along the line: x, y and the direction across it. Returns them and where the next wire starts."""
    run = [0]
    for p, q in zip(points, points[1:]): run.append(run[-1] + math.dist(p, q))
    n, out, j = max(1, round(run[-1] / STEP)), [], 0
    for i in range(n + 1):
        s = run[-1] * i / n
        while j < len(run) - 2 and run[j + 1] < s: j += 1
        (ax, ay), (bx, by) = points[j], points[j + 1]
        d = run[j + 1] - run[j]; f = (s - run[j]) / d
        out.append((ax + (bx - ax) * f, ay + (by - ay) * f, (by - ay) / d, -(bx - ax) / d, start + s))
    return out, start + run[-1]

def wires():
    """name, the halves it carries (a, b or both), and its points"""
    out = []
    trunk, s1 = wire([(MID, 62), (MID, 98)], 0)
    out.append(("ab", trunk))
    for x, half in ((A, "a"), (B, "b")):
        to, s2 = wire(curve(MID, 98, x, 188) + [(x, 284)], s1)
        on, s3 = wire([(x, 284), (x, 322)] + curve(x, 322, MID, 412)[1:], s2)
        out += [("ab", to), (half, on)]
    rail, s4 = wire([(MID, 412), (MID, 474)], s3)
    out.append(("ab", rail))
    for x, half in ((A, "a"), (B, "b")):
        to, s5 = wire(curve(MID, 474, x, 556), s4)
        on, _ = wire([(x, 556), (x, 652)], s5)
        out += [("ab", to), (half, on)]
    return out

def hump(points, side, time=0):
    """The part of the wave on one side of the wire, as a filled shape. site.js has the same sum."""
    top = []
    for x, y, nx, ny, s in points:
        v = max(0, side * math.sin(2 * math.pi * (time - s / WAVE))) * HEIGHT * side
        top.append((x + nx * v, y + ny * v))
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in top + [p[:2] for p in points[::-1]]) + "Z"

def diode(x, y, down):
    s = 1 if down else -1
    return (f'<g class="part"><path d="M{x-13} {y-11*s}H{x+13}L{x} {y+9*s}Z"/><path class="bar" d="M{x-14} {y+11*s}H{x+14}"/></g>')

def drawing():
    lines = wires()
    base = "".join("<path d=\"M" + "L".join(f"{p[0]:.1f} {p[1]:.1f}" for p in pts) + "\"/>" for _, pts in lines)
    waves = ""
    for halves, pts in lines:
        data = " ".join(",".join(f"{v:.2f}".rstrip("0").rstrip(".") for v in p) for p in pts)
        waves += f'<g class="wave" data-wire="{data}">' + "".join(f'<path data-side="{side}" fill="{c}" d="{hump(pts, side)}"/>' for h, side, c in (("a", 1, ORANGE), ("b", -1, BLUE)) if h in halves) + "</g>"
    def body(x, c):
        return f'<rect x="{x-52}" y="546" width="104" height="142" rx="24" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="3"/>'
    motor = lambda x, y: f'<g class="part"><circle cx="{x}" cy="{y}" r="17"/><text x="{x}" y="{y+7}" text-anchor="middle">M</text></g>'
    box = lambda x, t: f'<g class="part"><rect x="{x-58}" y="196" width="116" height="42" rx="6"/><text x="{x}" y="224" text-anchor="middle">Driver {t}</text></g>'
    return f'''<div class="power" data-wave="{WAVE}" data-height="{HEIGHT}"><svg class="scale" viewBox="0 0 540 724" role="img" aria-label="The power for one lane. The AC wave leaves the transformer and splits to two controllers. Each controller’s diode passes one half of the wave. Both halves share one rail, and the diode in each car lets in only that car’s half.">
<rect x="{MID-5}" y="404" width="10" height="78" fill="#e6ab12" stroke="#111"/>
{body(A, ORANGE)}{body(B, BLUE)}
<path class="back" d="M{A} 652V708H500V35H{MID+96}M{B} 652V708"/><circle class="joint" cx="{B}" cy="708" r="6"/>
<g class="wires">{base}</g>{waves}
<g class="part"><rect x="{MID-96}" y="8" width="192" height="54" rx="12" style="fill:#4b8bdd"/><text x="{MID}" y="42" text-anchor="middle" style="fill:#111">AC transformer</text></g>
{box(A, "1A")}{box(B, "1B")}{diode(A, 284, True)}{diode(B, 284, False)}
{diode(A, 590, True)}{motor(A, 640)}{motor(B, 594)}{diode(B, 646, False)}
<g class="names"><text x="{A-34}" y="291" text-anchor="end">Diode</text><text x="{B+34}" y="291">Diode</text>
<text x="{MID-34}" y="437" text-anchor="end">One rail</text><text x="{MID-34}" y="461" text-anchor="end">for both</text>
<text x="{A-62}" y="612" text-anchor="end">Car</text><text x="{A-62}" y="636" text-anchor="end">1A</text><text x="{B+62}" y="612">Car</text><text x="{B+62}" y="636">1B</text>
<text transform="translate(524 380) rotate(-90)" text-anchor="middle">Back along the other rail</text></g></svg></div>'''
