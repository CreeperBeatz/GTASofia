"""c-5_-2 - Gardova glava East, the old villa quarter (Прохлада, Дрян, Ген. М. Кутузов).
1-3 floor houses of 1919-1975 in deep gardens, a 1932 block, the children's clinic
and a fenced construction site. Filled here, what the generic modules leave empty:
  - trimmed hedges along the garden line with gates and worn dirt paths from the doors,
  - a site fence (posts, rails, mesh) around the landuse=construction plot,
  - benches and a bin at the home-for-the-elderly entrance.
lod 0 only; lod 1 adds nothing."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

HEDGE_H = 1.12
HEDGE_T = .45
HEDGE_C = "#93a678"     # muted tint over the bright leaf texture
PATH_W = 1.3
GATE_GAP = 1.8
FENCE_H = 2.0           # construction site fence
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
      "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06, "bare": .0, "flowerbed": .06}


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
    n = max(1, int(line.length / 1.6))
    s = np.linspace(0, line.length, n + 1)
    pts = [np.array(line.interpolate(t).coords[0]) for t in s]
    u = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for a, b in zip(pts[:-1], pts[1:]):
        mid = (a + b) / 2
        if any(math.hypot(*(mid - g)) < GATE_GAP for g in gates): continue
        if any(shapely.LineString([(q[0], q[1]), (q[2], q[3])]).distance(Point(*mid)) < 2.2 for q in roads): continue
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
    out = []
    for b in cellr:
        Rr = b.ring
        for e in b.get("edges") or []:
            if not e.get("road") or (e.get("road_dist") or 99) > 9: continue
            a, c = np.array(Rr[e["i"]][:2]), np.array(Rr[(e["i"] + 1) % len(Rr)][:2])
            out.append((b["id"], (a + c) / 2))
    return out


def _site_fence(m, ring, roads, bx):
    """Posts, rails and wire mesh around a construction plot, with one gate at the street."""
    poly = Polygon(ring)
    line = poly.exterior.buffer(.6).boundary
    if line.geom_type != "LineString":
        line = max(line.geoms, key=lambda g: g.length)
    gate = None
    for g in roads:
        q = g.interpolate(g.project(poly.representative_point()))
        gd = line.interpolate(line.project(Point(q.x, q.y)))
        if gate is None or math.hypot(gd.x - q.x, gd.y - q.y) < math.hypot(gate[0] - q.x, gate[1] - q.y):
            gate = np.array([gd.x, gd.y])
    n = max(4, int(line.length / 3.0))
    s = np.linspace(0, line.length, n + 1)
    pts = [np.array(line.interpolate(t).coords[0]) for t in s]
    i = 0
    for a, b in zip(pts[:-1], pts[1:]):
        i += 1
        mid = (a + b) / 2
        if gate is not None and math.hypot(*(mid - gate)) < 3.0: continue
        # keep the fence inside the cell and off the carriageway (the plot edge follows a street)
        if not (bx.contains(Point(*a)) and bx.contains(Point(*b))): continue
        if R.in_lane(a[0], a[1], .5) or R.in_lane(b[0], b[1], .5): continue
        za, zb = float(ground(*a)), float(ground(*b))
        m.tube("metal_dark", [(a[0], a[1], za - .1), (a[0], a[1], za + FENCE_H + .05)], .05, 5, "#6f7477")
        # corrugated sheet panel (grey or grey-green, alternating), both faces so it never disappears
        col = "#79828a" if i % 3 else "#6e7b72"
        z0a, z0b = za + .10, zb + .10
        z1a, z1b = za + FENCE_H - .12, zb + FENCE_H - .12
        p = [(a[0], a[1], z0a), (b[0], b[1], z0b), (b[0], b[1], z1b), (a[0], a[1], z1a)]
        m.quad("metal", p[0], p[1], p[2], p[3], color=col)
        m.quad("metal", p[3], p[2], p[1], p[0], color=col)
        m.tube("metal_dark", [(a[0], a[1], z1a), (b[0], b[1], z1b)], .02, 4, "#5c6165")
    if gate is not None:
        zg = float(ground(*gate))
        for sg in (-1, 1):
            t = line.interpolate(line.project(Point(*gate)) + sg * 3.0)
            if not bx.contains(Point(t.x, t.y)): continue
            if R.in_lane(t.x, t.y, .5): continue
            m.tube("metal_dark", [(t.x, t.y, zg - .1), (t.x, t.y, zg + FENCE_H)], .05, 5, "#7d8286")


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    garden = _garden(sf)
    bx = cell_box(cell).buffer(-.4)
    cellr = D.in_cell("buildings", cell)
    lines = _garden_lines(sf, garden, bx)
    roads = _road_segs(cell)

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

    for a in D.in_cell("areas", cell):
        t = a.get("tags") or {}
        kind = str(a.get("kind") or "")
        if (t.get("landuse") or kind.split("=", 1)[-1]) == "construction":
            ring = a.get("ring") or a.get("geom")
            if ring: _site_fence(m, ring, [LineString([(q[0], q[1]), (q[2], q[3])]) for q in roads], bx)


def place(cell):
    """Benches and a bin at the home-for-the-elderly, one bench under a tree."""
    sf = surfaces(cell)
    cls = _cls_fn(sf)
    r = rng(cell, "place")
    home = D.by_id.get("w170854229")
    es = (home.get("edges") or []) if home else []
    e = es[2] if len(es) > 2 else (max(es, key=lambda e: e["len"]) if es else None)
    if home and e:
        Rr = home.ring
        a, c = np.array(Rr[e["i"]][:2]), np.array(Rr[(e["i"] + 1) % len(Rr)][:2])
        d = c - a; d = d / (np.linalg.norm(d) or 1)
        nv = np.array([-d[1], d[0]])
        p0 = a + d * 5.32
        for sg in (1, -1):
            p = p0 + nv * sg * 2.5
            if cls(p[0], p[1]) in ("pavement", "path_paved", "grass", "yard") and not R.in_lane(p[0], p[1], .6):
                c2 = cls(p[0], p[1])
                yield "furniture/bench_iron", p[0], p[1], float(ground(p[0], p[1])) + DZ.get(c2, 0), math.degrees(math.atan2(-nv[1] * sg, -nv[0] * sg)), 1.0
                yield "furniture/bin_steel", p[0] + d[0] * 1.6, p[1] + d[1] * 1.6, float(ground(p[0], p[1])) + DZ.get(c2, 0), r.uniform(0, 360), 1.0
                break
    tre = [p for p in D.points.get("tree", ()) if p.get("cell") == cell]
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