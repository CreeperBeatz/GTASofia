"""c59_08 - the north end of the NPZ: the long hall w221459293 behind its yard fence with
the kiosk and two houses inside, the 1980s hall w221459452 to the north, and two little
sheds by the Todoro road. The ground here is raw mottled terrain: lay gravel over the yard
and the shed plots, worn desire paths from every door to the road, and street lamps
(there are no light_pole points anywhere in this region)."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAD_DZ = 0.14          # gravel pad: above the ground module's grass_dry blobs (+.09-.115)
PATH_DZ = 0.07         # worn path sheet
LAMP_STEP = 32.0
LAMP_OFF = 2.8


def _cls(cell, sf, x, y):
    for k, g in sf.items():
        if g is not None and g.contains(Point(x, y)):
            return k
    return None


def _lamp_geom(m, x, y, z, rot):
    """A grey metal post with one curved arm over the road (SOFIA.md)."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    def P(u, v, zz): return (x + u * ca - v * sa, y + u * sa + v * ca, z + zz)
    m.tube("metal_dark", [P(0, 0, 0), P(0, 0, 6.2)], .07, 6, "#7d8286")
    m.tube("metal_dark", [P(0, 0, 5.6), P(.25, 0, 6.1), P(.7, 0, 6.35), P(1.3, 0, 6.4)], .05, 5, "#7d8286")
    m.box("lamp", P(1.45, 0, 6.32), (.55, .28, .1), math.degrees(a), "#c9cdc9")


def _lamps(cell, m, sf, ways):
    cb = cell_box(cell)
    trees = [Point(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    seen = []
    for r, ln in ways:
        w = r.get("width") or 6.5
        L = ln.length
        d = np.array(ln.coords[-1]) - np.array(ln.coords[0]); d = d / np.hypot(*d)
        n = np.array([-d[1], d[0]])
        for side in (1, -1):
            s = 14.0
            while s < L - 6:
                p = ln.interpolate(s)
                x, y = p.x + n[0] * side * (w / 2 + LAMP_OFF), p.y + n[1] * side * (w / 2 + LAMP_OFF)
                s += LAMP_STEP
                if not cb.buffer(-3).contains(Point(x, y)): continue
                if R.in_lane(x, y): continue
                c = _cls(cell, sf, x, y)
                if c in ("building", "carriageway", "pitch", "water"): continue
                if any(math.hypot(t.x - x, t.y - y) < 2.5 for t in trees): continue
                if any(math.hypot(x - a, y - b) < 14 for a, b in seen): continue
                seen.append((x, y))
                z = ground(x, y) + (0.13 if c in ("pavement", "path_paved") else 0.06)
                _lamp_geom(m, x, y, z, math.degrees(math.atan2(p.y - y, p.x - x)))


def build(cell, m, lod):
    sf = surfaces(cell)
    cb = cell_box(cell)
    S = 1.0 if lod == 0 else 4.0      # coarser drape grid at distance keeps lod1 under the tri limit

    def drape(geom, dz, step):
        g = geom.intersection(cb)
        if g is not None and not g.is_empty:
            m.drape("gravel", g, dz, step * S)

    # ---- the Todoro street through the cell
    ways = [(r, LineString(r["pts"])) for r in D.in_cell("roads", cell)
            if r["kind"] in ("unclassified", "service", "residential") and len(r["pts"]) > 1]
    road = ways[0][1] if ways else None

    # ---- gravel: the whole fenced yard, plus small plots around the sheds outside it
    fence = None
    for l in D.in_cell("lines", cell):
        pts = l["pts"]
        if len(pts) > 3:
            poly = Polygon(pts + [pts[0]])
            if not poly.is_valid: poly = poly.buffer(0)
            if poly.area > 400:
                fence = poly
    in_ids = ("w221459293", "w1357797052", "w1357797051")     # inside the fence
    out_ids = ("w221459452", "m3012320139", "m3010320061", "m3009620048")
    rings_in = [Polygon(D.by_id[i].ring) for i in in_ids if i in D.by_id]
    rings_out = [Polygon(D.by_id[i].ring) for i in out_ids if i in D.by_id]
    keep = shapely.union_all([g for k, g in sf.items()
                              if g is not None and k in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "pitch", "water", "wood", "track")])
    pads = []
    if fence is not None and rings_in:
        pads.append(fence.difference(shapely.union_all(rings_in)).difference(keep))
    if rings_out:
        u = shapely.union_all(rings_out)
        halo = u.buffer(8.0).difference(u).difference(keep)
        if fence is not None:
            halo = halo.difference(fence)
        pads.append(halo)
    pads = [p for p in pads if p is not None and not p.is_empty]
    if pads:
        drape(shapely.union_all(pads), PAD_DZ, 3.0)

    # ---- worn desire paths: every door of the outbuildings to the kerb
    if road is not None:
        for i in in_ids + out_ids:
            if i not in D.by_id: continue
            c = Polygon(D.by_id[i].ring).centroid
            q = road.interpolate(road.project(Point(c.x, c.y)))
            if math.hypot(q.x - c.x, q.y - c.y) < 4: continue
            drape(LineString([(c.x, c.y), (q.x, q.y)]).buffer(0.9), PATH_DZ, 2.0)

    if lod == 0:
        _lamps(cell, m, sf, ways)


def place(cell):
    # benches and a picnic table in the fenced yard, bins by the kiosk and the house
    for x, y, rot in ((10034, 153, 200), (10026, 161, 90)):
        yield "furniture/bench_iron", x, y, ground(x, y) + .09, rot, 1.0
    for x, y, rot in ((10056, 151, 30), (10047, 118, 120)):
        yield "furniture/picnic_table", x, y, ground(x, y) + .09, rot, 1.0
    for x, y in ((10033.5, 140.5), (10024, 172)):
        yield "furniture/bin_steel", x, y, ground(x, y) + .09, 0, 1.0
    # a couple of containers on the open plots by the sheds
    yield "furniture/container", 10107, 54, ground(10107, 54) + .06, 45, 1.0
    yield "furniture/container", 10133, 138, ground(10133, 138) + .06, 130, 1.0