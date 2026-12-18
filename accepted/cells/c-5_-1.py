"""c-5_-1 - Gardova glava East, villa lanes behind bul. Tsar Boris III.
Streets: Райска градина, Грамос (1950s villa lanes), front row on the boulevard.
What the generic modules leave empty, filled here:
  - trimmed hedge along the garden line of the villa streets, with gates and worn dirt
    paths from every front door to its gate (the way the lanes really look),
  - gravel aprons, clothes lines and parked cars at the garage rows on Грамос,
  - a couple of benches under the street trees.
lod 0 only; lod 1 adds nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

HEDGE_H = 1.12          # trimmed hedge height
HEDGE_T = .45           # hedge thickness
HEDGE_C = "#93a678"     # muted tint over the bright leaf texture
PATH_W = 1.3            # worn dirt path width
GATE_GAP = 1.8          # gate opening in the hedge
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "bare": .0, "flowerbed": .06}
CARS = ["punto", "compact", "hatch", "logan", "wagon", "saloon", "merc", "minivan", "vaz", "ducato", "tucson"]


def _cls_fn(sf):
    items = [(k, g) for k, g in sf.items() if g is not None and not g.is_empty]
    def cls(x, y):
        pt = Point(x, y)
        for k, g in items:
            if g.contains(pt): return k
        return None
    return cls


def _garden(sf):
    gs = [g for k, g in sf.items() if k in ("grass", "yard", "wood", "bare", "flowerbed") and g is not None and not g.is_empty]
    return unary_union(gs) if gs else None


def _garden_lines(sf, garden, bx):
    """Poly-lines where the pavement ends and the garden begins, inside the cell box."""
    pav = sf.get("pavement")
    if pav is None or garden is None: return []
    out = []
    for geom in (pav.geoms if pav.geom_type.startswith("Multi") else [pav]):
        if geom.geom_type != "Polygon": continue
        b = LineString(geom.exterior.coords)
        if b.length < 3: continue
        n = max(8, int(b.length / .8))
        run = []
        for s in np.linspace(0, b.length, n + 1):
            q = np.array(b.interpolate(s).coords[0])
            a = np.array(b.interpolate(max(s - .05, 0)).coords[0])
            c = np.array(b.interpolate(min(s + .05, b.length)).coords[0])
            d = c - a; d = d / (np.linalg.norm(d) or 1)
            nv = np.array([-d[1], d[0]])
            side = 0
            for sg in (1, -1):
                p = q + nv * .45 * sg
                if garden.contains(Point(*p)) and bx.contains(Point(*p)): side = sg; break
            if not side:
                if len(run) > 2: out.append(run)
                run = []
            else:
                run.append(tuple(q))
        if len(run) > 2: out.append(run)
    res = []
    for r in out:
        g = LineString(r).simplify(.35)
        if g.length > 2.5: res.append(g)
    return res


def _hedge(m, line, gates, roads):
    """Trimmed hedge of leaf cards along one garden line, with gates and street openings."""
    n = max(1, int(line.length / 1.6))
    s = np.linspace(0, line.length, n + 1)
    pts = [np.array(line.interpolate(t).coords[0]) for t in s]
    u = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for a, b in zip(pts[:-1], pts[1:]):
        mid = (a + b) / 2
        if any(math.hypot(*(mid - g)) < GATE_GAP for g in gates): continue
        if any(sbox(q[0], q[1], q[2], q[3]).distance(Point(*mid)) < 2.2 for q in roads): continue
        d = b - a; L = float(np.linalg.norm(d))
        if L < .5: continue
        d /= L; nv = np.array([-d[1], d[0]]) * HEDGE_T / 2
        za = float(ground(*a)) + .02; zb = float(ground(*b)) + .02
        zt_a, zt_b = za + HEDGE_H, zb + HEDGE_H
        s1 = (a + nv, b + nv); s2 = (a - nv, b - nv)
        m.quad("hedge", (s1[0][0], s1[0][1], za), (s1[1][0], s1[1][1], zb),
               (s1[1][0], s1[1][1], zt_b), (s1[0][0], s1[0][1], zt_a), uv=u, color=HEDGE_C)
        m.quad("hedge", (s2[0][0], s2[0][1], za), (s2[1][0], s2[1][1], zb),
               (s2[1][0], s2[1][1], zt_b), (s2[0][0], s2[0][1], zt_a), uv=u, color=HEDGE_C)
        m.quad("hedge", (s1[0][0], s1[0][1], zt_a), (s1[1][0], s1[1][1], zt_b),
               (s2[1][0], s2[1][1], zt_b), (s2[0][0], s2[0][1], zt_a), uv=u, color=HEDGE_C)


def _path(m, a, b, garden):
    """Worn dirt path from a to b, clipped to the garden so it never touches the road."""
    if garden is None: return
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    if ln < 2.5: return
    q = LineString([a, b]).buffer(PATH_W / 2, cap_style=1, join_style=2).intersection(garden)
    if q.is_empty or q.area < .5: return
    if q.area < .5 * ln * PATH_W: return          # too broken up by drives/paths: leave the lawn alone
    m.drape("soil", q, .08, step=1.0)


def _road_segs(cell):
    out = []
    for r in D.in_cell("roads", cell):
        p = r.get("pts") or []
        for a, b in zip(p[:-1], p[1:]):
            if math.hypot(b[0] - a[0], b[1] - a[1]) > .2: out.append((a[0], a[1], b[0], b[1]))
    return out


def _doors(cellr):
    """(id, midpoint) of the street-facing front of every building that fronts a street."""
    out = []
    for b in cellr:
        Rr = b.ring
        for e in b.get("edges") or []:
            if not e.get("road") or (e.get("road_dist") or 99) > 9: continue
            a, c = np.array(Rr[e["i"]][:2]), np.array(Rr[(e["i"] + 1) % len(Rr)][:2])
            out.append((b["id"], (a + c) / 2))
    return out


def _garages(cellr):
    out = []
    for b in cellr:
        k = b["kind"]
        if k in ("garage", "garages") or (k in ("yes", "house") and (b.get("cad") or {}).get("use") in (470, 410, 480) and (b["levels"] or 9) <= 2):
            out.append(b)
    return out


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    garden = _garden(sf)
    bx = cell_box(cell).buffer(-.4)
    cellr = D.in_cell("buildings", cell)
    lines = _garden_lines(sf, garden, bx)
    roads = _road_segs(cell)

    # gates at the front doors, hedges and worn paths
    gates = []
    for gid, mid in _doors(cellr):
        best, bd = None, 1e9
        for g in lines:
            q = g.interpolate(g.project(Point(*mid)))
            d = math.hypot(q.x - mid[0], q.y - mid[1])
            if d < bd: bd, best = d, np.array([q.x, q.y])
        if best is not None and bd < 15: gates.append(best)
    for g in lines: _hedge(m, g, gates, roads)
    for gid, mid in _doors(cellr):
        best, bd = None, 1e9
        for g in lines:
            q = g.interpolate(g.project(Point(*mid)))
            d = math.hypot(q.x - mid[0], q.y - mid[1])
            if d < bd: bd, best = d, np.array([q.x, q.y])
        if best is not None and 2.2 <= bd < 15: _path(m, mid, best, garden)

    # garage rows: gravel apron, clothes line
    for b in _garages(cellr):
        es = [e for e in b.get("edges") or [] if e.get("road")]
        if not es: continue
        e = min(es, key=lambda e: e["len"])
        Rr = b.ring
        a, c = np.array(Rr[e["i"]][:2]), np.array(Rr[(e["i"] + 1) % len(Rr)][:2])
        d = c - a; L = float(np.linalg.norm(d)); d = d / L
        nv = np.array([-d[1], d[0]])
        mid = (a + c) / 2
        if garden is not None:
            if garden.contains(Point(*(mid + nv * 2.2))): nv = nv
            elif garden.contains(Point(*(mid - nv * 2.2))): nv = -nv
            else: continue
        apr = LineString([a, c]).buffer(2.8, cap_style=2, join_style=2)
        if garden is not None: apr = apr.intersection(garden.buffer(3.0))
        if not apr.is_empty and apr.area > 2: m.drape("gravel", apr, .12, step=2.0)  # above the grass drape (dz .06, coarse grid)
        # clothes line: two poles and two sagging wires, 3.6 m out from the doors
        c0 = mid + nv * 3.6
        t1, t2 = c0 - d * (L * .3), c0 + d * (L * .3)
        for t in (t1, t2):
            zg = float(ground(*t))
            m.tube("wood", [(t[0], t[1], zg - .1), (t[0], t[1], zg + 1.8)], .035, 5, "#8a6f52")
        for h in (1.55, 1.75):
            mt = (t1 + t2) / 2
            zg = float(ground(*mt))
            m.tube("metal_dark", [(t1[0], t1[1], float(ground(*t1)) + h), (mt[0], mt[1], zg + h - .18),
                                  (t2[0], t2[1], float(ground(*t2)) + h)], .016, 4, "#565b5f")


def place(cell):
    """Cars parked on the garage aprons and a bench under a street tree."""
    sf = surfaces(cell)
    cls = _cls_fn(sf)
    garden = _garden(sf)
    for b in _garages(D.in_cell("buildings", cell)):
        es = [e for e in b.get("edges") or [] if e.get("road")]
        if not es: continue
        e = min(es, key=lambda e: e["len"])
        Rr = b.ring
        a, c = np.array(Rr[e["i"]][:2]), np.array(Rr[(e["i"] + 1) % len(Rr)][:2])
        d = c - a; L = float(np.linalg.norm(d)); d = d / L
        nv = np.array([-d[1], d[0]])
        mid = (a + c) / 2
        if garden is not None:
            if garden.contains(Point(*(mid + nv * 2.0))): pass
            elif garden.contains(Point(*(mid - nv * 2.0))): nv = -nv
            else: continue
        r = rng(b["id"], "cars")
        base = math.degrees(math.atan2(d[1], d[0]))
        for k in range(r.randint(1, 3)):
            u = ((k + .5) / 2. - .5) * L * .7
            x, y = mid + d * u + nv * 2.0
            if R.in_lane(x, y, .5): continue
            if cls(x, y) in ("carriageway", "pavement", "building"): continue
            # pick the heading with the flattest 4.4 x 1.8 m footprint: the yards are on slopes
            bestdeg, bestz = None, 1e9
            for yawoff in (0, 90, 180, 270):
                rad = math.radians(base + yawoff)
                ca, sa = math.cos(rad), math.sin(rad)
                zs = [ground(x + ca * hl * sx - sa * hw * sy, y + sa * hl * sx + ca * hw * sy)
                      for hl, hw, sx, sy in ((2.2, 0, 1, 0), (2.2, 0, -1, 0), (0, .9, 0, 1), (0, .9, 0, -1),
                                             (2.2, .9, 1, 1), (2.2, .9, 1, -1), (2.2, .9, -1, 1), (2.2, .9, -1, -1))]
                zr = max(zs) - min(zs)
                if zr < bestz: bestz, bestdeg = zr, (base + yawoff) % 360
            if bestdeg is None or bestz > .13: continue
            yield f"vehicles/{CARS[r.randrange(len(CARS))]}", x, y, float(ground(x, y)) + .06, bestdeg, 1.0
    # one bench under a big tree, on the pavement side of the street
    tre = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]
    r = rng(cell, "bench")
    if tre:
        for p in r.sample(tre, min(8, len(tre))):
            x, y = p["x"], p["y"]
            if cls(x, y) not in ("grass", "yard", "pavement"): continue
            near, bd = None, 1e9
            for rl in D.in_cell("roads", cell):
                g = LineString(rl["pts"])
                q = g.interpolate(g.project(Point(x, y)))
                dd = math.hypot(q.x - x, q.y - y)
                if dd < bd: bd, near = dd, (q.x, q.y)
            if not near: continue
            dx, dy = near[0] - x, near[1] - y
            dl = math.hypot(dx, dy) or 1
            px, py = x + dx / dl * 2.3, y + dy / dl * 2.3
            if R.in_lane(px, py, .6): continue
            c2 = cls(px, py)
            if c2 not in ("pavement", "path_paved", "grass", "yard"): continue
            yield "furniture/bench_iron", px, py, float(ground(px, py)) + DZ.get(c2, 0), math.degrees(math.atan2(-dy, -dx)), 1.0
            break