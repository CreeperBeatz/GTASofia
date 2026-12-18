"""c04_10 - bus depot "Zemlyane" and the Sofia metro line.

What this cell file draws (no ground module covers rail_subway):
  - the depot tracks: ballast bed, rails, concrete sleepers near the switch
    ladder, catenary masts + wires on the electrified main line only
  - yard furniture: painted bus bays, wheel stops, oil stains, gravel aprons
  - place(): the parked depot buses, a service van, a container

Sizes in metres. Ground here is flat around -2.0 south of the tracks and
drops to about -4.5 in the yard north of them; everything is draped or
sampled against ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng
from ks import roads as RO

CELL = "c04_10"

RAIL_OFF = .7525                 # rail centre from track centre (1435 gauge + head)
RAIL_W = .13
BALLAST_DZ = .09                 # above every surface the tracks cross (grass .06, patches .08)
RAIL_DZ = .175                   # rail head: stays under the 0.2 m lane threshold
SLEEP_DZ = .12
SLEEP_W, SLEEP_L = 2.5, .26
MARK_DZ = .10
WIRE_H = 5.55                    # contact wire above rail head
MAST_STEP = 45.0
MAST_OFF = 2.6                   # mast stands this far north of the track centre

def _box():
    x0, y0, x1, y1 = D.cells[CELL]["bounds"]
    return shapely.box(x0, y0, x1, y1)

def _tracks():
    """[(clipped centre line, is_mainline)] for every surface rail_subway way."""
    box = _box(); out = []
    for r in D.roads:
        if r["kind"] != "rail_subway" or r.get("tunnel") or len(r["pts"]) < 2: continue
        L = shapely.LineString([p[:2] for p in r["pts"]])
        if not L.intersects(box): continue
        seg = L.intersection(box)
        t = r.get("tags") or {}
        main = t.get("electrified") == "contact_line" and not t.get("service")
        for g in (seg.geoms if hasattr(seg, "geoms") else [seg]):
            if g.geom_type != "LineString" or g.length < 2: continue
            out.append((g, main))
    return out

def _ballast(m, tracks, lod):
    polys = [g.buffer(1.7, cap_style=2) for g, _ in tracks]
    u = shapely.union_all(polys)
    m.drape("ballast", u, BALLAST_DZ, 3. if lod == 0 else 8.)

def _rails(m, g):
    """Two rail strips sampled on the ground, one quad per 3 m per rail."""
    n = max(2, int(g.length / 3) + 1)
    ps = np.array([[p.x, p.y] for p in (g.interpolate(i / (n - 1), normalized=True) for i in range(n))])
    d = np.diff(ps, axis=0); d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    nrm = np.column_stack([-d[:, 1], d[:, 0]])
    for s in (RAIL_OFF, -RAIL_OFF):
        a0 = ps[:-1] + nrm * (s - RAIL_W / 2); a1 = ps[:-1] + nrm * (s + RAIL_W / 2)
        b0 = ps[1:] + nrm * (s - RAIL_W / 2); b1 = ps[1:] + nrm * (s + RAIL_W / 2)
        for i in range(len(a0)):
            m.quad("rail",
                   (*a0[i], ground(*a0[i]) + RAIL_DZ), (*a1[i], ground(*a1[i]) + RAIL_DZ),
                   (*b1[i], ground(*b1[i]) + RAIL_DZ), (*b0[i], ground(*b0[i]) + RAIL_DZ))

def _sleepers(m, g, sw):
    """Concrete sleepers where the line runs through the switch ladder."""
    n = max(2, int(g.length / .9) + 1)
    ps = np.array([[p.x, p.y] for p in (g.interpolate(i / (n - 1), normalized=True) for i in range(n))])
    d = np.diff(ps, axis=0); d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    nrm = np.column_stack([-d[:, 1], d[:, 0]])
    mid = (ps[:-1] + ps[1:]) / 2
    S = np.array([(p.x, p.y) for p in sw])
    keep = len(S) and np.sqrt(((mid[:, None, :] - S[None]) ** 2).sum(-1)).min(axis=1) <= 12
    for i in np.nonzero(keep)[0]:
        u = nrm[i] * (SLEEP_W / 2)
        v = d[i] * (SLEEP_L / 2)
        c = mid[i]
        m.quad("flat", (*(c - u - v), ground(*(c - u - v)) + SLEEP_DZ), (*(c + u - v), ground(*(c + u - v)) + SLEEP_DZ),
               (*(c + u + v), ground(*(c + u + v)) + SLEEP_DZ), (*(c - u + v), ground(*(c - u + v)) + SLEEP_DZ),
               color="#6b675e")

def _catenary(m, g, r):
    """Masts on the north side + contact wire with sag; skipped where a mast would stand in a lane."""
    tops = []
    us = list(np.arange(3, max(4., g.length - 2), MAST_STEP))
    for u in us:
        p = g.interpolate(min(u, g.length))
        q = g.interpolate(min(u + 1, g.length)).coords[0]
        w = g.interpolate(max(u - 1, 0)).coords[0]
        d = np.array([q[0] - w[0], q[1] - w[1]]); d /= max(np.hypot(*d), 1e-9)
        nrm = np.array([-d[1], d[0]])
        if nrm[1] < 0: nrm = -nrm
        x, y = p.x + nrm[0] * MAST_OFF, p.y + nrm[1] * MAST_OFF
        wx, wy = p.x + nrm[0] * .8, p.y + nrm[1] * .8
        tops.append((wx, wy, ground(wx, wy) + WIRE_H))
        if RO.in_lane(x, y, .3): continue
        z = ground(x, y)
        m.tube("metal", [(x, y, z), (x, y, z + 6.3)], .09, 6, "#63665f")
        m.tube("metal", [(x, y, z + 6.05), (wx, wy, tops[-1][2] + .3)], .04, 5, "#63665f")
        m.tube("metal", [(x, y, z + 4.6), (wx, wy, tops[-1][2] + .1)], .03, 4, "#63665f")
    if len(tops) < 2: return
    wp = []
    def add(p):
        if wp and max(abs(wp[-1][0] - p[0]), abs(wp[-1][1] - p[1]), abs(wp[-1][2] - p[2])) < 1e-6: return
        wp.append(p)
    for i in range(len(tops) - 1):
        a, b = tops[i], tops[i + 1]
        for t in np.linspace(0, 1, 7):
            add((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - .22 * math.sin(math.pi * t)))
    add(tops[-1])
    m.tube("rail", wp, .018, 4, "#4c4a46")

def _yard(m, r):
    """Painted bus bays, wheel stops and oil stains in the depot yard."""
    rows = [(522., -922., -897., 0.), (547., -924., -911., 180.)]
    for y, xa, xb, ang in rows:
        xs = np.arange(xa, xb + .1, 12.5)
        for x in xs:
            for side in (-2.2, 2.2):                    # bay lines either side of the bus
                a = (x + side - .07, y - 6.2); b = (x + side + .07, y - 6.2)
                c = (x + side + .07, y + 6.2); d = (x + side - .07, y + 6.2)
                m.quad("marking", (*a, ground(*a) + MARK_DZ), (*b, ground(*b) + MARK_DZ),
                       (*c, ground(*c) + MARK_DZ), (*d, ground(*d) + MARK_DZ), color="#c9c6ba")
            if r.random() < .7:                          # wheel stop at the head of the bay
                xw, yw = x, y + 6.6
                m.box("concrete", (xw, yw, ground(xw, yw) + .07), (1.8, .28, .14), 0., "#a19d93")
    for _ in range(14):                                  # oil / damp stains
        x = r.uniform(-995, -880); y = r.uniform(516, 596)
        rad = r.uniform(.5, 1.6)
        m.drape("flat", Point(x, y).buffer(rad, 7), .075, 1.5, r.choice(["#4a463f", "#55504a", "#3f3d38"]))
    for x, y, w, h in [(-961, 594, 10, 6), (-944, 566, 8, 5), (-897, 534, 9, 6)]:   # gravel aprons at the hard standings
        m.drape("gravel", Polygon([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]), .09, 2.5)

def build(cell, m, lod):
    r = rng(CELL, "tracks")
    tracks = _tracks()
    if not tracks: return
    _ballast(m, tracks, lod)
    if lod: return                                       # far away: the bed alone reads as tracks
    sw = [Point(p["x"], p["y"]) for p in D.points.get("switch", [])
          if _box().buffer(20).contains(Point(p["x"], p["y"]))]
    for g, main in tracks:
        _rails(m, g)
        if sw: _sleepers(m, g, sw)
        if main: _catenary(m, g, r)
    _yard(m, rng(CELL, "yard"))

def place(cell):
    """Depot buses in the free corners of the yard, a service van, a container."""
    buses = [(-922, 522, 0.), (-909.5, 522, 0.), (-897, 522, 0.),
             (-924, 547, 180.), (-912, 547, 180.),
             (-930, 632, 0.), (-917, 632, 0.), (-904, 632, 0.)]
    for x, y, a in buses:
        yield "vehicles/bus", x, y, ground(x, y), a + rng("c04_10", "busrot").uniform(-2, 2), 1.0
    yield "vehicles/ducato", -944, 566, ground(-944, 566), 51., 1.0
    yield "vehicles/minivan", -958, 545, ground(-958, 545), 131., 1.0
    yield "furniture/container_green", -968, 556, ground(-968, 556), 20., 1.0