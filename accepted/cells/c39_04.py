"""c39_04 - Iztok south-east: the 8-floor panel blk. 22 with ground-floor shops, the 10-floor
towers (blk. 24, Chekhov 65), the 4-floor co-op blocks 201/202/31/32/35/36, the school at the
west end with its relief on the court facade, and the old 2-3 floor houses along Gagarin /
Chekhov.  Worn paths from every stair door, school-yard paths, clothes lines, one fenced
garden, a barrier at the surface parking.

build(): worn dirt paths (soil, dz 0.10 over yard/grass), school reliefs, clothes lines,
  one small fenced garden, parking barrier.  place(): benches, container, shrubs.
Every manual coordinate is guarded by _ok(): never inside a building, never in a traffic lane.
"""
import math
import shapely
import shapely.ops
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, surfaces, cell_box, rng
from ks import roads as R
from ks.mesh import Mesh

CELL = "c39_04"

PATH_DZ = 0.10          # worn soil paths sit over the yard/grass (0.06) and under pavement (0.13)
PATH_W = 1.25

SF = {}
BLD = None
BOX = None

def _init(cell):
    global SF, BLD, BOX
    SF = surfaces(cell)
    BOX = cell_box(cell)
    parts = [SF[k] for k in ("building",) if SF.get(k) is not None and not SF[k].is_empty]
    BLD = shapely.union_all(parts) if parts else Polygon()


def _ok(x, y, margin=.2):
    """True where nothing of mine may stand: not in a building, not in a traffic lane."""
    if BLD.contains(Point(x, y)):
        return False
    if R.in_lane(x, y, margin):
        return False
    return True


def _entrance_pts(b):
    """World (x, y) of every mapped entrance, shifted 0.5 m out of the wall."""
    pts = []
    ring = b["ring"]
    for e in b.get("entrances", []):
        i = e.get("edge", 0)
        p, q = ring[i], ring[(i + 1) % len(ring)]
        t = e.get("at", 0) / max(1e-6, math.dist(p, q))
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        n = b["edges"][i].get("normal") or (0, 0)
        pts.append((x + n[0] * .5, y + n[1] * .5))
    if not pts:
        e = b.main_edge()
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        n = e.get("normal") or (0, 0)
        pts.append((x + n[0] * .5, y + n[1] * .5))
    return pts


def _worn_path(m, e, t, w=PATH_W):
    line = LineString([e, t]).buffer(w / 2, cap_style=1)
    car = SF.get("carriageway")
    if car is not None and not car.is_empty:
        line = line.difference(car.buffer(0.25))
    line = line.difference(BLD.buffer(0.05)).intersection(BOX)
    if line.is_empty:
        return
    parts = [g for g in (line.geoms if hasattr(line, "geoms") else [line]) if g.area > 1.0]
    for g in parts:
        m.drape("soil", g, PATH_DZ, 2.0, "#b3a184")


def _target(e):
    """Nearest open-space point: courtyard green first, then the pavement side."""
    p = Point(*e)
    for keys in (("yard", "grass", "playground", "pitch"), ("pavement", "path_paved", "parking")):
        g = [SF[k] for k in keys if SF.get(k) is not None and not SF[k].is_empty]
        if not g:
            continue
        u = shapely.union_all(g)
        q = shapely.ops.nearest_points(p, u)[1]
        d = math.dist(e, (q.x, q.y))
        if keys[0] in ("yard", "grass") and d < 45:
            return (q.x, q.y)
        if d < 60:
            return (q.x, q.y)
    return None


def worn_paths(m, bids):
    for bid in bids:
        for e in _entrance_pts(D.by_id[bid]):
            t = _target(e)
            if t:
                _worn_path(m, e, t)


