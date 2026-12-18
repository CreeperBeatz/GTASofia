"""c49_16 - the village quarter (mahala) at the west foot of Sofia airport, between
Ivan Nedelkov Shablin and 527-ma streets: small 1-floor lime-washed houses with tile
roofs, yard sheds, fruit trees and open grass. The generic modules build the houses and
the streets; this file fills what they leave empty:

  - low front garden fences (plaster base + rails, solid walls, concrete panels,
    wire farm fences) with gate posts and open leaves where the front door faces
    the lane; never where a pavement, a footpath or an already fenced yard is,
  - paved paths from the gate to the porch and concrete aprons down to the kerb,
  - backyards: clothes lines with laundry, wire-fenced vegetable plots with soil,
    tyre planters and a fruit tree, a few car ports on posts,
  - place(): a few cars parked in the front yards, two benches by the big trees.

lod 0 only; lod 1 draws nothing (the village reads from far as roofs and trees)."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from ks import D, ground, rng, surfaces, kit, Wall
from ks import roads as R

# ---------------------------------------------------------------- palette
WALLS = ["#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#cabfae", "#d1c7b3"]
PANEL = ["#b8b4aa", "#aca89e", "#c0bcb1", "#b3aea2"]
CAP = "#b5b1a8"
POST = "#b0aca3"
RAIL = "#565b5e"
WIRE = "#8f9498"
WOOD = ["#98826a", "#8b765e", "#a18d73"]
CLOTH = ["#a8433e", "#3f5d8a", "#c8c2b2", "#7a8a6a", "#bfa03e", "#8a4f6e", "#5e6970", "#d8d4c6"]
SOIL = "#6a5646"
TYRE = "#3a3a38"
SHED_ROOF = ["#6f7a76", "#7d7466", "#5f6a6e", "#84705a", "#71787a"]

GATE_W = 2.6               # gate opening in the front fence
PATH_W = 1.3               # paved path gate -> porch
POST_STEP = 2.4            # fence posts


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _nrm(p, q):
    """Outward normal and direction of a counter-clockwise outline edge p->q."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    return np.array([dy / L, -dx / L]), np.array([dx / L, dy / L])


