"""c58_07 - NPZ Iskar industrial edge: metro entrances on the Todoro street, the U-hall,
the fenced substation yard in the north and the two football pitches to the west.
The generic modules leave the yards as raw mottled terrain and the street without lamps:
this file lays worn gravel pads and paths, benches, bins and street lamps."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PAD_DZ = 0.14          # gravel pad: above the ground module's grass_dry blobs (+.09-.115),
                      # 1 cm under the pavement sheet (.13) so nothing flickers
PATH_DZ = 0.07         # worn path sheet
LAMP_STEP = 30.0       # m between street lamps along a street
LAMP_OFF = 2.8         # m outside the carriageway edge


def _cls(cell, sf, x, y):
    for k, g in sf.items():
        if g is not None and g.contains(Point(x, y)):
            return k
    return None


def _road_ways(cell):
    out = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("unclassified", "service", "residential") and len(r["pts"]) > 1:
            out.append((r, LineString(r["pts"])))
    return out


def _lamp_geom(m, x, y, z, rot):
    """A grey metal post with one curved arm over the road (SOFIA.md)."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    def P(u, v, zz): return (x + u * ca - v * sa, y + u * sa + v * ca, z + zz)
    m.tube("metal_dark", [P(0, 0, 0), P(0, 0, 6.2)], .07, 6, "#7d8286")
    m.tube("metal_dark", [P(0, 0, 5.6), P(.25, 0, 6.1), P(.7, 0, 6.35), P(1.3, 0, 6.4)], .05, 5, "#7d8286")
    m.box("lamp", P(1.45, 0, 6.32), (.55, .28, .1), math.degrees(a), "#c9cdc9")


def _lamps(cell, m, sf, ways):
    """Street lamps on the verges, arms over the road. Skips lanes, trees and buildings."""
    cb = cell_box(cell)
    trees = [Point(p["x"], p["y"]) for p in D.points.get("tree", []) if p["cell"] == cell]
    seen = []
    for r, ln in ways:
        w = r.get("width") or 6.5
        L = ln.length
        d = np.array(ln.coords[-1]) - np.array(ln.coords[0]); d = d / np.hypot(*d)
        n = np.array([-d[1], d[0]])
        for side in (1, -1):
            s = 12.0
            while s < L - 6:
                p = ln.interpolate(s)
                x, y = p.x + n[0] * side * (w / 2 + LAMP_OFF), p.y + n[1] * side * (w / 2 + LAMP_OFF)
                s += LAMP_STEP
                if not cb.buffer(-3).contains(Point(x, y)): continue
                if R.in_lane(x, y): continue
                c = _cls(cell, sf, x, y)
                if c in ("building", "carriageway", "pitch", "water"): continue
                if any(math.hypot(t.x - x, t.y - y) < 2.5 for t in trees): continue
                if any(math.hypot(x - a, y - b) < 12 for a, b in seen): continue
                seen.append((x, y))
                z = ground(x, y) + (0.13 if c in ("pavement", "path_paved") else 0.06)
                _lamp_geom(m, x, y, z, math.degrees(math.atan2(p.y - y, p.x - x)))


def build(cell, m, lod):
    sf = surfaces(cell)
    ways = _road_ways(cell)
    cb = cell_box(cell)
    S = 1.0 if lod == 0 else 4.0      # coarser drape grid at distance keeps lod1 under the tri limit

    def drape(geom, dz, step):
        g = geom.intersection(cb)
        if g is not None and not g.is_empty:
            m.drape("gravel", g, dz, step * S)

    # ---- fenced substation yard: gravel over the mottled terrain
    for l in D.in_cell("lines", cell):
        if l.get("tags", {}).get("barrier") != "fence": continue
        pts = l["pts"]
        if len(pts) > 2:
            poly = Polygon(pts + [pts[0]])
            if not poly.is_valid: poly = poly.buffer(0)
            if poly.area > 200:
                drape(poly, PAD_DZ, 3.0)

    # ---- worn aprons around the substation boxes and the U-hall, and a wider worn yard
    #      halo so the open ground between street and halls reads as an industrial yard
    ids = ("w221458949", "w221458950", "w221458951", "w167326976", "w167326954", "w167326450")
    rings = [Polygon(D.by_id[i].ring) for i in ids if i in D.by_id]
    if rings:
        u = shapely.union_all(rings)
        keep = shapely.union_all([g for k, g in sf.items()
                                  if g is not None and k in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "pitch", "water", "wood")])
        apr = u.buffer(10.0).difference(u).difference(keep)
        drape(apr, PAD_DZ, 3.0)

    # ---- worn paths: every metro entrance to the street, cluster links, hall to street
    strips = []
    for p in D.points.get("subway_entrance", []):
        if p["cell"] != cell: continue
        best = None
        for r, ln in ways:
            if r["kind"] != "unclassified": continue
            q = ln.interpolate(ln.project(Point(p["x"], p["y"])))
            d = math.hypot(q.x - p["x"], q.y - p["y"])
            if best is None or d < best[0]: best = (d, q)
        if best: strips.append(LineString([(p["x"], p["y"]), (best[1].x, best[1].y)]))
    strips.append(LineString([(9960, -52), (9967, -82), (9976, -64)]))      # between the north boxes
    strips.append(LineString([(9985, -161), (9962, -139)]))                 # fast-food door to the kerb
    for s in strips:
        drape(s.buffer(1.0), PATH_DZ, 2.0)

    # ---- football pitches: worn ring around them
    for a in D.in_cell("areas", cell):
        if a.get("tags", {}).get("sport") == "soccer":
            poly = Polygon(a["ring"])
            drape(poly.buffer(2.5).difference(poly), PATH_DZ, 2.5)

    # ---- a transformer kiosk inside the substation fence
    kx, ky = 9935.0, -70.0
    if cb.contains(Point(kx, ky)) and not R.in_lane(kx, ky):
        zg = ground(kx, ky)
        m.box("plaster", (kx, ky, zg + 1.25), (2.2, 1.6, 2.5), 20, "#c6c4b6")
        m.box("roof_bitumen", (kx, ky, zg + 2.55), (2.4, 1.8, .12), 20, "#8b8a86")
        a = math.radians(200)
        nx, ny = math.sin(a), math.cos(a)
        m.box("metal", (kx + nx * .81, ky + ny * .81, zg + 1.0), (1.5, .1, 2.0), 290, "#66716d")

    if lod == 0:
        _lamps(cell, m, sf, ways)


def place(cell):
    # benches by the metro entrance and on the pitch sideline, bins at the stops
    for x, y, rot in ((9967.5, -141.5, 140), (9972.5, -146.5, -40)):
        yield "furniture/bench_iron", x, y, ground(x, y) + .13, rot, 1.0
    for x, y in ((9868.8, -94.6), (9843.0, -24.0)):
        yield "furniture/bench_iron", x, y, ground(x, y) + .06, 80 if y < -60 else -29, 1.0
    for x, y in ((9947.0, -127.8), (9968, -142.5), (9983, -121.5)):
        yield "furniture/bin_steel", x, y, ground(x, y) + .13, 0, 1.0
    yield "furniture/bike_rack", 9973, -145.5, ground(9973, -145.5) + .13, 47, 1.0
    yield "furniture/container_green", 9977, -158, ground(9977, -158) + .06, 47, 1.0