# ---------------------------------------------------------------- courtyard bits
def clothes_line(m, a, b, n_cloth=3, seed="cl"):
    """Two steel poles and a wire with a few muted cloths: the yard staple."""
    if not (_ok(*a) and _ok(*b)):
        return
    za, zb = ground(*a), ground(*b)
    for (x, y), z in ((a, za), (b, zb)):
        m.tube("metal_dark", [(x, y, z), (x, y, z + 2.0)], 0.03, 5, color="#6e6b66")
    r = rng(CELL, seed)
    m.tube("metal_dark", [(a[0], a[1], za + 1.85), (b[0], b[1], zb + 1.85)], 0.012, 4, color="#55524d")
    cols = ["#d8d4cc", "#8fa3b8", "#b8574d", "#e0d8c0", "#7d8fa0"]
    for i in range(n_cloth):
        t = (i + 1) / (n_cloth + 1) + r.uniform(-0.06, 0.06)
        if not (0.12 < t < 0.88):
            continue
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        z = za + (zb - za) * t + 1.85
        w, h = r.uniform(0.7, 1.1), r.uniform(0.8, 1.2)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        dx, dy = math.cos(ang) * w / 2, math.sin(ang) * w / 2
        sag = r.uniform(0.05, 0.15)
        m.quad("fabric", (x - dx, y - dy, z), (x + dx, y + dy, z),
               (x + dx * 0.9, y + dy * 0.9, z - h + sag), (x - dx * 0.9, y - dy * 0.9, z - h + sag),
               color=r.choice(cols))


def yard_fence(m, ring, gate=None, h=0.9, seed="f"):
    """Low wire fence: steel posts every 2.4 m and two thin rails; gate = gap centre."""
    r = rng(CELL, seed)
    pts = list(ring)
    for i in range(len(pts)):
        p, q = pts[i], pts[(i + 1) % len(pts)]
        L = math.dist(p, q)
        if L < 0.4:
            continue
        n = max(1, int(L / 2.4))
        for k in range(n + 1):
            t = k / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            if gate and math.dist((x, y), gate) < 1.1:
                continue
            if not _ok(x, y, .1):
                continue
            m.box("metal_dark", (x, y, ground(x, y) + h / 2), (0.05, 0.05, h), 0, color="#7c7973")
        segs = [(0.0, 1.0)]
        if gate:
            tp = ((gate[0] - p[0]) * (q[0] - p[0]) + (gate[1] - p[1]) * (q[1] - p[1])) / (L * L)
            if 0 < tp < 1:
                segs = [(0.0, max(0.0, tp - 0.9 / L)), (min(1.0, tp + 0.9 / L), 1.0)]
        for u0, u1 in segs:
            if u1 - u0 < 0.05:
                continue
            x0, y0 = p[0] + (q[0] - p[0]) * u0, p[1] + (q[1] - p[1]) * u0
            x1, y1 = p[0] + (q[0] - p[0]) * u1, p[1] + (q[1] - p[1]) * u1
            if not (_ok(x0, y0, .1) and _ok(x1, y1, .1)):
                continue
            for zz in (0.45, h - 0.08):
                m.tube("metal_dark", [(x0, y0, ground(x0, y0) + zz), (x1, y1, ground(x1, y1) + zz)], 0.012, 4, color="#8a8781")


def school_relief(m):
    """The mapped relief (artwork) on the school's court facade: a stone panel on the wall,
    kept 2 cm off the wall so nothing flickers."""
    b = D.by_id["w145818676"]
    for p_ in b.get("pois", []):
        if p_.get("kind") == "tourism=artwork":
            ring = b["ring"]
            e = b["edges"][p_["edge"]]
            a, c = ring[p_["edge"]], ring[(p_["edge"] + 1) % len(ring)]
            t = p_.get("at", 0) / max(1e-6, math.dist(a, c))
            x = a[0] + (c[0] - a[0]) * t
            y = a[1] + (c[1] - a[1]) * t
            nx, ny = e["normal"]
            ang = math.degrees(math.atan2(ny, nx))
            z = float(ground(x, y)) + 2.2
            ox, oy = x + nx * 0.09, y + ny * 0.09
            m.box("stone", (ox, oy, z + 0.5), (0.14, 1.5, 1.0), ang, color="#d9d1c1")
            ox, oy = x + nx * 0.21, y + ny * 0.21
            m.box("stone", (ox, oy, z + 0.5), (0.10, 1.2, 0.7), ang, color="#b0a58f")
            return


