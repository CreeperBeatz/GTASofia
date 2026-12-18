"""c10_31: the row of МВР (Interior Ministry) warehouse halls along the diagonal service
road, north of the towers. Plain working yard: no plaza, no plaza furniture - just what
a depot needs: bins by the office doors, a worn cart track between the halls, and a
bench by the gate where the guard checks the pass.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

HALLS = ("w109384018", "w166921815", "w109384328", "w109384392", "w166921128", "w109384393")
OFFICE = "w362482467"
# roller-shutter leaves the cell draws itself: arch/utility hall() cuts door openings
# but only fills them when the wall base is less than 1 m below ground (o.v < 1), so
# with the override doors:false we hang the shutters on the solid wall from here.
SHUT = (("#8a8f8c", "#666b68"), ("#77857b", "#5a665e"), ("#8b8274", "#696155"),
        ("#7c8286", "#5f6467"), ("#96897a", "#71665a"))
GRASSY = ("grass", "yard", "industrial", "bare")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06}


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


def _door(b):
    cands = [e for e in b.edges if e.get("road") and e["party"] < .5]
    if not cands: cands = [e for e in b.edges if e["party"] < .5]
    e = min(cands, key=lambda e: e.get("road_dist", 99))
    i = e["i"]; p = np.array(b.ring[i], float); q = np.array(b.ring[(i + 1) % len(b.ring)], float)
    return (p + q) / 2, _out_normal(b, i)


def _shutter_doors(cell, m, lod, bids):
    """Roller shutters on the street-facing wall of each hall: leaf, slat lines, bottom
    bar, lintel and a small canopy. Depths kept >= 2 cm apart so nothing flickers."""
    r = rng(cell, "doors")
    bx = D.cells[cell]["bounds"]
    for bid in bids:
        b = D.by_id[bid]
        # only walls whose both ends are inside the cell box: two halls reach over the
        # boundary and the shutter must stay on our side of the line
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
    r = rng(cell, "tracks")
    _shutter_doors(cell, m, lod, HALLS)
    # worn cart track along the row of halls, between the doors and the drive
    row = [D.by_id[b] for b in HALLS]
    pts = []
    for b in row:
        pt, n = _door(b)
        pts.append(pt + np.array(n) * 3.0)
    if len(pts) > 1:
        line = LineString([tuple(p) for p in pts])
        g = line.buffer(1.6, cap_style=1)
        # keep it off the carriageway: only drape where the ground is not road
        keep = g.intersection(sf.get("industrial") or Point(0, 0).buffer(0))
        if not keep.is_empty and keep.area > 4:
            m.drape("soil", keep, .085, 2, "#c9c1b2")
    # gravel pads in front of the two office doors
    for bid in (HALLS[0], OFFICE):
        b = D.by_id[bid]
        pt, n = _door(b)
        q = pt + np.array(n) * 1.6
        if _cls(sf, *q) in GRASSY:
            m.drape("gravel", Point(q).buffer(2.0, resolution=8), .095, 2, "#d5d0c6")


def place(cell):
    sf = _sf(cell)
    r = rng(cell, "furn")
    # bins by every hall door that faces the drive
    for bid in (*HALLS, OFFICE):
        b = D.by_id[bid]
        pt, n = _door(b)
        t = np.array([-n[1], n[0]])
        for k in (2.4, -3.0):
            x, y = pt + np.array(n) * 2.2 + np.array(t) * k
            if R.in_lane(x, y):
                out = R.push_out(x, y, 1.0)
                if out is None: continue
                x, y = out
            if _cls(sf, x, y) in ("building", "carriageway", "water"): continue
            yield "furniture/bin_steel", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0
        # one hall gets a pair of big containers by its roller door
        if bid in (HALLS[2], HALLS[5]):
            x, y = pt + np.array(n) * 3.4 - np.array(t) * 1.5
            if not R.in_lane(x, y):
                yield "furniture/container", x, y, ground(x, y) + .06, math.degrees(math.atan2(t[1], t[0])), 1.0
    # bench by the МВР office door
    b = D.by_id[OFFICE]; pt, n = _door(b)
    x, y = pt + np.array(n) * 2.6 + np.array([-n[1], n[0]]) * 2.4
    if _cls(sf, x, y) in GRASSY and not R.in_lane(x, y):
        yield "furniture/bench", x, y, ground(x, y) + .06, math.degrees(math.atan2(-n[1], -n[0])), 1.0