def _ds(m, mat, a, b, c, d, color):
    """Double-sided flat quad."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, d, c, b, a, color)


def _lane_edge(M):
    """Distance from point M to the edge of the nearest driving lane (carriageway border)."""
    best = 1e9
    P = Point(M)
    for r in R.drivable():
        d = R.line(r).distance(P) - r["width"] / 2
        if d < best: best = d
    return best


def _fence_t(le):
    """How far the front fence stands out from the wall, for a house le metres from the lane."""
    return max(1.9, min(min(le * .55, le - 1.7), 6.5))


def _ctx(cell, houses):
    """cellb, polygons of every building near the cell, the lanes (as the checker sees
    them, +0.3 m), pavement+path surfaces, and the yard fences ground.barriers builds."""
    cellb = D.cells[cell]["bounds"]
    near = sbox(*cellb).buffer(30)
    blds = [b for b in D.buildings if b.poly().intersects(near)]
    polys = [Polygon(b.ring) for b in blds]
    ls = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
          if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)]
    lane = (shapely.union_all(ls) if ls else Point(1e9, 1e9)).buffer(.3)
    sf = surfaces(cell)
    pg = [sf[k] for k in ("pavement", "path_paved", "path_unpaved") if sf.get(k) is not None and not sf[k].is_empty]
    pav = shapely.union_all(pg) if pg else None
    # the yard edges ground.barriers fences (yards >= 60 m2 whose boundary touches the pavement)
    gsegs = []
    yards, pvv = sf.get("yard"), sf.get("pavement")
    if yards is not None and pvv is not None:
        pb = pvv.buffer(0.9)
        hp = [Polygon(b.ring) for b in houses]
        mapped = [LineString(l["pts"]) for l in D.in_cell("lines", cell) if str(l["kind"]).startswith("barrier")]
        for y in _polys(yards):
            if y.geom_type != "Polygon" or y.area < 60: continue
            if not any(y.distance(h) < 14 for h in hp): continue
            bds = y.boundary
            for bl in (bds.geoms if bds.geom_type == "MultiLineString" else [bds]):
                if bl.geom_type != "LineString": continue
                cs = list(bl.coords)
                for p, q in zip(cs[:-1], cs[1:]):
                    if LineString([p, q]).intersection(pb).length > 1.0 and not any(LineString([p, q]).distance(mp) < 1.3 for mp in mapped):
                        gsegs.append(LineString([p, q]))
    return cellb, polys, lane, pav, gsegs


def _free(ctx, P, margin=.4, pad=1.5):
    """A spot for an object: inside the cell, out of every building and out of the lanes."""
    cellb, polys, lane = ctx[0], ctx[1], ctx[2]
    if not (cellb[0] + pad < P[0] < cellb[2] - pad and cellb[1] + pad < P[1] < cellb[3] - pad): return False
    if any(pl.buffer(margin).contains(Point(P)) for pl in polys): return False
    if lane.buffer(margin).contains(Point(P)): return False
    return True


# ---------------------------------------------------------------- front fences
def _fence(m, b, e, t, ctx):
    """Low garden fence along the road-side edge, pushed out by t metres."""
    cellb, polys, lane, pav, gsegs = ctx
    ring = b.ring
    p, q = np.asarray(ring[e["i"]], float), np.asarray(ring[(e["i"] + 1) % len(ring)], float)
    n, u = _nrm(p, q)
    A, B = p + n * t, q + n * t
    L = math.dist(A, B)
    if L < 2.4: return None
    fl = LineString([tuple(A), tuple(B)])
    for k in range(max(2, int(L)) + 1):                               # the whole run must stay clear
        Z = A + (B - A) * (k / max(2, int(L)))
        if not (cellb[0] + 1 < Z[0] < cellb[2] - 1 and cellb[1] + 1 < Z[1] < cellb[3] - 1): return None
        if lane.contains(Point(Z)): return None
        if any(pl.buffer(.3).contains(Point(Z)) for pl in polys): return None
    if pav is not None and fl.intersection(pav).length > .5: return None      # never block a pavement or footpath
    if any(g.distance(fl) < 2.5 for g in gsegs): return None                  # already fenced by ground.barriers
    r = rng(b.id, "fence")
    kind = r.choices(("wall_rail", "wall", "panel", "wire"), (.4, .27, .2, .13))[0]
    wcol = r.choice(WALLS) if kind != "wire" else r.choice(WOOD)
    h = {"wall_rail": 1.5, "wall": r.uniform(1.15, 1.4), "panel": 1.5, "wire": 1.1}[kind]
    door = (b.main_edge() or {}).get("i")
    gate = (L / 2 - GATE_W / 2, L / 2 + GATE_W / 2) if door == e["i"] and L > GATE_W + 2.0 else None
    gz = ground(*A)
    wld = Wall(A, B, gz - .15, gz + 2.3)
    ang = math.atan2(u[1], u[0])
    nseg = max(1, round(L / POST_STEP))
    grid = [i * L / nseg for i in range(nseg + 1)]
    cuts = sorted(set(grid + (list(gate) if gate else [])))
    for s0, s1 in zip(cuts, cuts[1:]):                                        # fence pieces, gate left open
        if s1 - s0 < .12: continue
        if gate and s0 >= gate[0] - 1e-6 and s1 <= gate[1] + 1e-6: continue
        a = A + (B - A) * (s0 / L); c = A + (B - A) * (s1 / L)
        if lane.contains(Point(a)) or lane.contains(Point(c)): continue
        wd = s1 - s0
        if kind == "wall_rail":
            m.block("plaster", wld, s0, .15, wd, .5, -.11, .11, wcol)         # low plaster base
            for zz in (1.0, 1.42):
                m.tube("rail", [[a[0], a[1], gz + zz], [c[0], c[1], gz + zz]], .024, 4, RAIL)
        elif kind == "wall":
            m.block("plaster", wld, s0, .15, wd, h, -.12, .12, wcol)
            m.block("concrete", wld, s0, .15 + h, wd, .07, -.16, .16, CAP)
        elif kind == "panel":
            m.block("concrete", wld, s0 + .015, .15, wd - .03, h - .08, -.05, .05, r.choice(PANEL))
        else:
            for zz in (.45, .85):
                m.tube("rail", [[a[0], a[1], gz + zz], [c[0], c[1], gz + zz]], .01, 4, WIRE)
    for s in grid:                                                            # posts on every division
        if gate and gate[0] - .05 < s < gate[1] + .05: continue
        a = A + (B - A) * (s / L)
        if lane.contains(Point(a)): continue
        sz = h + .27
        m.box("concrete", (a[0], a[1], gz - .15 + sz / 2), (.13, .13, sz), math.degrees(ang), POST if kind != "wire" else r.choice(WOOD))
    if gate:                                                                  # gate posts + open leaves
        ln = GATE_W / 2 - .18
        for gu, sgn in ((gate[0], 1), (gate[1], -1)):
            a = A + (B - A) * (gu / L)
            m.box("concrete", (a[0], a[1], gz + .7), (.16, .16, 1.7), math.degrees(ang), POST)
            d = ang + sgn * 1.9
            tip = (a[0] + math.cos(d) * ln, a[1] + math.sin(d) * ln)
            if lane.contains(Point(tip)): continue
            _ds(m, "metal_dark", [a[0], a[1], gz + .12], [a[0], a[1], gz + 1.2], [tip[0], tip[1], gz + 1.14], [tip[0], tip[1], gz + .16], "#5d666c")
    return A, B, gate


# ---------------------------------------------------------------- yards
def _clothesline(m, C, u, r):
    perp = np.array([-u[1], u[0]])
    posts = []
    for su, sp in ((-2.4, -1.4), (-2.4, 1.4), (2.4, -1.4), (2.4, 1.4)):
        P = C + u * su + perp * sp
        z = ground(*P)
        m.box(r.choice(("wood", "metal_dark")), (P[0], P[1], z + .95), (.08, .08, 2.1), 0, r.choice(WOOD))
        posts.append((P, z))
    for (P0, z0), (P1, z1) in (((posts[0][0], posts[0][1]), (posts[1][0], posts[1][1])), ((posts[2][0], posts[2][1]), (posts[3][0], posts[3][1]))):
        m.tube("rail", [[P0[0], P0[1], z0 + 1.98], [P1[0], P1[1], z1 + 1.98]], .008, 4, WIRE)
    for k in range(r.randint(2, 4)):                                 # laundry on the near line
        t = .18 + .64 * r.random()
        P = posts[0][0] + (posts[1][0] - posts[0][0]) * t
        z = posts[0][1] + (posts[1][1] - posts[0][1]) * t + 1.96
        wdt = r.uniform(.6, 1.1); hg = r.uniform(.8, 1.25)
        a = P - u * wdt / 2; b = P + u * wdt / 2
        _ds(m, "fabric", [a[0], a[1], z], [b[0], b[1], z], [b[0], b[1], z - hg], [a[0], a[1], z - hg], r.choice(CLOTH))


def _veg_plot(m, C, r, ctx, tree):
    ang = r.choice((0, 0, 45, 90))
    a = math.radians(ang)
    u = np.array([math.cos(a), math.sin(a)]); v = np.array([-u[1], u[0]])
    Wd, Ld = r.uniform(5.5, 7.5), r.uniform(4.0, 5.5)
    cor = [C + u * su * Wd / 2 + v * sp * Ld / 2 for su, sp in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mid = [C + u * su * Wd / 2 for su in (-1, 1)] + [C + v * sp * Ld / 2 for sp in (-1, 1)]
    for P in cor + mid:
        if not _free(ctx, P, .3, 1.2): return
    zs = [ground(*P) for P in cor]
    for i in range(4):                                               # posts + two wires around
        P0, P1 = cor[i], cor[(i + 1) % 4]
        z0, z1 = zs[i], zs[(i + 1) % 4]
        m.box("wood", (P0[0], P0[1], z0 + .4), (.08, .08, 1.1), 0, r.choice(WOOD))
        for hgt in (.45, .85):
            m.tube("rail", [[P0[0], P0[1], z0 + hgt], [P1[0], P1[1], z1 + hgt]], .01, 4, WIRE)
    m.drape("soil", Polygon([tuple(P) for P in cor]), .05, 2.0, SOIL)
    for k in range(r.randint(1, 2)):                                 # tyre planters
        P = C + u * r.uniform(-Wd / 3, Wd / 3) + v * r.uniform(-Ld / 3, Ld / 3)
        m.revolve("rubber", [(.18, 0), (.42, .03), (.45, .12), (.42, .21), (.18, .24)], (P[0], P[1], ground(*P)), 8, TYRE)
    if tree:
        P = C + v * r.uniform(-.5, .5)                               # one fruit tree
        kit.add(m, "tree/fruit", 0, pos=(P[0], P[1], ground(*P)), rot=r.uniform(0, 360), scale=r.uniform(.8, 1.1))


def _carport(m, C, u, r, ctx):
    perp = np.array([-u[1], u[0]])
    Wd, Ld, H = 5.6, 3.0, 2.45
    cor = [C + u * su * Ld / 2 + perp * sp * Wd / 2 for su, sp in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for P in cor:
        if not _free(ctx, P, .3, 1.2): return
    if not _free(ctx, C, .3, 1.2): return
    zs = [ground(*P) for P in cor]
    for P, z in zip(cor, zs):
        m.box("metal_dark", (P[0], P[1], z + H / 2 - .1), (.1, .1, H + .2), 0, "#6d7073")
    zA = max(zs[0], zs[3]) + H; zB = max(zs[1], zs[2]) + H - .25     # shed roof falling to one side
    _ds(m, "roof_metal", [cor[0][0], cor[0][1], zA], [cor[1][0], cor[1][1], zB], [cor[2][0], cor[2][1], zB], [cor[3][0], cor[3][1], zA], r.choice(SHED_ROOF))
    m.tube("metal_dark", [[cor[0][0], cor[0][1], zA], [cor[3][0], cor[3][1], zA]], .03, 4, "#5d666c")


# ---------------------------------------------------------------- main
def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    bs = list(D.in_cell("buildings", cell))
    ctx = _ctx(cell, bs)
    cellb = ctx[0]
    for b in bs:
        r = rng(b.id, "yard")
        ed = [e for e in b.edges if e.get("road") and e["party"] < .5]
        if not ed: continue
        e = min(ed, key=lambda e: e.get("road_dist", 99))
        if e.get("road_dist", 99) > 26: continue
        ring = b.ring
        p, q = np.asarray(ring[e["i"]], float), np.asarray(ring[(e["i"] + 1) % len(ring)], float)
        n, u = _nrm(p, q)
        M = (p + q) / 2
        le = _lane_edge(M)
        cx, cy = b.centre
        C = np.array([cx, cy], float)
        rad = max(b.box) / 2
        # ---- front fence + path + apron
        if le > 3.4:
            t = _fence_t(le)
            got = _fence(m, b, e, t, ctx)
            if got:
                A, B, gate = got
                L = math.dist(A, B)
                door = (b.main_edge() or {}).get("i")
                if door == e["i"] and gate:
                    G = A + (B - A) * ((gate[0] + gate[1]) / 2 / L)
                    Dp = M + n * .15
                    m.drape("paving_slab", LineString([tuple(G - n * .2), tuple(Dp)]).buffer(PATH_W / 2, cap_style=2), .06, 1.0)
                    run = min(le - t - .7, 6.0)
                    if run > .8:
                        ap = LineString([tuple(G + n * .1), tuple(G + n * run)]).intersection(sbox(*cellb).buffer(1.0))
                        for g in _polys(ap):
                            if g.length > .5: m.drape("concrete", g.buffer(1.4, cap_style=2), .045, 1.0)
        # ---- backyard: clothes line
        if r.random() < .5:
            Back = C - n * (rad + r.uniform(4.5, 7.0))
            pu = np.array([-u[1], u[0]])                               # the frame _clothesline uses
            spots = [Back + u * su + pu * sp for su, sp in ((-2.4, -1.4), (-2.4, 1.4), (2.4, -1.4), (2.4, 1.4))]
            spots += [Back - u * 2.4, Back + u * 2.4]                  # midpoints of the two wires
            if all(_free(ctx, P, .5, 1.5) for P in spots):
                _clothesline(m, Back, u, rng(b.id, "line"))
        # ---- car port on the side
        if r.random() < .14:
            side = np.array([-n[1], n[0]]) * (1 if r.random() < .5 else -1)
            P = C + side * (rad + 3.1) - n * 1.0
            if _free(ctx, P, 2.2, 1.5):
                _carport(m, P, u, rng(b.id, "carport"), ctx)
    # ---- vegetable plots in the open ground between the houses
    built = [Polygon(b.ring).buffer(6.5) for b in D.buildings if b.poly().intersects(sbox(*cellb).buffer(30))]
    gr, yd = sf.get("grass"), sf.get("yard")
    step = 13.0
    x0, y0, x1, y1 = cellb
    made = 0
    for iy in range(int((y1 - y0) / step)):
        for ix in range(int((x1 - x0) / step)):
            if made >= 12: break
            rr = rng(cell, "veg", ix, iy)
            P = np.array([x0 + (ix + .5) * step + rr.uniform(-3, 3), y0 + (iy + .5) * step + rr.uniform(-3, 3)])
            r = rng(cell, "vegplot", ix, iy)
            if r.random() > .22: continue
            if any(pl.contains(Point(P)) for pl in built): continue
            if not _free(ctx, P, 3.0, 2.0): continue
            pt = Point(P)
            if gr is not None and not gr.contains(pt) and not (yd is not None and yd.contains(pt)): continue
            _veg_plot(m, P, rng(cell, "vp", ix, iy), ctx, tree=r.random() < .6)
            made += 1


def place(cell):
    """A few cars in the front yards and two benches by the big trees."""
    cellb = D.cells[cell]["bounds"]
    near = sbox(*cellb).buffer(30)
    blds = [b for b in D.buildings if b.poly().intersects(near)]
    hs = shapely.union_all([b.poly().buffer(-.3) for b in blds])
    ls = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
          if not r.get("tunnel") and not r.get("bridge") and R.line(r).intersects(near)]
    lane = shapely.union_all(ls) if ls else Point(1e9, 1e9)
    sf = surfaces(cell)
    pav = sf.get("pavement")
    CAR = ["hatch", "compact", "saloon", "wagon", "punto", "logan", "merc", "vaz", "suzuki", "hatch5"]
    taken = []
    for b in D.in_cell("buildings", cell):
        r = rng(b.id, "car")
        if r.random() > .34: continue
        ed = [e for e in b.edges if e.get("road") and e["party"] < .5]
        if not ed: continue
        e = min(ed, key=lambda e: e.get("road_dist", 99))
        ring = b.ring
        p, q = np.asarray(ring[e["i"]], float), np.asarray(ring[(e["i"] + 1) % len(ring)], float)
        n, u = _nrm(p, q)
        M = (p + q) / 2
        le = _lane_edge(M)
        if le < 4.0: continue
        t = _fence_t(le)
        if t < 3.0: continue                                 # front yard too tight for a car
        off = min(t - 1.4, 3.2)
        door = (b.main_edge() or {}).get("i")
        if door == e["i"] and le > 3.4 and e["len"] > GATE_W + 2.0:
            jmin, jmax = 2.95, e["len"] / 2 - 2.35           # keep clear of the path to the door
        else:
            jmin, jmax = 0.0, e["len"] / 2 - 2.45
        if jmax < jmin: continue
        j = r.choice((1, -1)) * r.uniform(jmin, jmax) if jmax > jmin else 0.0
        P = M + n * off + u * j
        if not (cellb[0] + 2 < P[0] < cellb[2] - 2 and cellb[1] + 2 < P[1] < cellb[3] - 2): continue
        pt = Point(P)
        if lane.contains(pt) or hs.contains(pt): continue
        if any(math.dist(P, T) < 4.5 for T in taken): continue
        taken.append(P)
        yield "vehicles/" + r.choice(CAR), P[0], P[1], ground(*P) + .02, math.degrees(math.atan2(u[1], u[0])) + (180 if r.random() < .5 else 0), 1.0
    # two benches where the lane bends, under the widest trees
    trees = sorted([t for t in D.points.get("tree", []) if t["cell"] == cell], key=lambda t: -(t.get("crown") or 0))
    bpolys = [Polygon(b.ring) for b in blds]
    nb = 0
    for t in trees:
        if nb >= 2: break
        x, y = t["x"], t["y"]
        if not (cellb[0] + 3 < x < cellb[2] - 3 and cellb[1] + 3 < y < cellb[3] - 3): continue
        a = rng(x, y, "brot").uniform(0, 2 * math.pi)
        bx, by = x + math.cos(a) * 1.4, y + math.sin(a) * 1.4
        pt = Point(bx, by)
        if lane.contains(pt) or hs.contains(pt): continue
        if any(pl.contains(pt) for pl in bpolys): continue
        z = ground(bx, by) + (.13 if pav is not None and pav.contains(pt) else .02)
        yield "furniture/bench_iron", bx, by, z, math.degrees(a) + 90, 1.0
        nb += 1