def parking_booth(m, x, y, ang):
    """Small booth and a barrier arm at the surface parking; everything guarded."""
    if not _ok(x, y):
        return
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + 1.3), (2.0, 2.0, 2.6), ang, color="#cfc9bd")
    m.box("metal", (x, y, z + 2.66), (2.3, 2.3, 0.12), ang, color="#8f8d88")
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    # window band on the approach side, door on the parking side
    m.box("glass", (x - ca * 1.02, y - sa * 1.02, z + 1.75), (0.06, 1.4, 0.7), ang, color="#4f5e66")
    m.box("wood", (x + ca * 1.02, y + sa * 1.02, z + 1.05), (0.06, 0.8, 2.1), ang, color="#6b675f")
    ax, ay = x + ca * 1.2, y + sa * 1.2
    tip = (ax + ca * 4.0, ay + sa * 4.0)
    if not _ok(*tip):
        return
    m.box("metal_dark", ((ax + tip[0]) / 2, (ay + tip[1]) / 2, z + 1.0), (4.0, 0.12, 0.1), ang, color="#b03a2e")
    m.box("marking", (ax + ca * 1.0, ay + sa * 1.0, z + 1.0), (1.0, 0.14, 0.12), ang, color="#e8e6e0")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 0:
        return
    _init(cell)
    worn_paths(m, [
        "w145818676", "w113522279", "w113522273", "w113522278",
        "w166205447", "w166205442", "w166205381", "w166205337",
        "w166205088", "w166205086", "w113522280", "w1087537374",
        "w113522347", "w215735654", "w215735906",
        "w113522272", "w113522277", "w165709454", "w166205861", "w223940207", "w209210608",
    ])
    # school court and south yard paths
    for a, b in [((6019, -780), (6027, -758)), ((6027, -758), (6031, -746)),
                 ((6006, -792), (6010, -795)), ((6006, -792), (6004, -780))]:
        _worn_path(m, a, b, 1.5)
    school_relief(m)
    # clothes lines between the old houses
    clothes_line(m, (6148, -779), (6156, -779), 3, "cl1")
    clothes_line(m, (6166, -797), (6173, -797), 2, "cl2")
    # one small fenced garden beside the block (perimeter probed clear of building and lane)
    yard_fence(m, [(6125, -678), (6133, -678), (6133, -671), (6125, -671)], gate=(6129, -671), seed="g1")
    # surface parking: booth + barrier over the parking side
    parking_booth(m, 6074.0, -788.0, 180)


def place(cell):
    _init(cell)
    z = lambda x, y: float(ground(x, y))
    r = rng(CELL, "place")
    # benches: school yard, block courtyards, playground edges
    for x, y, rot in [(6005, -750, 90), (6010, -795, 0), (6030, -745, 45), (6085, -772, 90),
                      (6098, -736, 0), (6152, -779, 90)]:
        if not _ok(x, y):
            continue
        yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", x, y, z(x, y) + .13, rot + r.uniform(-6, 6), 1.0
    # container at the block group
    if _ok(6046, -695):
        yield "furniture/container", 6046, -695, z(6046, -695), 90, 1.0
    # shrubs in the fenced garden and by the houses
    for x, y in [(6127, -675), (6130, -674), (6128, -672.5), (6131, -676.5), (6090, -673), (6166, -796), (6170, -796)]:
        if _ok(x, y):
            yield "trees/shrub", x, y, z(x, y), r.uniform(0, 360), r.uniform(.8, 1.2)