"""c46_20 - the yards of the Vasil Levski east houses.

The generic ground already lays the mottled yard (dry grass + soil + worn paving) and
the pavements, and the barriers module fences the front of house-arch yards; what a
resident adds on top is missing here: a worn path from gate to front door, a gate
leaf left open where the path meets the fence, a clothes line in the back yard, a
flower bed by the gate, a sandbox, benches under the street trees, waste bins at the
gates and one container by the garages. Blocks we turned into brick get their own low
wire fence with a gate gap, because barriers only fences house-arch yards.

Everything is derived from the map data (outlines, street edges, tree points); nothing
is placed in a traffic lane or inside a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, surfaces, rng
from ks import roads as R
from ks.build import arch_of

X0, Y0, X1, Y1 = 7400.0, 2400.0, 7600.0, 2600.0
BOX = sbox(X0, Y0, X1, Y1)

KINDS = ("house", "apartments", "residential", "yes")
PATH_W = 0.9            # worn path from gate to door
FENCE_H = 1.05          # low wire fence at the pavement edge
GATE_W = 1.4
CLOTH = ["#98a1a6", "#a59a86", "#8b7d72", "#7e8388", "#9b968a"]      # muted hanging laundry
WOOD, WIRE = "#8a6f52", "#5f6266"


def _cls(sf, x, y):
    for k in ("pavement", "path_paved", "carriageway", "building", "yard", "grass", "parking"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    if c in ("pavement", "path_paved", "cycleway"): return ground(x, y) + 0.13
    if c in ("yard", "grass", "wood"): return ground(x, y) + 0.06
    return ground(x, y) + 0.02


def _houses(cell):
    """(building, street edge) for the houses that look on a street."""
    out = []
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in KINDS: continue
        se = None
        for e in b["edges"]:
            if e.get("road") and (e.get("road_dist") or 99) < 20 and e["party"] < .5 and e["len"] >= 4:
                if se is None or e["road_dist"] < se["road_dist"]: se = e
        if se is not None: out.append((b, se))
    return out


def _buildings_near(cell):
    near = sbox(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30)
    g = unary_union([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(near)])
    shapely.prepare(g)
    return g


def _plan(cell):
    """Per house: door point, outward walk (path stop, fence line), bed, sandbox."""
    sf = surfaces(cell)
    pav, car = sf.get("pavement"), sf.get("carriageway")
    out = []
    for b, se in _houses(cell):
        r = rng(b["id"], "yard")
        ring = b["ring"]; n = len(ring)
        p0 = np.array(ring[se["i"]][:2], float); p1 = np.array(ring[(se["i"] + 1) % n][:2], float)
        L = se["len"]; u = (p1 - p0) / L; nr = np.array(se["normal"], float)
        u_d = L * (0.35 + 0.3 * r.random())
        pd = p0 + u * u_d
        stop = fence_at = None
        for s in np.arange(0.25, 14.01, 0.25):
            pt = pd + nr * s
            if not BOX.contains(Point(pt)): break
            if pav is not None and pav.contains(Point(pt)): stop, fence_at = s - 0.3, s - 0.55; break
            if car is not None and car.contains(Point(pt)): stop = s - 0.3; break
        if stop is None: continue
        ang = math.degrees(math.atan2(u[1], u[0]))
        bed = sand = None
        if r.random() < .5 and fence_at and fence_at > 3:
            c = pd + nr * (fence_at - 1.1) + u * (1.9 if u_d < L / 2 else -1.9)
            if all(_cls(sf, c[0] + dx, c[1] + dy) in ("yard", "grass") for dx, dy in ((1.2, .5), (-1.2, .5), (1.2, -.5), (-1.2, -.5))):
                bed = (c[0], c[1], ang)
        if r.random() < .3 and fence_at and fence_at > 4:
            c = pd + nr * (fence_at - 1.8) + u * (-2.4 if u_d < L / 2 else 2.4)
            if all(_cls(sf, c[0] + dx, c[1] + dy) in ("yard", "grass") for dx, dy in ((1.1, 1.1), (-1.1, 1.1), (1.1, -1.1), (-1.1, -1.1))):
                sand = (c[0], c[1], ang)
        out.append(dict(b=b, se=se, p0=p0, u=u, nr=nr, L=L, u_d=u_d, pd=pd, stop=stop,
                        fence_at=fence_at, ang=ang, bed=bed, sand=sand, r=r))
    return out


def _free(hs, pts):
    return all(not hs.contains(Point(p[0], p[1])) for p in pts)


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    plan = _plan(cell)
    sands = [p["sand"] for p in plan if p["sand"]][:2]
    for f in plan:
        b, u, nr, pd = f["b"], f["u"], f["nr"], f["pd"]
        r = f["r"]
        # worn path gate -> door
        path = LineString([pd + nr * .15, pd + nr * f["stop"]]).buffer(PATH_W / 2, cap_style=2).intersection(BOX)
        m.drape("paving", path, dz=0.07, step=2, color="#b7b3aa")
        # concrete slab at the door
        c = pd + nr * .8
        slab = Polygon([c + u * a + nr * v for a, v in ((-.85, -.5), (.85, -.5), (.85, .5), (-.85, .5))])
        m.drape("paving_slab", slab, dz=0.08, step=2, color="#c6c2b8")
        if arch_of(b) == "house":
            # the barriers fence is solid here (no mapped path): hang an open gate
            # leaf on the fence line where our path crosses it
            g = pd + nr * (f["stop"] + .2)
            pts = [g + u * s * .7 for s in (-1, 1)]
            h = g - u * .7
            la = math.radians(105)
            e = h + (u * math.cos(la) - nr * math.sin(la)) * 1.4
            if _free(hs, pts + [h, e]):
                for q in pts:
                    z0 = ground(q[0], q[1]) - .05
                    m.tube("wood", [(q[0], q[1], z0), (q[0], q[1], z0 + 1.0)], .04, 4, color=WOOD)
                zh, ze = ground(h[0], h[1]), ground(e[0], e[1])
                for hv in (.35, .8):
                    m.tube("metal_dark", [(h[0], h[1], zh + hv), (e[0], e[1], ze + hv)], .02, 4, color=WIRE)
                m.tube("metal_dark", [(e[0], e[1], ze + .2), (e[0], e[1], ze + .95)], .02, 4, color=WIRE)
        elif r.random() < .55 and f["fence_at"] and f["fence_at"] > 3:
            # own low wire fence with a gate gap at the path
            p0, L, u_d = f["p0"], f["L"], f["u_d"]
            fa = f["fence_at"]
            segs = [(.4, u_d - GATE_W / 2), (u_d + GATE_W / 2, L - .4)]
            ok = True
            for a, c0 in segs:
                if c0 - a < 1.0: continue
                a_pt = p0 + u * a + nr * fa; b_pt = p0 + u * c0 + nr * fa
                if not (BOX.contains(Point(a_pt)) and BOX.contains(Point(b_pt)) and _free(hs, [a_pt, b_pt])): ok = False
            if ok:
                for a, c0 in segs:
                    if c0 - a < 1.0: continue
                    a_pt = p0 + u * a + nr * fa; b_pt = p0 + u * c0 + nr * fa
                    s = a
                    while s <= c0 + .01:
                        q = p0 + u * min(s, c0) + nr * fa
                        z0 = ground(q[0], q[1]) - .05
                        m.tube("wood", [(q[0], q[1], z0), (q[0], q[1], z0 + FENCE_H)], .045, 4, color=WOOD)
                        s += 2.2
                    for h in (.45, .75, 1.0):
                        za, zb = ground(a_pt[0], a_pt[1]) + h, ground(b_pt[0], b_pt[1]) + h
                        m.tube("metal_dark", [(a_pt[0], a_pt[1], za), (b_pt[0], b_pt[1], zb)], .012, 4, color=WIRE)
        # clothes line in the back yard
        if r.random() < .3:
            be = max((e for e in b["edges"] if e["len"] >= 6 and e["party"] < .5),
                     key=lambda e: e.get("road_dist") or 30, default=None)
            if be is not None:
                q0 = np.array(b["ring"][be["i"]][:2], float)
                q1 = np.array(b["ring"][(be["i"] + 1) % len(b["ring"])][:2], float)
                vu = (q1 - q0) / be["len"]; vn = np.array(be["normal"], float)
                cc = (q0 + q1) / 2 + vn * 2.6
                a_pt = cc - vu * 3.2; b_pt = cc + vu * 3.2
                if _free(hs, [a_pt, cc, b_pt]) and all(_cls(sf, p[0], p[1]) in ("yard", "grass") for p in (a_pt, cc, b_pt)):
                    for q in (a_pt, b_pt):
                        z0 = ground(q[0], q[1]) - .05
                        m.tube("wood", [(q[0], q[1], z0), (q[0], q[1], z0 + 2.1)], .05, 4, color=WOOD)
                    za, zb = ground(a_pt[0], a_pt[1]) + 1.95, ground(b_pt[0], b_pt[1]) + 1.95
                    m.tube("metal_dark", [(a_pt[0], a_pt[1], za), (b_pt[0], b_pt[1], zb)], .012, 4, color=WIRE)
                    rr = rng(b["id"], "cloth")
                    for t, cl in ((.25, rr.choice(CLOTH)), (.62, rr.choice(CLOTH))):
                        w0 = a_pt + (b_pt - a_pt) * t
                        zt = za + (zb - za) * t
                        m.quad("fabric", (w0[0], w0[1], zt), (w0[0] + vu[0] * 1.1, w0[1] + vu[1] * 1.1, zt),
                               (w0[0] + vu[0] * 1.1, w0[1] + vu[1] * 1.1, zt - .65), (w0[0], w0[1], zt - .65), color=cl)
    # flower beds and sandboxes
    for f in plan:
        if f["bed"]:
            cx, cy, a = f["bed"]
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            def P(al, be): return (cx + al * ca - be * sa, cy + al * sa + be * ca)
            corners = [P(-1.2, -.55), P(1.2, -.55), P(1.2, .55), P(-1.2, .55)]
            if _free(hs, corners):
                m.drape("soil", Polygon(corners), dz=0.07, step=2, color="#a8bccc")
    for cx, cy, a in sands:
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        def Q(al, be): return (cx + al * ca - be * sa, cy + al * sa + be * ca)
        if not _free(hs, [Q(1, 1), Q(-1, -1), Q(1, -1), Q(-1, 1)]): continue
        for (al, be, wl, wt) in ((0, 1.0, 2.0, .12), (0, -1.0, 2.0, .12), (1.0, 0, .12, 2.0), (-1.0, 0, .12, 2.0)):
            x, y = Q(al, be); z0 = ground(x, y)
            m.box("wood", (x, y, z0 + .17), (wl, wt, .35), rot=a, color="#9a7b52")
        m.drape("sand", Polygon([Q(-.9, -.9), Q(.9, -.9), Q(.9, .9), Q(-.9, .9)]), dz=0.25, step=2)


def place(cell):
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    for f in _plan(cell):
        if not f["bed"]: continue
        cx, cy, a = f["bed"]
        rr = rng(f"bed{cx:.0f}{cy:.0f}", "bush")
        for i in range(3):
            x = cx + rr.uniform(-.9, .9); y = cy + rr.uniform(-.4, .4)
            if hs.contains(Point(x, y)): continue
            yield "trees/shrub", x, y, _z(sf, x, y), rr.uniform(0, 360), rr.uniform(.8, 1.3)
    # benches under the street trees
    trees = [p for p in D.points.get("tree", []) if X0 <= p["x"] <= X1 and Y0 <= p["y"] <= Y1]
    n = 0
    for p in trees[::17]:
        if n >= 7: break
        x, y = p["x"], p["y"]; d = p.get("road_dir") or 0
        x += 1.7 * math.cos(math.radians(d + 90)); y += 1.7 * math.sin(math.radians(d + 90))
        if R.in_lane(x, y) or hs.contains(Point(x, y)) or _cls(sf, x, y) not in ("yard", "grass", "pavement"): continue
        po = R.push_out(x, y)
        if po is None: continue
        yield "furniture/bench_iron", po[0], po[1], _z(sf, po[0], po[1]), d + 90, 1.0
        n += 1
    # waste bins at a few gates, container by the garages, a table and bags
    gates = 0
    for f in _plan(cell):
        if gates >= 5: break
        r = rng(f["b"]["id"], "yard")
        r.random(); r.random()                      # u_d and the fence draw, same order as build
        if r.random() >= .55 and arch_of(f["b"]) != "house": continue
        u, nr, pd, u_d = f["u"], f["nr"], f["pd"], f["u_d"]
        x, y = pd + u * (u_d + GATE_W / 2 + .9) + nr * 1.1
        if R.in_lane(x, y) or not BOX.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        yield "furniture/bin_steel", x, y, _z(sf, x, y), 0, 1.0
        gates += 1
    yield "furniture/container_green", 7551, 2575, ground(7551, 2575) + 0.06, 12, 1.0
    yield "furniture/trashbag", 7549.5, 2574, ground(7549.5, 2574) + 0.06, 0, 1.0
    yield "furniture/picnic_table", 7445, 2470, ground(7445, 2470) + 0.06, 20, 1.0