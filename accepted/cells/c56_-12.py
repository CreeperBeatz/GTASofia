"""c56_-12: the OMV forecourt on Tsarigradsko shose - the mapped canopy gets its
brand band and lettering from here, plus the fenced construction plot on the
north edge, the blank billboard on the grass verge west of it, and the gravel
track that reaches the 1955 house.

Colours stay muted; the only saturated paint is the brand band on the fascia.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R
from signs import sign_uv

# ---- the forecourt ------------------------------------------------------------
CANO = "w673737240"              # mapped fuel canopy: the utility carport draws
                                 # deck, posts and edge beam; we only brand it
BAND_OFF = 0.40                  # brand band face, 2 cm clear of the edge beam
BAND_H = 0.60                    # band height over the mapped edge beam
_SIGN_W = 4.0                    # OMV lettering panel width
_FENCE_H = 2.0                     # construction fence height

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_BILL = (9424.0, -3857.0)          # billboard point, on grass

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "parking": 0.0, "bare": 0.0}


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, p): return k
    for k, g in sf.items():
        if k in _BLOCK or g is None: continue
        if shapely.covers(g, p): return k
    return None


def _ok(sf, x, y):
    c = _cls(sf, x, y)
    return c is not None and c not in _BLOCK and not R.in_lane(x, y, .25)


def _z(sf, x, y):
    return float(ground(x, y)) + _DZ.get(_cls(sf, x, y), 0.0)


def _off(x, y, a, u, v):
    """point offset u along angle a and v perpendicular"""
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return x + ca * u - sa * v, y + sa * u + ca * v


def _construction_rings(cell):
    out = []
    for a in D.in_cell("areas", cell):
        if a["kind"] == "landuse=construction": out.append(a["ring"])
    return out


def _ln_dir(ln, t):
    """direction (radians) of the segment of ln that contains arc-length t"""
    cs = ln.coords
    acc = 0.0
    for i in range(len(cs) - 1):
        x0, y0 = cs[i]; x1, y1 = cs[i + 1]
        seg = math.hypot(x1 - x0, y1 - y0)
        if acc + seg >= t - 1e-9 and seg > 0:
            return math.atan2(y1 - y0, x1 - x0)
        acc += seg
    return math.atan2(cs[-1][1] - cs[-2][1], cs[-1][0] - cs[-2][0]) if len(cs) > 1 else 0.0


def _fence(m, ring, box, lod, color="#7f8a92", post="#5a5f62"):
    """corrugated construction fence: panels every ~2.5 m on posts, clipped to the cell"""
    g = Polygon(ring).intersection(box)
    for ln in getattr(g.boundary, "geoms", [g.boundary]):
        if ln.geom_type != "LineString" or ln.length < 1.5: continue
        n = max(1, int(round(ln.length / 2.5)))
        for i in range(n):
            t0, t1 = ln.length * i / n, ln.length * (i + 1) / n
            ang = _ln_dir(ln, (t0 + t1) / 2)
            p = ln.interpolate((t0 + t1) / 2)
            z = float(ground(p.x, p.y))
            m.box("metal", (p.x, p.y, z + _FENCE_H / 2), (ln.length / n - 0.08, 0.05, _FENCE_H),
                  rot=math.degrees(ang), color=color)
            if lod == 0:
                q = ln.interpolate(ln.length * i / n)
                m.tube("metal_dark", [(q.x, q.y, float(ground(q.x, q.y))),
                                      (q.x, q.y, float(ground(q.x, q.y)) + _FENCE_H + 0.05)],
                       0.035, 4, post)


def _canopy_band(m, uv):
    """The OMV brand band round the mapped fuel canopy: a red fascia all round
    the edge beam the carport building draws, with the lettering on the two
    longest sides. Stands 2 cm clear of the beam; z tied to the mapped deck."""
    bm = D.by_id.get(CANO)
    if bm is None: return
    ring = bm["ring"]
    z1 = bm["ground_max"] + bm["height"] - 0.12
    z0 = z1 - BAND_H
    edges = []
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 0.5: continue
        ux, uy = dx / L, dy / L
        nx, ny = uy, -ux                            # outward for a ccw ring
        edges.append(((p[0] + nx * BAND_OFF, p[1] + ny * BAND_OFF),
                      (q[0] + nx * BAND_OFF, q[1] + ny * BAND_OFF),
                      ux, uy, nx, ny, L))
    for a, b, ux, uy, nx, ny, L in edges:
        m.quad("sign", (a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1),
               (a[0], a[1], z1), color="#b8402e")
    for a, b, ux, uy, nx, ny, L in sorted(edges, key=lambda e: -e[6])[:2]:
        w = min(L - 0.6, _SIGN_W)
        if w < 1.0: continue
        cx, cy = (a[0] + b[0]) / 2 + nx * 0.02, (a[1] + b[1]) / 2 + ny * 0.02
        za, zb = z0 + 0.06, z1 - 0.06
        p0 = (cx - ux * w / 2, cy - uy * w / 2)
        p1 = (cx + ux * w / 2, cy + uy * w / 2)
        m.quad("sign", (p0[0], p0[1], za), (p1[0], p1[1], za), (p1[0], p1[1], zb),
               (p0[0], p0[1], zb), uv=uv)


def build(cell, m, lod):
    sf = surfaces(cell)
    # ---- OMV brand band round the mapped fuel canopy (deck/posts are the building)
    _canopy_band(m, sign_uv("OMV"))
    # ---- construction fence on the north edge
    for ring in _construction_rings(cell):
        _fence(m, ring, sbox(9400, -4000, 9600, -3800), lod)
    # ---- billboard: blank faded panel on two posts, turned to the highway
    bx, by = _BILL
    bz = float(ground(bx, by))
    near, _ = _road_face(bx, by)
    rot = math.degrees(math.atan2(near[1] - by, near[0] - bx))
    m.box("metal", (bx, by, bz + 4.0), (0.16, 6.0, 2.6), rot=rot, color="#c9c4bb")
    for v in (-2.0, 2.0):
        px, py = _off(bx, by, rot, 0, v)
        m.tube("metal_dark", [(px, py, bz), (px, py, bz + 3.0)], 0.12, 6, "#6b7075")
    if lod > 0: return
    # ---- gravel track from the unclassified road to the 1955 house
    house = D.by_id.get("m2951716110")
    uncl = [LineString(r["pts"]) for r in D.in_cell("roads", cell)
            if r["kind"] == "unclassified" and len(r["pts"]) > 1]
    if house is not None and uncl:
        hp = Polygon(house["ring"])
        edge = hp.exterior
        door = nearest_points(Point(9509.0, -3892.0), edge)[1]
        start = min((nearest_points(Point(9509.0, -3892.0), g)[1] for g in uncl),
                    key=lambda q: math.dist((q.x, q.y), (door.x, door.y)))
        ln = LineString([(start.x, start.y), ((start.x + door.x) / 2, (start.y + door.y) / 2 - 1.0),
                         (door.x, door.y)])
        buf = ln.buffer(0.9)
        for k in ("grass", "yard", "parking", "bare", "path_unpaved"):
            g = sf.get(k)
            if g is None: continue
            cut = buf.intersection(g)
            if cut.is_empty or cut.area < 2: continue
            m.drape("gravel", cut, _DZ.get(k, 0.0) + .02, 2.0)


def _road_face(x, y):
    """nearest point of the nearest trunk / primary road line"""
    best, bd = (x + 1, y), 1e18
    for r in D.in_cell("roads", "c56_-12"):
        if r["kind"] not in ("trunk", "primary", "primary_link") or len(r["pts"]) < 2: continue
        g = LineString(r["pts"])
        q = nearest_points(Point(x, y), g)[1]
        d = (q.x - x) ** 2 + (q.y - y) ** 2
        if d < bd: bd, best = d, (q.x, q.y)
    return best, bd


def place(cell):
    sf = surfaces(cell)
    r = rng("c56_-12", "cell")
    # one bench a couple of metres from the Korabchetо sign, facing the highway
    stop = (9570.7, -3945.8)
    x, y = 9573.6, -3948.6
    if _ok(sf, x, y):
        near, _ = _road_face(x, y)
        rot = math.degrees(math.atan2(near[1] - y, near[0] - x)) + 180.0
        yield "furniture/bench", x, y, _z(sf, x, y), rot + r.uniform(-5, 5), 1.0