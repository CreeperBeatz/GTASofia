"""Cell c05_38 (Krasno Selo, top of the Moderno predgradie hillside,
x -800..-600, y 6000..6200): two asphalt service lanes run diagonally through
orchard-like rows of mapped trees; at their crossing sits the last house of the
"Тишина" lane with its small yard, a shed and the mapped lift gate and drinking
fountain where the lane ends.

What is added here (the shared modules leave these empty):
  - a low bar fence along the yard edge that faces the Тишина lane, open at the gate
  - worn dirt paths: gate to fountain, shed door to the lane
  - a gravel apron in front of the shed
  - a bench and a bin by the drinking fountain at the end of the lane
  - two or three parked cars by the yard and the shed
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ_PATH = 0.09
DZ_GRAVEL = 0.10
SOIL = "#c9beaa"
CONCRETE = "#b2aea5"
METAL = "#7d8388"
METAL_D = "#666c72"
RUST = "#7d6b55"


# ------------------------------------------------------------------ shared helpers
def _ctx(cell):
    sf = surfaces(cell)
    pick = lambda names: unary_union([sf[n] for n in names if n in sf and not sf[n].is_empty]) \
        if any(n in sf and not sf[n].is_empty for n in names) else shapely.GeometryCollection()
    near = sbox(*D.cells[cell]["bounds"]).buffer(30)
    lane = unary_union([R.line(r).buffer(r["width"] / 2 + .25, cap_style=2)
                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                        and R.line(r).intersects(near)] or [Point(1e7, 1e7)])
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)] or [Point(1e7, 1e7)])
    return dict(sf=sf, free=pick(("grass", "yard", "bare")), hs=hs, lane=lane,
                paved=pick(("pavement", "path_paved", "path_unpaved", "parking", "cycleway")),
                cb=sbox(*D.cells[cell]["bounds"]),
                trees=[(p["x"], p["y"]) for p in D.points.get("tree", ()) if p.get("cell") == cell])


def worn(m, ctx, pts, width=1.1, dz=DZ_PATH, color=SOIL, lod=0):
    ls = LineString(pts).buffer(width / 2, cap_style=1, join_style=2)
    piece = ls.intersection(ctx["free"]).difference(ctx["hs"].buffer(.4)).difference(ctx["lane"]).difference(ctx["paved"])
    if piece.is_empty or piece.area < 2.5:
        return None
    m.drape("soil", piece, dz, 2.0 if not lod else 5.0, color)
    return ls


def pad(m, ctx, x, y, r, mat="gravel", dz=DZ_GRAVEL, color=None):
    piece = Point(x, y).buffer(r, 12).intersection(ctx["free"]).difference(ctx["hs"]).difference(ctx["lane"])
    if piece.is_empty or piece.area < 2:
        return
    m.drape(mat, piece, dz, 2.0, color)


def _faces(m, mat, P, z, v0, v1, color=None):
    for i in range(len(P) - 1):
        a = (P[i, 0], P[i, 1], z[i] + v0); b = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v0)
        c = (P[i + 1, 0], P[i + 1, 1], z[i + 1] + v1); d = (P[i, 0], P[i, 1], z[i] + v1)
        m.quad(mat, a, b, c, d, color)
        m.quad(mat, d, c, b, a, color)


def _bar_fence(m, P, z, h, r):
    """Vertical metal bars on a low concrete base."""
    hb = 0.42
    col = RUST if r.random() < 0.12 else METAL if r.random() < 0.5 else METAL_D
    _faces(m, "concrete", P, z, -0.2, hb, CONCRETE)
    ls = LineString(P); L = ls.length
    n = max(2, int(round(L / 3.5)))
    for k in range(n + 1):
        p = ls.interpolate(L * k / n)
        m.box("metal", (p.x, p.y, float(ground(p.x, p.y)) + (h + hb) / 2 - 0.1),
              (0.08, 0.08, h - hb + 0.2), 0, col, bottom=False)
    nb = max(1, int(L / 0.4))
    for k in range(nb + 1):
        u = L * k / nb
        p = ls.interpolate(u)
        p2 = ls.interpolate(min(L, u + 0.1)) if u + 0.1 <= L else ls.interpolate(max(0, u - 0.1))
        dx, dy = p2.x - p.x, p2.y - p.y
        L2 = math.hypot(dx, dy) or 1
        nx, ny = -dy / L2 * 0.025, dx / L2 * 0.025
        zz = float(ground(p.x, p.y)) + hb
        cb = RUST if r.random() < 0.15 else col
        m.quad("metal", (p.x - nx, p.y - ny, zz), (p.x + nx, p.y + ny, zz),
               (p.x + nx, p.y + ny, zz + h - hb), (p.x - nx, p.y - ny, zz + h - hb), cb)
        m.quad("metal", (p.x - nx, p.y - ny, zz + h - hb), (p.x + nx, p.y + ny, zz + h - hb),
               (p.x + nx, p.y + ny, zz), (p.x - nx, p.y - ny, zz), cb)
    _faces(m, "metal", P, z, h - 0.04, h + 0.01, col)


def _chain_segments(segs):
    ends = {}
    for i, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append((i, b))
        ends.setdefault(b, []).append((i, a))
    used = [False] * len(segs)
    runs = []
    for i, (a, b) in enumerate(segs):
        if used[i]:
            continue
        used[i] = True
        run = [a, b]
        for which in (1, 0):
            while True:
                p = run[-1] if which else run[0]
                step = None
                for j, q in ends.get(p, ()):
                    if not used[j]:
                        step = (j, q); break
                if step is None:
                    break
                j, q = step
                used[j] = True
                if which:
                    run.append(q)
                else:
                    run.insert(0, q)
        runs.append(run)
    return runs


# ------------------------------------------------------------------ the cell itself
def build(cell, m, lod):
    if lod >= 2:
        return
    ctx = _ctx(cell)
    r = rng(cell, "cell38")
    cb = ctx["cb"]
    blds = [b for b in D.buildings if b.cell == cell]
    lanes = [R.line(rd) for rd in D.in_cell("roads", cell)]

    # ---- worn dirt paths: shed door and the gate area to the lane they use
    for b in blds:
        ring = b.poly().exterior
        # nearest point of the building to the nearest lane
        best = min(lanes, key=lambda s: s.distance(b.poly().centroid), default=None)
        if best is None:
            continue
        p = ring.interpolate(ring.project(best.interpolate(best.project(b.poly().centroid))))
        q = best.interpolate(best.project(p))
        if math.dist((p.x, p.y), (q.x, q.y)) > 40:
            continue
        worn(m, ctx, [(p.x, p.y), (q.x, q.y)], lod=lod)
        if b["kind"] == "shed":
            pad(m, ctx, p.x + (q.x - p.x) * 0.12, p.y + (q.y - p.y) * 0.12, 2.2 + r.random())

    # ---- worn path from the lift gate to the drinking fountain
    gate = [p for p in D.points.get("lift_gate", []) if p.get("cell") == cell]
    fw = [p for p in D.points.get("drinking_water", []) if p.get("cell") == cell]
    if gate and fw:
        worn(m, ctx, [(gate[0]["x"], gate[0]["y"]), (fw[0]["x"], fw[0]["y"])], width=1.3, lod=lod)

    # ---- low bar fence along the yard edge that faces the Тишина lane,
    #      open at the gate and nowhere in a traffic lane
    sf = ctx["sf"]
    yard = sf.get("yard")
    if yard is not None and not yard.is_empty:
        tishina = min(lanes, key=lambda s: s.distance(Point(-634, 6100)), default=None)
        gate_pt = Point(gate[0]["x"], gate[0]["y"]) if gate else None
        segs = []
        bds = yard.intersection(cb).boundary
        for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
            if bl.geom_type != "LineString":
                continue
            cs = list(bl.coords)
            for p, q in zip(cs[:-1], cs[1:]):
                mid = LineString([p, q]).interpolate(0.5)
                if tishina is not None and tishina.distance(mid) < 8.0:
                    segs.append((p, q))
        accepted = []
        for run in _chain_segments(segs):
            ls = LineString(run)
            if ls.length < 3 or any(ls.distance(a) < 1.4 for a in accepted):
                continue
            accepted.append(ls)
            L = ls.length
            # sample, drop steps in the lane and around the gate
            n = max(2, int(round(L / 2.5)))
            keep = []
            for k in range(n + 1):
                t = L * k / n
                p = ls.interpolate(t)
                bad = R.in_lane(p.x, p.y, 0.2) or not cb.buffer(-1.0).covers(p)
                if not bad and gate_pt is not None and ls.length > 0:
                    if p.distance(gate_pt) < 2.2:
                        bad = True
                keep.append((not bad, p))
            cur = []
            for ok, p in keep + [(False, None)]:
                if ok:
                    cur.append((p.x, p.y))
                else:
                    if len(cur) > 1:
                        P = np.asarray(cur)
                        z = np.asarray(ground(P[:, 0], P[:, 1]), float)
                        if lod:
                            _faces(m, "flat", P, z, 0, 1.6, "#84898e")
                        else:
                            _bar_fence(m, P, z, 1.62, rng(cell, "yfence", round(cur[0][0]), round(cur[0][1])))
                    cur = []
        if lod == 0 and gate_pt is not None:
            # two concrete posts frame the gate opening (never in the lane)
            for u in (-1.6, 1.6):
                x, y = gate_pt.x + u, gate_pt.y
                if R.in_lane(x, y, 0.3) or not cb.buffer(-1.0).covers(Point(x, y)):
                    continue
                m.box("concrete", (x, y, float(ground(x, y)) + 0.75), (0.13, 0.13, 1.7), 0, CONCRETE, bottom=False)

    if lod:
        return


def place(cell):
    """A bench and a bin by the drinking fountain; a couple of cars by the yard."""
    cb = sbox(*D.cells[cell]["bounds"])
    hs = [b.poly() for b in D.buildings if b.cell == cell]
    sf = surfaces(cell)
    free = unary_union([sf[n] for n in ("grass", "yard", "bare")
                        if n in sf and not sf[n].is_empty])
    trees = [(p["x"], p["y"]) for p in D.points.get("tree", ()) if p.get("cell") == cell]
    out = []

    def ok(x, y):
        return (cb.buffer(-2.5).covers(Point(x, y)) and not R.in_lane(x, y, .6)
                and not any(p.covers(Point(x, y)) for p in hs) and free.covers(Point(x, y))
                and not any(math.dist((x, y), t) < 1.6 for t in trees))

    for p in D.points.get("drinking_water", []):
        if p.get("cell") != cell:
            continue
        made = 0
        for ang in range(8):
            a = math.radians(ang * 45 + 15)
            x, y = p["x"] + 2.4 * math.cos(a), p["y"] + 2.4 * math.sin(a)
            if not ok(x, y):
                continue
            name = "furniture/bench" if made == 0 else "furniture/bin_steel"
            out.append((name, round(x, 2), round(y, 2), round(float(ground(x, y)) + 0.06, 2),
                        round((ang * 45 + 15 + 180) % 360, 1), 1.0))
            made += 1
            if made >= 2:
                break
    # cars by the shed and the yard gate
    for p, dep in (((-631, 6079), 4.0), ((-636.5, 6098), 3.5)):
        x, y = p[0], p[1]
        if ok(x, y):
            out.append(("vehicles/punto" if dep < 4 else "vehicles/hatch",
                        round(x, 2), round(y, 2), round(float(ground(x, y)), 2),
                        round(rng(cell, "carang", x, y).uniform(0, 180), 1), 1.0))
    for o in out:
        yield o