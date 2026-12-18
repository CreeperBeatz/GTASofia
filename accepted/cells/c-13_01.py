"""c-13_01: middle of the Gorna Banya military district: serpentine barracks row,
warehouses, a shop, small houses. Yards: clothes lines, benches under the trees,
waste containers, picnic tables, one transformer hut. Heights from ground(x, y)."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CLOTH = ["#b9b4a6", "#8f9aa5", "#a58f8a", "#c7c2b2", "#7d8894", "#b0a488", "#9aa5a0"]
ZD = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
      "yard": .06, "grass": .06, "wood": .06, "parking": .0, "carriageway": .0, "": .0}


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g.contains(p): return k
    return ""


def _z(sf, x, y): return ground(x, y) + ZD.get(_cls(sf, x, y), 0.0)


def _blds(cell):
    bx = cell_box(cell).buffer(40)
    return [Polygon(b["ring"]) for b in D.buildings if shapely.Point(b["centre"]).within(bx)]


def _ok(sf, blds, x, y):
    if R.in_lane(x, y, .2): return False
    p = Point(x, y)
    if _cls(sf, x, y) in ("building", "carriageway", "water"): return False
    for g in blds:
        if g.buffer(-.4).contains(p): return False
    return True


def _W(x, y, L, rot, z0, z1):
    from ks import Wall
    a = math.radians(rot)
    p = (x - math.cos(a) * L / 2, y - math.sin(a) * L / 2)
    q = (x + math.cos(a) * L / 2, y + math.sin(a) * L / 2)
    return Wall(p, q, z0, z1)


def _clothes(m, ax, ay, bx, by, r):
    za, zb = ground(ax, ay), ground(bx, by)
    z = max(za, zb) + r.uniform(1.8, 2.0)
    for x, y in ((ax, ay), (bx, by)):
        m.tube("metal", [(x, y, ground(x, y) - .05), (x, y, z)], .035, 6, "#77756c")
    m.tube("metal_dark", [(ax, ay, z), (bx, by, z)], .012, 4, "#4c4a45")
    ang = math.degrees(math.atan2(by - ay, bx - ax))
    n = r.randint(3, 5)
    for i in range(n):
        t = (i + 1) / (n + 1) + r.uniform(-.07, .07)
        t = min(max(t, .1), .9)
        x, y = ax + (bx - ax) * t, ay + (by - ay) * t
        h = r.uniform(.55, .85); w = r.uniform(.4, .7)
        m.box("fabric", (x, y, z - h / 2 - .02), (w, .02, h), ang, r.choice(CLOTH))


def _lines(cell, m, lod, r, cap):
    sf = surfaces(cell); blds = _blds(cell)
    made = 0
    for b in D.in_cell("buildings", cell):
        if made >= cap: break
        if b["area"] < 60: continue
        E = sorted(b["edges"], key=lambda e: -e["len"])
        for e in E[:2]:
            if e["party"] > .5 or e["len"] < 8: continue
            i = e["i"]; p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            L = math.dist(p, q); ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = e["normal"]
            off = r.choice((2.6, 3.2, 4.0))
            ll = r.uniform(5.0, 8.0)
            cx, cy = (p[0] + q[0]) / 2 + nx * off, (p[1] + q[1]) / 2 + ny * off
            ax, ay = cx - ux * ll / 2, cy - uy * ll / 2
            bx2, by2 = cx + ux * ll / 2, cy + uy * ll / 2
            if not (_ok(sf, blds, ax, ay) and _ok(sf, blds, bx2, by2)): continue
            if not all(cell_box(cell).buffer(-1.5).contains(Point(x, y)) for x, y in ((ax, ay), (bx2, by2))): continue
            _clothes(m, ax, ay, bx2, by2, r)
            made += 1
            break


def _hut(m, x, y, r):
    gz = ground(x, y); rot = r.uniform(0, 180)
    m.box("concrete", (x, y, gz + 1.05), (1.7, 1.3, 2.1), rot, "#b3aea2")
    m.panel("metal_dark", _W(x, y, 1.7, rot, gz - .3, gz + 2.2), .55, .35, .6, 1.7, .01, "#5c5f5e")
    m.panel("metal", _W(x, y, 1.3, rot + 90, gz - .3, gz + 2.2), .3, 1.55, .7, .35, .01, "#6e7a72")
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    pad = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in ((-1.5, -1.3), (1.5, -1.3), (1.5, 1.3), (-1.5, 1.3))]
    m.drape("gravel", Polygon(pad), .05, 2.0)


def _paths(cell, m, lod, r, cap=6):
    """Worn dirt strips along the open sides of the warehouses: the way from door to
    door was never paved, so the grass beside the long walls stays trodden."""
    if lod != 0: return
    sf = surfaces(cell); blds = _blds(cell); cb = cell_box(cell).buffer(-1.5)
    made = 0
    for b in D.in_cell("buildings", cell):
        if made >= cap: return
        if b["area"] < 600: continue
        E = [e for e in sorted(b["edges"], key=lambda e: -e["len"]) if e["party"] < .5 and e["len"] >= 12][:2]
        for e in E:
            i = e["i"]; p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
            L = math.dist(p, q); ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = e["normal"]; hw, o = .55, r.choice((4.5, 5.5, 6.5))
            a = (p[0] + ux * L * .1 + nx * o, p[1] + uy * L * .1 + ny * o)
            c = (p[0] + ux * L * .9 + nx * o, p[1] + uy * L * .9 + ny * o)
            mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
            if R.in_lane(mx, my, .2) or _cls(sf, mx, my) in ("building", "carriageway", "water"): continue
            if not all(cb.contains(Point(x, y)) for x, y in (a, c)): continue
            poly = Polygon([(a[0] - nx * hw, a[1] - ny * hw), (a[0] + nx * hw, a[1] + ny * hw),
                            (c[0] + nx * hw, c[1] + ny * hw), (c[0] - nx * hw, c[1] - ny * hw)])
            if any(poly.intersection(g).area > 1 for g in blds): continue
            m.drape("soil", poly, .09, 2.0)
            made += 1


def build(cell, m, lod):
    if lod != 0: return
    r = rng(cell, "details")
    _paths(cell, m, lod, r)
    _lines(cell, m, lod, r, 6)
    sf = surfaces(cell); blds = _blds(cell)
    for _ in range(200):
        bb = cell_box(cell).bounds
        x, y = r.uniform(bb[0] + 2.5, bb[2] - 2.5), r.uniform(bb[1] + 2.5, bb[3] - 2.5)
        if _ok(sf, blds, x, y) and _cls(sf, x, y) in ("yard", "grass", "bare"):
            _hut(m, x, y, r); break


def place(cell):
    r = rng(cell, "props")
    from ks import build as B
    sf = surfaces(cell); blds = _blds(cell)
    trees = [p for p in D.points["tree"] if p["cell"] == cell]
    used = []
    def free(x, y, rad=2.0):
        if not _ok(sf, blds, x, y): return False
        for q in used:
            if math.dist((x, y), q) < rad: return False
        used.append((x, y)); return True
    # shop front: a bench and a bin where the shop meets the street
    for b in D.in_cell("buildings", cell):
        if B.arch_of(b) != "retail": continue
        e = b.main_edge(); i = e["i"]
        p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nx, ny = e["normal"]
        for t, nm in ((.3, "furniture/bench"), (.62, "furniture/bin_steel")):
            x = p[0] + (q[0] - p[0]) * t + nx * r.uniform(2.2, 3.2)
            y = p[1] + (q[1] - p[1]) * t + ny * r.uniform(2.2, 3.2)
            if free(x, y, 2.0):
                yield nm, x, y, _z(sf, x, y), math.degrees(math.atan2(ny, nx)) + r.uniform(-5, 5), 1.0
    # benches under some trees
    for t in trees:
        if r.random() > .3: continue
        a = r.uniform(0, 2 * math.pi); d = r.uniform(1.6, 2.6)
        bx, by = t["x"] + math.cos(a) * d, t["y"] + math.sin(a) * d
        if not free(bx, by, 2.5): continue
        rot = math.degrees(math.atan2(t["y"] - by, t["x"] - bx))
        yield "furniture/bench_iron" if r.random() < .6 else "furniture/bench", bx, by, _z(sf, bx, by), rot + r.uniform(-6, 6), r.uniform(.9, 1.05)
    # waste containers by the warehouses and barracks
    for b in [b for b in D.in_cell("buildings", cell) if b["area"] > 600]:
        E = sorted(b["edges"], key=lambda e: -e["len"])
        e = E[0]; i = e["i"]; p, q = b["ring"][i], b["ring"][(i + 1) % len(b["ring"])]
        nx, ny = e["normal"]
        for t in (.15, .75):
            x = p[0] + (q[0] - p[0]) * t + nx * r.uniform(3.0, 4.5)
            y = p[1] + (q[1] - p[1]) * t + ny * r.uniform(3.0, 4.5)
            if free(x, y, 2.0):
                yield "furniture/container", x, y, _z(sf, x, y), math.degrees(math.atan2(ny, nx)), 1.0
    # a picnic table or two in the open
    for _ in range(4):
        x, y = r.uniform(*cell_box(cell).bounds[0:2]), r.uniform(*cell_box(cell).bounds[2:4])
        if not free(x, y, 3.0): continue
        if _cls(sf, x, y) not in ("yard", "grass"): continue
        yield "furniture/picnic_table", x, y, _z(sf, x, y), r.uniform(0, 180), 1.0