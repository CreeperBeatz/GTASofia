"""c59_07 - the big NPZ Iskar sheds: a 55 m diamond hall, a row of warehouses along the
service road, and the 110 kV line crossing the cell on two steel masts. The yards are raw
terrain here: lay gravel pads, a worn link path, the line masts with sagging wires, lamps."""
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
MAST_H = 17.0          # steel line mast height
ARM_Z = (15.6, 13.2)   # cross-arm heights
ARM_W = (3.4, 2.4)     # cross-arm widths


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


def _mast(m, x, y, z, along):
    """Lattice steel line mast: four tapered legs, two cross-arms, insulator stubs."""
    a = math.radians(along)
    ca, sa = math.cos(a), math.sin(a)
    def L(u, v, zz): return (x + u * ca - v * sa, y + u * sa + v * ca, z + zz)
    b = 1.1                                    # half base square
    t = 0.35                                   # half top square
    for su in (-1, 1):
        for sv in (-1, 1):
            m.tube("metal_dark", [L(su * b, sv * b, 0), L(su * t, sv * t, MAST_H)], .06, 5, "#6d7276")
    for zz, wd in zip(ARM_Z, ARM_W):          # cross-arms across the line
        m.tube("metal_dark", [L(-wd / 2, 0, zz), L(wd / 2, 0, zz)], .05, 5, "#6d7276")
        m.tube("metal_dark", [L(-wd / 2, 0, zz), L(0, 0, zz + 1.6)], .04, 4, "#6d7276")
        m.tube("metal_dark", [L(wd / 2, 0, zz), L(0, 0, zz + 1.6)], .04, 4, "#6d7276")
        for su in (-1, 1):                     # insulator stubs at the arm tips
            m.tube("pvc", [L(su * wd / 2, 0, zz), L(su * wd / 2, 0, zz - .5)], .05, 5, "#8a8778")
    for zz in (6.0, 10.5):                     # horizontal bracing
        k = 1 - zz / MAST_H
        s = b + (t - b) * (zz / MAST_H)
        m.tube("metal_dark", [L(-s, -s, zz), L(s, -s, zz), L(s, s, zz), L(-s, s, zz), L(-s, -s, zz)], .04, 4, "#6d7276")
    return [(x + su * ARM_W[0] / 2 * ca - 0, y + su * ARM_W[0] / 2 * sa, z + ARM_Z[0] - .5) for su in (-1, 1)], \
           [(x + su * ARM_W[1] / 2 * ca, y + su * ARM_W[1] / 2 * sa, z + ARM_Z[1] - .5) for su in (-1, 1)]


def _wire(m, a, b):
    """One conductor with a slight sag: two straight tubes are enough at this scale."""
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - 0.8)
    m.tube("metal_dark", [a, mid], .022, 4, "#4c4f52")
    m.tube("metal_dark", [mid, b], .022, 4, "#4c4f52")


def build(cell, m, lod):
    sf = surfaces(cell)
    ways = _road_ways(cell)
    cb = cell_box(cell)
    S = 1.0 if lod == 0 else 4.0      # coarser drape grid at distance keeps lod1 under the tri limit

    def drape(geom, dz, step):
        g = geom.intersection(cb)
        if g is not None and not g.is_empty:
            m.drape("gravel", g, dz, step * S)

    # ---- gravel yard pads around the halls
    rings = [Polygon(D.by_id[i].ring) for i in ("w167326573", "w167326645", "w167326835", "m3012419928", "w167327020", "m3018119835", "w167326593") if i in D.by_id]
    if rings:
        u = shapely.union_all(rings)
        keep = shapely.union_all([g for k, g in sf.items()
                                  if g is not None and k in ("carriageway", "pavement", "path_paved", "path_unpaved", "parking", "pitch", "water", "wood")])
        drape(u.buffer(6.0).difference(u).difference(keep), PAD_DZ, 3.0)

    # ---- worn link: big hall corner to the service road, hall door side to the apron
    strips = [LineString([(10069, -188), (10099, -160), (10097, -134)]),
              LineString([(10031, -151), (10058, -130), (10088, -110), (10126, -72)]),
              LineString([(10134, -150), (10166, -150), (10167, -153)])]
    for s in strips:
        drape(s.buffer(1.1), PATH_DZ, 2.0)

    # ---- 110 kV line masts on the mapped tower points, wires along the power line
    towers = [p for p in D.points.get("tower", []) if p["cell"] == cell]
    line = next((l for l in D.in_cell("lines", cell) if l.get("tags", {}) and "line" in str(l.get("tags", {}).get("power", ""))), None)
    if line is not None:
        ln = LineString(line["pts"])
        ends = []
        for p in towers:
            if any(abs(p["x"] - c[0]) < 1 and abs(p["y"] - c[1]) < 1 for c in line["pts"]):
                ends.append(p)
        ends.sort(key=lambda p: p["x"])
        if len(ends) >= 2:
            a, b = ends[0], ends[-1]
            ang = math.degrees(math.atan2(b["y"] - a["y"], b["x"] - a["x"]))
            za, zb = ground(a["x"], a["y"]), ground(b["x"], b["y"])
            ta = _mast(m, a["x"], a["y"], za, ang)
            tb = _mast(m, b["x"], b["y"], zb, ang)
            for i in range(2):
                for j in range(2):
                    _wire(m, ta[i][j], tb[i][j])

    if lod == 0:
        _lamps(cell, m, sf, ways)


def place(cell):
    for x, y in ((10060, -178), (10052, -152), (10086, -104)):
        yield "furniture/container", x, y, ground(x, y) + .06, 45, 1.0
    for x, y in ((10062, -146), (10121, -153)):
        yield "furniture/bin_steel", x, y, ground(x, y) + .06, 0, 1.0