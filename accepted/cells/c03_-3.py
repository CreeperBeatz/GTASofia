"""Cell c03_-3: the village edge of Buxton South - low houses, small 3-5 floor flats,
a garage row, the fitness corner by Майстор Павел от Кримин.

The generic modules leave the in-between spaces empty: the yards between the houses
have no worn paths, no clothes lines, no little gardens. This file adds:
  - desire lines (worn dirt) from house fronts to the street, where people really walk;
  - clothes lines in the back yards;
  - low wire fences along a few front gardens;
  - flower beds with a clipped hedge in front of four houses;
  - a wooden sand box on the grass by the fitness corner;
  - a gravel apron in front of the garage;
and (place) picnic tables and benches by the fitness corner and the "Под Бора" carport.
All heights come from ground(x, y); nothing stands in a traffic lane or in a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import kit
from ks import roads as R

# ------------------------------------------------------------------ helpers
_YARD = ("yard", "grass", "bare")
_BUILD = ("building", "carriageway", "tram_bed", "water", "pavement", "path_paved", "path_unpaved", "parking", "playground")


def _open_sf(cell):
    """yard/grass/bare merged, minus buildings and paved stuff: where small things may stand"""
    sf = surfaces(cell)
    g = None
    for k in _YARD:
        if sf.get(k) is not None:
            g = sf[k] if g is None else g.union(sf[k])
    for k in _BUILD:
        if sf.get(k) is not None:
            g = g.difference(sf[k])
    return g.difference(surfaces(cell).get("building")) if g is not None else None


def _free(g, x, y, r=.4):
    return g is not None and g.buffer(-r).contains(Point(x, y)) and not R.in_lane(x, y, .3)


def _sandbox_free(cell, x, y, r=.2):
    """the sandbox may stand on grass, yard or the playground edge - only not on
    buildings, roads, pavements or parking"""
    sf = surfaces(cell)
    for k in ("building", "carriageway", "pavement", "path_paved", "parking", "water"):
        gg = sf.get(k)
        if gg is not None and gg.buffer(r).contains(Point(x, y)):
            return False
    return not R.in_lane(x, y, .3)


def _segfree(g, a, b, r=.4, step=.6):
    """the whole segment a..b clear of buildings, lanes and paved ground"""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(2, int(L / step))
    return all(_free(g, a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, r) for t in range(n + 1))


def _trees(cell):
    return [(p["x"], p["y"], p.get("crown") or 8) for p in D.points.get("tree", []) if p.get("cell") == cell]


def _roadlines(cell):
    out = []
    for r in D.in_cell("roads", cell):
        pts = r.get("pts") or []
        if len(pts) > 1 and r["kind"] in ("residential", "service", "unclassified", "tertiary", "footway", "path"):
            out.append((LineString(pts), r))
    return out


def _houses(cell):
    skip = ("garage", "carport", "retail", "industrial", "construction", "guardhouse", "yes")
    return [b for b in D.buildings if b["cell"] == cell and b["kind"] not in skip]


# ------------------------------------------------------------------ worn paths
def _paths(cell, m, open_g, box):
    """dirt from the front door to the kerb, only where the ground is still dirt"""
    rr = _roadlines(cell)
    if not rr:
        return
    polys = []
    for b in _houses(cell):
        E = {e["i"]: e for e in b["edges"]}
        cand = [e for e in b["edges"] if e.get("road") and e.get("party", 0) < .6]
        if not cand:
            continue
        e = min(cand, key=lambda e: e.get("road_dist", 99))
        i = e["i"]; p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        s = Point((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        near, bd, best = None, 1e9, None
        for ln, r in rr:
            t = ln.interpolate(ln.project(s))
            d = s.distance(t)
            if d < bd:
                bd, near, best = d, t, ln
        if near is None or not (2.5 < bd < 45):
            continue
        line = LineString([s.coords[0], near.coords[0]]).buffer(.55)
        piece = line.intersection(open_g).intersection(box)
        for q2 in (piece.geoms if hasattr(piece, "geoms") else [piece]):
            if q2.is_empty or q2.area < 3.5:
                continue
            polys.append(q2)
    if not polys:
        return
    u = shapely.union_all(polys)
    m.drape("soil", u, .09, step=2.0, color="#c8bda9")


# ------------------------------------------------------------------ clothes lines
_CLOTH = ["#e8e4da", "#cfd8dc", "#d9c9a8", "#b7c7d3", "#e3d3b3", "#c98f86", "#8fa8b8"]


def _clotheslines(cell, m, open_g, box, trees):
    n = 0
    for b in _houses(cell):
        if n >= 6:
            break
        r = rng(b["id"], "cl")
        if r.random() > .55:
            continue
        E = {e["i"]: e for e in b["edges"]}
        roads_d = {e["i"]: e.get("road_dist", 99) for e in b["edges"]}
        back = max(b["edges"], key=lambda e: roads_d[e["i"]])       # edge farthest from a road
        i = back["i"]; p, q = np.array(b["ring"][i]), np.array(b["ring"][(i + 1) % len(b["ring"])])
        d = q - p; L = float(np.hypot(*d))
        if L < 8:
            continue
        d /= L; nrm = np.array([d[1], -d[0]])
        out = 2.6 if r.random() < .5 else -2.6
        a = p + d * (L * .18) + nrm * out; c = p + d * (L * .82) + nrm * out
        if not _segfree(open_g, a, c, .5):
            continue
        if any(math.hypot(a[0] - tx, a[1] - ty) < cr * .6 + 1.5 or math.hypot(c[0] - tx, c[1] - ty) < cr * .6 + 1.5 for tx, ty, cr in trees):
            continue
        za, zc = ground(*a), ground(*c)
        h = 2.05
        for (x, y, z) in ((a[0], a[1], za), (c[0], c[1], zc)):
            m.box("wood", (x, y, z + h / 2), (.08, .08, h), color="#7a6046")
        # wire with a slight sag
        t0 = .08
        px, py = a[0] + (c[0] - a[0]) * t0, a[1] + (c[1] - a[1]) * t0
        pz = za + (zc - za) * t0 + h - .12 * math.sin(math.pi * t0)
        for t in np.linspace(.08, .92, 6)[1:]:
            x, y = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t
            z = za + (zc - za) * t + h - .12 * math.sin(math.pi * t)
            if t > .08:
                m.tube("metal_dark", [(px, py, pz), (x, y, z)], .012, sides=4, caps=False)
            px, py = x, y
        # washing on the line
        for k in range(r.randrange(2, 5)):
            t = .15 + .7 * (k + r.random() * .6) / 4
            x, y = a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t
            z = za + (zc - za) * t + h - .12 * math.sin(math.pi * t) - .02
            wdt = r.uniform(.45, .85); hgt = r.uniform(.6, 1.05)
            col = r.choice(_CLOTH)
            m.quad("fabric", (x - d[0] * wdt / 2, y - d[1] * wdt / 2, z), (x + d[0] * wdt / 2, y + d[1] * wdt / 2, z),
                   (x + d[0] * wdt / 2 + nrm[0] * .06, y + d[1] * wdt / 2 + nrm[1] * .06, z - hgt),
                   (x - d[0] * wdt / 2 + nrm[0] * .06, y - d[1] * wdt / 2 + nrm[1] * .06, z - hgt), color=col)
        n += 1


# ------------------------------------------------------------------ low wire fences
def _wire_fences(cell, m, open_g, box):
    made = 0
    for b in sorted(_houses(cell), key=lambda b: b["id"]):
        if made >= 3:
            break
        r = rng(b["id"], "wfence")
        if r.random() > .4:
            continue
        cand = [e for e in b["edges"] if e.get("road") and e.get("party", 0) < .3 and e["len"] > 6]
        if not cand:
            continue
        e = max(cand, key=lambda e: e.get("road_dist", 0))
        i = e["i"]; p, q = np.array(b["ring"][i]), np.array(b["ring"][(i + 1) % len(b["ring"])])
        d = q - p; L = float(np.hypot(*d))
        if L < 7:
            continue
        d /= L; nrm = np.array([d[1], -d[0]])
        off = 2.1
        a = p + d * 1.2 + nrm * off; c = p + d * (L - 1.2) + nrm * off
        pts = [a + (c - a) * t for t in np.linspace(0, 1, int((L - 2.4) / 2.5) + 1)]
        if not all(_segfree(open_g, pts[k], pts[k + 1], .3) for k in range(len(pts) - 1)):
            continue
        z0 = min(ground(*pt) for pt in pts)
        for pt in pts:
            m.box("metal_dark", (pt[0], pt[1], ground(*pt) + .55), (.05, .05, 1.1))
        for v in (.42, .74, 1.04):
            for k in range(len(pts) - 1):
                x1, y1 = pts[k]; x2, y2 = pts[k + 1]
                m.tube("metal_dark", [(x1, y1, ground(x1, y1) + v), (x2, y2, ground(x2, y2) + v)], .011, sides=4, caps=False)
        made += 1


# ------------------------------------------------------------------ flower beds
def _flowerbeds(cell, m, open_g, trees):
    made = 0
    for b in sorted(_houses(cell), key=lambda b: -b["area"]):
        if made >= 6:
            break
        r = rng(b["id"], "bed")
        if r.random() > .6:
            continue
        cand = [e for e in b["edges"] if e.get("road") and e.get("party", 0) < .5 and e["len"] > 6]
        if not cand:
            continue
        e = min(cand, key=lambda e: e.get("road_dist", 99))
        i = e["i"]; p, q = np.array(b["ring"][i]), np.array(b["ring"][(i + 1) % len(b["ring"])])
        d = q - p; L = float(np.hypot(*d))
        if L < 7:
            continue
        d /= L; nrm = np.array([d[1], -d[0]])
        c0 = p + d * 1.6 + nrm * 1.5; c1 = p + d * (L - 1.6) + nrm * 1.5
        strip = Polygon([c0, c1, c1 + nrm * .9, c0 + nrm * .9])
        if not all(_free(open_g, *pt, .2) for pt in [strip.exterior.coords[i2] for i2 in (0, 1, 2, 3)]):
            continue
        strip = strip.intersection(open_g) if open_g is not None else shapely.GeometryCollection()
        if strip.is_empty or strip.area < 3:
            continue
        z = lambda xs, ys: ground(xs, ys) + .10
        m.shape("soil", strip, z, color="#8f7f66")
        # a low clipped hedge along the outer edge
        o = c0 + nrm * .9
        P = np.array([o, o + (c1 - c0)])
        if not _segfree(open_g, P[0], P[1], .25):
            continue
        zz = np.array([ground(*P[0]) + .13, ground(*P[1]) + .13])
        kit.hedge(m, P, zz, 1.0, 0, rng(b["id"], "hed"))
        made += 1


# ------------------------------------------------------------------ sand box + garage apron
def _sandbox(cell, m):
    cx, cy = -1102.0, -2044.0
    if not all(_sandbox_free(cell, cx + dx, cy + dy) for dx, dy in ((-1.3, -1.3), (1.3, -1.3), (1.3, 1.3), (-1.3, 1.3))):
        return
    z = ground(cx, cy)
    t, h = .1, .34
    for (dx, dy, sx, sy) in ((0, -1.25, 2.6, t), (0, 1.25, 2.6, t), (-1.25, 0, t, 2.4), (1.25, 0, t, 2.4)):
        m.box("wood", (cx + dx, cy + dy, z + .06 + h / 2), (sx, sy, h), rot=0, color="#8a6c4c")
    m.polygon("sand", [(cx - 1.2, cy - 1.2), (cx + 1.2, cy - 1.2), (cx + 1.2, cy + 1.2), (cx - 1.2, cy + 1.2)], z + .3)


def _garage_apron(cell, m, open_g, box):
    g = None
    for b in D.buildings:
        if b["cell"] == cell and b["kind"] == "garage":
            cx, cy = b["centre"]
            pad = sbox(cx - 8, cy - 9, cx + 8, cy - 1).intersection(box)
            pad = pad.difference(surfaces(cell).get("building"))
            for k in ("carriageway", "pavement", "parking"):
                if surfaces(cell).get(k) is not None:
                    pad = pad.difference(surfaces(cell)[k])
            if not pad.is_empty and pad.area > 8:
                m.drape("gravel", pad, .09, step=2.0)
            return


# ------------------------------------------------------------------ entry points
def build(cell, m, lod):
    if lod > 0:
        return
    box = cell_box(cell)
    open_g = _open_sf(cell)
    trees = _trees(cell)
    _paths(cell, m, open_g, box)
    _clotheslines(cell, m, open_g, box, trees)
    _wire_fences(cell, m, open_g, box)
    _flowerbeds(cell, m, open_g, trees)
    _sandbox(cell, m)
    _garage_apron(cell, m, open_g, box)


def place(cell):
    """ picnic tables and benches: the fitness corner, the "Под Бора" carport, the garage """
    import props.furniture as F
    S = F._Site(cell)
    g = _open_sf(cell)
    spots = [(-1103.8, -2055.8, "picnic_table"), (-1096.5, -2058.8, "picnic_table"),
             (-1104.5, -2049.5, "bench_flat"), (-1092.0, -2051.5, "bench_flat")]
    for x, y, name in spots:
        if not S.ok(x, y) or not _free(g, x, y, .5) or R.in_lane(x, y, .3):
            continue
        yield "furniture/" + name, x, y, S.z(x, y, S.cls(x, y)), rng(x, y, name).uniform(0, 180), 1.0
    # charcoal-grill tables on the open apron in front of the "Под Бора" carport
    for x, y, name in [(-1052.5, -2139.8, "picnic_table"), (-1055.3, -2139.2, "bench_flat"), (-1050.0, -2139.6, "bench_flat")]:
        if not S.ok(x, y) or R.in_lane(x, y, .3):
            continue
        yield "furniture/" + name, x, y, S.z(x, y, S.cls(x, y)), rng(x, y, name).uniform(0, 180), 1.0