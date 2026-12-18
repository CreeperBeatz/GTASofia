"""c-9_17 (Овча купел NW2): garages, small workshops and two dormitories along dirt service
roads. Worn tracks between the sheds, gravel aprons by the warehouses, bins by the dormitory.
Lod 1: nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

SOIL_TINTS = ("#9b9484", "#948d7e", "#a09888", "#8d8678")
GRAVEL_TINTS = ("#b6b2aa", "#aca8a0", "#beb9b1")
CONC_TINTS = ("#a8a49c", "#9e9a92", "#b0aca4")


def _roads2d(cell):
    ls = []
    for r in D.in_cell("roads", cell):
        if r["kind"] == "steps" or r.get("bridge") or r.get("tunnel"): continue
        ls.append(LineString([tuple(p[:2]) for p in r["pts"]]).buffer(float(r.get("width") or 4) / 2 + .35, cap_style=2))
    return unary_union(ls) if ls else None


def _net(cell):
    ls = []
    for r in D.in_cell("roads", cell):
        if r["kind"] == "steps": continue
        pts = [tuple(p[:2]) for p in r["pts"]]
        if len(pts) > 1: ls.append(LineString(pts))
    return unary_union(ls) if ls else None


def _track(m, r, a, b, bx, cut, w=2.6):
    """A worn dirt track: soil with a gravel wheel-rut core, gently crooked.
    Stays inside the cell and off the carriageways."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = float(np.hypot(*d))
    if L < 4: return
    t = d / L; n = np.array([-t[1], t[0]])
    k = max(2, int(L / 7))
    pts = [tuple(a)] + [tuple(a + d * i / k + n * r.uniform(-.8, .8)) for i in range(1, k)] + [tuple(b)]
    line = LineString(pts)
    for mat, ww, dz, tints in (("soil", w / 2, .06, SOIL_TINTS), ("gravel", w * .26, .07, GRAVEL_TINTS)):
        g = line.buffer(ww, cap_style=2).intersection(bx).difference(cut)
        if g.is_empty: continue
        parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
        for p in parts:
            if p.geom_type == "Polygon" and p.area >= .5:
                m.drape(mat, p, dz, 3, r.choice(tints))


def _pad(m, r, poly, mat="concrete", dz=.10):
    g = poly
    if g.is_empty or g.area < 2: return
    parts = [g] if g.geom_type == "Polygon" else list(g.geoms)
    for p in parts:
        if p.geom_type == "Polygon" and p.area >= 2:
            m.drape(mat, p, dz, 3, r.choice(CONC_TINTS if mat == "concrete" else GRAVEL_TINTS))


def build(cell, m, lod):
    if lod: return
    bx = cell_box(cell)
    net = _net(cell)
    cut = _roads2d(cell)
    bs = D.in_cell("buildings", cell)
    polys = {b["id"]: Polygon(b["ring"]) for b in bs if Polygon(b["ring"]).is_valid}
    big = {i: p for i, p in polys.items() if p.area > 120}
    allb = unary_union(list(polys.values()))

    # --- worn tracks: sheds and houses to the nearest road
    if net is not None:
        for i, p in big.items():
            a, b = nearest_points(p, net)
            _track(m, rng(cell, "track", i), (a.x, a.y), (b.x, b.y), bx, cut, 2.4 if p.area < 300 else 3.0)

    # --- a track linking the warehouse row (y~1842) along the service road
    row = ["w167324333", "w443476667", "w443476670"]
    for a, b in zip(row, row[1:]):
        if a in polys and b in polys:
            pa, pb = nearest_points(polys[a], polys[b])
            _track(m, rng(cell, "trackrow", a), (pa.x, pa.y), (pb.x, pb.y), bx, cut, 2.2)

    # --- concrete/gravel aprons around the warehouses and the big shed
    lanes = cut
    for i, p in big.items():
        mat = "concrete" if polys[i].area > 400 else "gravel"
        apron = p.buffer(2.8).intersection(bx).difference(allb).difference(lanes)
        _pad(m, rng(cell, "apron", i), apron, mat, .10 if mat == "concrete" else .06)

    # --- gravel court in front of the dormitory
    p = polys.get("w443476665")
    if p is not None:
        g = p.buffer(2.5).intersection(bx).difference(allb).difference(lanes)
        if not g.is_empty:
            m.drape("gravel", g, .06, 3, rng(cell, "dormcourt").choice(GRAVEL_TINTS))


def place(cell):
    r = rng(cell, "props")
    bs = {b["id"]: Polygon(b["ring"]) for b in D.in_cell("buildings", cell) if Polygon(b["ring"]).is_valid}

    def spot(bid, dx, dy):
        p = bs.get(bid)
        if p is None: return None
        c = np.array(p.centroid.coords)[0]
        x, y = c[0] + dx, c[1] + dy
        if R.in_lane(x, y, .4):
            q = R.push_out(x, y, .7)
            if q is None: return None
            x, y = q
        if any(q.buffer(.8).contains(Point(x, y)) for q in bs.values()): return None
        return x, y, ground(x, y)

    for bid, dx, dy, rot in (("w443476665", 12, 8, 12), ("w443476665", 12, -6, -75),
                             ("w167323508", 24, 10, -5), ("w167323345", 12, -8, 8),
                             ("w167324759", 14, 12, 0), ("w167324158", -13, 10, 90)):
        s = spot(bid, dx, dy)
        if s is None: continue
        x, y, z = s
        k = r.random()
        if k < .3: yield "furniture/container", x, y, z, rot + r.uniform(-6, 6), 1.0
        elif k < .62: yield "furniture/bin_steel", x, y, z, rot + r.uniform(-15, 15), 1.0
        else: yield "furniture/bench", x, y, z, rot + r.uniform(-8, 8), 1.0
    for bid, dx, dy in (("w443476665", 8, -14), ("w167323345", -8, 14)):
        s = spot(bid, dx, dy)
        if s: yield "furniture/trashbag", s[0], s[1], s[2], r.uniform(0, 360), 1.0