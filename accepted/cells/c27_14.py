"""c27_14: Ген. Гурко 70-76 across from the sports island. Adds what the map does
not carry: the metal-bars fence of the small football court, a railing along the
"Мост на спорта" pond where the pavement comes within a couple of metres of the
water, and a few benches / playground kit around the green wedge.
"""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import Mesh, ground, rng, surfaces, D, cell_box
from ks import roads as RO

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "pitch": .06, "flowerbed": .06, "parking": 0.0}


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt): return k
    return None


# ---------------------------------------------------------------- fences & rails
def _bars_fence(m, ring, z, h=2.2, step=.25, gap=None):
    """metal-bars fence around a closed polyline; gap=(u0,u1) on the first edge leaves a gate"""
    pts = list(ring)
    if math.dist(pts[0], pts[-1]) < .01: pts = pts[:-1]
    r = rng(tuple(ring[0]), "fence")
    col = r.choice(["#3e4a42", "#41474b", "#4a4440"])
    for a, b in zip(pts, pts[1:] + pts[:1]):
        ln = LineString([a, b])
        n = max(1, int(ln.length / step))
        for i in range(n + 1):
            t = i / n
            if gap is not None and a == pts[0] and gap[0] < t * ln.length < gap[1]: continue
            x, y = ln.interpolate(ln.length * t).coords[0]
            if RO.in_lane(x, y, .3): continue
            zz = float(ground(x, y)) + .06
            m.tube("metal_dark", [(x, y, zz), (x, y, zz + h)], .022, 4, color=col)
        m2 = max(1, int(ln.length / 2.6))
        for i in range(m2 + 1):
            x, y = ln.interpolate(ln.length * i / m2).coords[0]
            if RO.in_lane(x, y, .3): continue
            zz = float(ground(x, y)) + .06
            m.tube("metal_dark", [(x, y, zz), (x, y, zz + h + .06)], .04, 6, color=col)
        for zz in (z + .15, z + h - .05):
            m.tube("metal_dark", [(a[0], a[1], zz), (b[0], b[1], zz)], .03, 4, color=col)


def _rail(m, pts, h=.95, col="#454b4f"):
    """post-and-rail railing along a polyline; posts every ~1.9 m"""
    for a, b in zip(pts, pts[1:]):
        if math.dist(a, b) < .1: continue
        ln = LineString([a, b])
        za, zb = float(ground(*a)), float(ground(*b))
        m.tube("metal_dark", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .028, 4, color=col)
        m.tube("metal_dark", [(a[0], a[1], za + h * .55), (b[0], b[1], zb + h * .55)], .022, 4, color=col)
        n = max(1, int(ln.length / 1.9))
        for i in range(n + 1):
            t = i / n
            x, y = ln.interpolate(ln.length * t).coords[0]
            zz = za + (zb - za) * t
            m.tube("metal_dark", [(x, y, zz), (x, y, zz + h)], .035, 5, color=col)


def build(cell, m, lod):
    """court fence + pond railing; farther views: nothing"""
    if lod > 0: return
    sf = surfaces(cell)

    # ---- the small football court (pitch ~3608-3636, 1338-1364): metal-bars fence, gate to the south
    pitch = sf.get("pitch")
    if pitch is not None:
        g = max((pitch.geoms if hasattr(pitch, "geoms") else [pitch]), key=lambda p: p.area)
        x0, y0, x1, y1 = g.bounds
        x0 -= 1.4; x1 += 1.4; y0 -= 1.4; y1 += 1.4
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        cx = (x0 + x1) / 2
        zc = max(float(ground(x, y)) for x, y in ring)
        _bars_fence(m, ring, zc, h=2.2, step=.28, gap=(cx - x0 - 1.1, cx - x0 + 1.1))

    # ---- railing along the Мост на спорта pond where the pavement nearly touches the water
    wat = sf.get("water"); pav = sf.get("pavement")
    if wat is not None and pav is not None:
        g = max((wat.geoms if hasattr(wat, "geoms") else [wat]), key=lambda p: p.area)
        run = []
        for t_i in range(int(g.length * 2)):
            pass
        bnd = g.boundary
        step = 1.2
        n = max(1, int(bnd.length * step))
        for i in range(n + 1):
            q = bnd.interpolate(bnd.length * i / n)
            if not (3715 < q.x < 3800 and 1200 < q.y < 1275): continue
            if shapely.distance(q, pav) > 2.6: 
                if len(run) > 2: _flush_rail(m, run)
                run = []
                continue
            # step half a metre towards the pavement, stand on the pavement
            q2 = nearest_points(pav, q)[1]
            dx, dy = q2.x - q.x, q2.y - q.y
            nl = math.hypot(dx, dy) or 1
            nx2, ny2 = q.x + dx / nl * .7, q.y + dy / nl * .7
            if run and math.dist((nx2, ny2), run[-1]) < .15: continue
            run.append((nx2, ny2))
        if len(run) > 2: _flush_rail(m, run)


def _flush_rail(m, run):
    pts = [run[0]]
    last = run[0]
    for q in run[1:]:
        if math.dist(q, last) > 5:
            if len(pts) > 1: _rail(m, pts)
            pts = [q]
        else: pts.append(q)
        last = q
    if len(pts) > 1: _rail(m, pts)


def place(cell):
    """benches by the pond and the court, kit in the mapped playground"""
    sf = surfaces(cell)
    g = rng(cell, "place")

    # two benches on the Мост на спорта promenade, facing the water
    wat = max((sf["water"].geoms if hasattr(sf["water"], "geoms") else [sf["water"]]), key=lambda p: p.area)
    for t in (.3, .55):
        q = wat.boundary.interpolate(wat.boundary.length * t)
        q2 = nearest_points(sf["pavement"], q)[1]
        x, y = q2.x, q2.y
        if _cls(sf, x, y) not in ("pavement", "path_paved"): continue
        rot = math.degrees(math.atan2(q.y - y, q.x - x))          # sitter looks at the water
        yield "furniture/bench_iron", x, y, float(ground(x, y)) + .13, rot, 1.0

    # bench + bin beside the court gate
    for nm, x, y in (("furniture/bench_iron_flat", 3622, 1334.5), ("furniture/bin_steel", 3626, 1334.8)):
        if _cls(sf, x, y) in ("grass", "yard", "path_unpaved", "pavement"):
            yield nm, x, y, float(ground(x, y)) + .06, 180, 1.0

    # playground kit in the mapped playground at the north-east of the cell
    pg = sf.get("playground")
    if pg is not None:
        g2 = max((pg.geoms if hasattr(pg, "geoms") else [pg]), key=lambda p: p.area)
        cx, cy = g2.representative_point().coords[0]
        z = float(ground(cx, cy)) + .06
        yield "furniture/slide", cx - 3, cy + 1, z, 210 + g.uniform(-8, 8), 1.0
        yield "furniture/swing", cx + 2, cy - 2, z, 30 + g.uniform(-8, 8), 1.0
        yield "furniture/climbing_frame", cx + 6, cy + 3, z, 120 + g.uniform(-8, 8), 1.0
        yield "furniture/bench", cx - 1, cy - 5, z, 20, 1.0
        yield "furniture/bin_steel", cx - 5, cy - 4, z, 0, 1.0