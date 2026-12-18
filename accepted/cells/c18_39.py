"""c18_39 - бл. 42 and the industry behind it: slab aprons and a linking walk at the three
staircase entries, gravel working aprons along the warehouses (clamped short of the service
road), a waste collection point in the gap by the small industrial, and a worn footpath from the
east gate of the car park round the roofed structure to the little shed."""
import math
from shapely.geometry import Polygon
from ks import D, ground, rng

PAVE_Z = 0.13
UNPAVE_Z = 0.10
SLAB = ("#d6d2ca", "#c9c5bd", "#bfbab2", "#cfcac2", "#b7b3ab")
GRAVEL = ("#d9d5cd", "#c7c3bb", "#b6b2aa", "#e0dcd4")
SOIL = "#8a7a66"


def _rect(cx, cy, lx, ly, ang=0.0):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return Polygon([(cx + u * c - v * s, cy + u * s + v * c)
                    for u, v in ((-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2))])


def _ent(bid, k=0):
    b = D.by_id[bid]; e = b["entrances"][k]; ring = b["ring"]
    p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
    L = math.dist(p, q) or 1.0; t = min(e["at"], L)
    x, y = p[0] + (q[0] - p[0]) * t / L, p[1] + (q[1] - p[1]) * t / L
    n = b["edges"][e["edge"]]["normal"]
    return (x, y), (n[0], n[1]), math.degrees(math.atan2(n[0], -n[1]))


def _walk(m, r, pts, w=2.0, dz=PAVE_Z):
    for a, b in zip(pts, pts[1:]):
        m.ribbon("paving_slab", [a, b], w, lambda xs, ys: ground(xs, ys) + dz, color=r.choice(SLAB))


def _track(m, r, pts, w, dz=UNPAVE_Z):
    for a, b in zip(pts, pts[1:]):
        m.ribbon("gravel", [a, b], w, lambda xs, ys: ground(xs, ys) + dz, color=r.choice(GRAVEL))


def _strip(m, r, bid, edge, w, mat="gravel", dz=UNPAVE_Z, ext=1.5):
    """Working apron along one wall of a warehouse, w metres out from it.
    The service road runs close to some walls - never lay gravel over the asphalt."""
    b = D.by_id[bid]; ring = b["ring"]; e = b["edges"][edge]
    w = min(w, (e.get("road_dist") or 99.0) - 0.5)
    p, q = ring[edge], ring[(edge + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L; nx, ny = e["normal"]
    p2 = (p[0] - ux * ext + nx * 0.2, p[1] - uy * ext + ny * 0.2)
    q2 = (q[0] + ux * ext + nx * 0.2, q[1] + uy * ext + ny * 0.2)
    m.drape(mat, Polygon([p2, q2, (q2[0] + nx * w, q2[1] + ny * w), (p2[0] + nx * w, p2[1] + ny * w)]), dz, 4.0, r.choice(GRAVEL))


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "a37")

    # ---- бл. 42: aprons at the three staircases, one walk linking them, stub to the service road
    aps = []
    for k in range(3):
        (x, y), n, ang = _ent("w509755362", k)
        cx, cy = x + n[0] * 2.3, y + n[1] * 2.3
        m.drape("paving_slab", _rect(cx, cy, 5.5, 3.4, ang), PAVE_Z, 4.0, r.choice(SLAB))
        aps.append((cx, cy))
    _walk(m, r, [aps[2], aps[1], aps[0]], 2.0)
    _walk(m, r, [aps[0], (1885.5, 6224.0)], 2.0)                       # stub towards the service road

    # ---- warehouses: gravel working aprons on the road-facing walls
    # (widths are clamped to road_dist - 0.5 inside _strip: the service road runs 3-4 m off some walls)
    _strip(m, r, "w295833384", 2, 6.0)          # KASPA, SE wall
    _strip(m, r, "w295833382", 2, 5.0)          # ЕЛ-ЕМ, SE wall
    _strip(m, r, "w295833382", 5, 6.0)          # ЕЛ-ЕМ, north wall
    _strip(m, r, "w166920393", 13, 5.0)         # long shed, north wall

    # ---- waste collection point in the gap west of the small industrial at (1863, 6292):
    # a gravel pad and a row of wheeled dumpsters stood against the wall
    m.drape("gravel", _rect(1857.0, 6292.5, 5.0, 11.0, 15.0), UNPAVE_Z, 4.0, r.choice(GRAVEL))

    # ---- car park: worn footpath from the east gate, round the south side of the
    # roofed structure (x 1841-1860, y 6373-6397), past the little shed to the west
    _track(m, r, [(1879.4, 6384.2), (1868.0, 6379.0), (1862.0, 6370.5), (1846.0, 6369.8),
                  (1828.0, 6370.5), (1816.0, 6373.0), (1809.5, 6378.0)], 2.5)


def place(cell):
    g = ground
    out = [
        # car park lights, bins and a bench (all probed clear of buildings and lanes)
        ("lights/lamp_park", 1822.0, 6355.0, g(1822.0, 6355.0) + 0.06, 0.0, 1.0),
        ("lights/lamp_park", 1801.0, 6364.0, g(1801.0, 6364.0) + 0.06, 0.0, 1.0),
        ("lights/lamp_park", 1832.0, 6383.0, g(1832.0, 6383.0) + 0.06, 0.0, 1.0),
        ("lights/lamp_park", 1862.0, 6402.0, g(1862.0, 6402.0) + 0.06, 180.0, 1.0),
        ("furniture/bin_steel", 1830.0, 6332.0, g(1830.0, 6332.0) + 0.06, 0.0, 1.0),
        ("furniture/bench", 1816.5, 6375.5, g(1816.5, 6375.5) + 0.06, 200.0, 1.0),
        ("furniture/bin_steel", 1838.0, 6386.5, g(1838.0, 6386.5) + 0.06, 0.0, 1.0),
        # бл. 42 walk
        ("furniture/bin_steel", 1867.5, 6231.5, g(1867.5, 6231.5) + 0.06, 0.0, 1.0),
        # waste point west of the small industrial at (1863, 6292): row of dumpsters
        ("furniture/container", 1856.3, 6288.6, g(1856.3, 6288.6) + 0.10, 15.0, 1.0),
        ("furniture/container", 1857.0, 6291.4, g(1857.0, 6291.4) + 0.10, 12.0, 1.0),
        ("furniture/container_green", 1857.7, 6294.2, g(1857.7, 6294.2) + 0.10, 18.0, 1.0),
        ("furniture/container", 1858.0, 6296.6, g(1858.0, 6296.6) + 0.10, 14.0, 1.0),
    ]
    return out