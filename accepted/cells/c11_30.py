"""c11_30: the business-centre row along Кукуш (Електрон, Инкомс), the А1 hall and the
two old sheds, with their parking court.

The map has no light poles and no waste points on these service roads, so the cell adds
what a working business park has: steel lamp posts along the drives, groups of grey metal
waste containers by the entrances, a bench or two by the glass door, and a worn gravel
strip where staff walk from the parking to the doors.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

BC = "w155039757"        # Бизнес център Електрон, 8 floors
INK = "w155039747"       # Инкомс, 5 floors
A1 = "w155040455"        # А1 сграда 4, hall
# roller shutters the cell draws on the А1 hall itself: arch/utility hall() cuts door
# openings but only fills them when the wall base is less than 1 m below ground
# (o.v < 1), so the override sets doors:false and we hang them on the solid wall.
SHUT = (("#8a8f8c", "#666b68"), ("#77857b", "#5a665e"), ("#8b8274", "#696155"),
        ("#7c8286", "#5f6467"), ("#96897a", "#71665a"))
GRASSY = ("grass", "yard", "industrial", "parking", "bare")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "parking": .0}


def _sf(cell):
    return surfaces(cell)


def _cls(sf, x, y):
    pt = Point(x, y)
    for k in ("building", "carriageway", "pavement", "path_paved", "water", "path_unpaved",
              "grass", "wood", "yard", "parking", "industrial", "bare"):
        g = sf.get(k)
        if g is not None and g.contains(pt):
            return k
    return None


def _out_normal(b, i):
    p = np.array(b.ring[i], float); q = np.array(b.ring[(i + 1) % len(b.ring)], float)
    d = q - p; n = np.array([d[1], -d[0]]); n /= np.linalg.norm(n) or 1
    mid = (p + q) / 2; c = np.array(b.poly().centroid.coords[0])
    if np.dot(n, mid - c) < 0: n = -n
    return n


def _pois_pt(bid, edge, at):
    """World point of a facade POI (metres along the edge)."""
    b = D.by_id[bid]; i = edge
    p = np.array(b.ring[i], float); q = np.array(b.ring[(i + 1) % len(b.ring)], float)
    d = q - p; L = np.linalg.norm(d); d /= L
    return p + d * min(at, L - .5), d, _out_normal(b, i)


def _shutter_doors(cell, m, lod, bids):
    """Roller shutters on the street-facing wall: leaf, slat lines, bottom bar, lintel
    and a small canopy. Depths kept >= 2 cm apart so nothing flickers."""
    r = rng(cell, "doors")
    bx = D.cells[cell]["bounds"]
    for bid in bids:
        b = D.by_id[bid]
        # only walls whose both ends are inside the cell box: the А1 hall reaches over
        # the boundary and the shutter must stay on our side of the line
        def ins(pt): return bx[0] <= pt[0] <= bx[2] and bx[1] <= pt[1] <= bx[3]
        free = [e for e in b.edges if e["party"] < .5
                and ins(b.ring[e["i"]]) and ins(b.ring[(e["i"] + 1) % len(b.ring)])]
        if not free: continue
        e = min(free, key=lambda e: e.get("road_dist", 99))
        i = e["i"]
        w = Wall(b.ring[i], b.ring[(i + 1) % len(b.ring)], b.z0, b.z1)
        if w.L < 5: continue
        n = max(1, round(w.L / 8)); s = w.L / n
        wd = min(3.6, s - 1.5); h = min(3.6, (b.z1 - b.zg) - 1.6); v0 = b.zg - b.z0
        if wd < 1.2 or h < 2.2 or v0 < 0: continue
        leaf, dark = r.choice(SHUT)
        for k in range(n):
            u = k * s + (s - wd) / 2
            m.panel("pvc", w, u, v0, wd, h, .06, leaf)
            for j in (1, 2, 3):
                m.panel("pvc", w, u, v0 + h * j / 4 - .02, wd, .04, .09, dark)
            m.block("metal_dark", w, u, v0, wd, .12, .07, .11, "#43474a")
            m.block("concrete", w, u - .12, v0 + h, wd + .24, .14, .04, .10, "#a19d93")
            m.block("concrete", w, u - .35, v0 + h + .18, wd + .7, .12, .04, .60, "#a5a199")


def build(cell, m, lod):
    sf = _sf(cell)
    r = rng(cell, "walks")
    _shutter_doors(cell, m, lod, (A1,))
    # worn gravel where people cross the lawn between parking and the Електрон door
    p, d, n = _pois_pt(BC, 1, 86.0)
    start = p + n * 1.0
    q = start + n * 9.0
    line = LineString([tuple(start), tuple(q)])
    g = line.buffer(.9, cap_style=2)
    if _cls(sf, *q) in ("grass", "yard", "parking", "industrial"):
        m.drape("gravel", g, .09, 2, "#d6d1c7")
    # same by the Инкомс door
    p2, d2, n2 = _pois_pt(INK, 3, 30.0)
    s2 = p2 + n2 * 1.0; q2 = s2 + n2 * 7.0
    g2 = LineString([tuple(s2), tuple(q2)]).buffer(.8, cap_style=2)
    if _cls(sf, *q2) in ("grass", "yard", "parking", "industrial"):
        m.drape("gravel", g2, .09, 2, "#d6d1c7")


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "furn")
    bx = D.cells[cell]["bounds"]
    # --- lamp posts along the service roads inside this cell, 4 m off the centre line
    seen = []
    for road in D.in_cell("roads", cell):
        if road["kind"] not in ("service", "unclassified", "residential"): continue
        line = LineString([p[:2] for p in road["pts"]])
        w = road.get("width") or 5.0
        step = 30.0
        n = max(1, int(line.length / step))
        for k in range(n + 1):
            s = line.length * k / n
            p = line.interpolate(s)
            a = line.interpolate(max(0, s - .5)); b = line.interpolate(min(line.length, s + .5))
            t = np.array([b.x - a.x, b.y - a.y]); t /= np.linalg.norm(t) or 1
            nrm = np.array([t[1], -t[0]])
            for side in (1, -1):
                x, y = p.x + nrm[0] * side * (w / 2 + 2.0), p.y + nrm[1] * side * (w / 2 + 2.0)
                if not (bx[0] + 4 < x < bx[2] - 4 and bx[1] + 4 < y < bx[3] - 4): continue
                if _cls(sf, x, y) in ("building", "carriageway", "water", "wood"): continue
                if R.in_lane(x, y, margin=.8): continue
                if any((x - sx) ** 2 + (y - sy) ** 2 < 18 ** 2 for sx, sy in seen): continue
                seen.append((x, y))
                face = math.degrees(math.atan2(p.y - y, p.x - x))
                yield "lights/lamp_steel", x, y, ground(x, y) + .06, face, 1.0
    # --- waste container groups by the entrances
    def ok(x, y):
        return (bx[0] + 2 < x < bx[2] - 2 and bx[1] + 2 < y < bx[3] - 2
                and not R.in_lane(x, y) and _cls(sf, x, y) not in ("building", "carriageway", "water"))
    for bid, edge, at in ((BC, 1, 78.0), (BC, 1, 95.0), (INK, 3, 26.0), (A1, 7, 20.0)):
        b = D.by_id[bid]
        p, d, n = _pois_pt(bid, edge, at)
        spot = None
        for dn in (3.0, 2.0, 4.5):
            x, y = p + n * dn
            if ok(x, y):
                spot = (x, y); break
        if spot is None: continue
        x, y = spot
        rot = math.degrees(math.atan2(d[1], d[0]))
        yield "furniture/container", x, y, ground(x, y) + .06, rot, 1.0
        sx, sy = x - d[0] * 2.6 + n[0] * .6, y - d[1] * 2.6 + n[1] * .6
        if not ok(sx, sy): continue
        second = "furniture/container_green" if r.random() < .4 else "furniture/bin_steel"
        yield second, sx, sy, ground(sx, sy) + .06, rot, 1.0
    # --- benches by the Електрон glass door
    p, d, n = _pois_pt(BC, 1, 88.0)
    for k in (-3.2, 3.2):
        x, y = p + n * 2.2 + d * k
        c = _cls(sf, x, y)
        if c in ("pavement", "path_paved", "grass", "yard", "parking", "industrial", "bare") and not R.in_lane(x, y):
            yield "furniture/bench", x, y, ground(x, y) + _DZ.get(c, .06), math.degrees(math.atan2(n[1], n[0])), 1.0