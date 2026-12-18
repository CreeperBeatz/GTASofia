"""c-2_32 — the south end of Lyulin 9: diagonal slabs 817П/818, the renovated corner block,
the retail by Търново, and the big empty middle: the bunker's gravel yard (Скривалище),
the sports hall going up behind a site fence, and the desire lines between all of it.

What the map leaves empty here, the residents fill: worn gravel paths from every stairwell
to the footway, a wire-mesh construction fence around the new hall, clothes lines in the
sheltered gap between the slabs, benches and bins at the path junctions.
"""
import math
import numpy as np
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as RO


def _path(m, pts, w=2.0, mat="gravel", dz=.075, tint="#d9d4c8", step=4):
    g = shapely.LineString(pts).buffer(w / 2, cap_style=2, join_style=2)
    m.drape(mat, g, dz, step, tint)


def _clothes(m, p, q, r):
    x0, y0 = p; x1, y1 = q
    z0 = ground(x0, y0); z1 = ground(x1, y1)
    H = 2.2
    m.tube("metal", [(x0, y0, z0), (x0, y0, z0 + H)], .035, 6, "#7b7873")
    m.tube("metal", [(x1, y1, z0), (x1, y1, z1 + H)], .035, 6, "#7b7873")
    f = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + H - .3 * math.sin(math.pi * t))
    m.tube("metal_dark", [f(t) for t in np.linspace(0, 1, 9)], .007, 4, "#4b4843")
    COL = ["#c9c2b4", "#8fa0ac", "#b4574a", "#d8d2c2", "#6f7f88", "#a8b08c"]
    for t in [r.uniform(.12, .82) for _ in range(4)]:
        t2 = min(1., t + .09)
        a = np.array(f(t)); b = np.array(f(t2))
        h = r.uniform(.7, 1.1)
        m.quad("fabric", tuple(a), tuple(b), tuple(b - [0, 0, h]), tuple(a - [0, 0, h]), r.choice(COL))


def _fence(m, poly, lod):
    """See-through site fence: steel posts, four horizontal wires and thin verticals.
    lod0 = full mesh, lod1 = posts + top wire only."""
    ext = poly.exterior
    fine = ext.interpolate(np.linspace(0, ext.length, max(24, int(ext.length / .65)), endpoint=False))
    coarse = ext.interpolate(np.linspace(0, ext.length, max(8, int(ext.length / 2.6)), endpoint=False))
    nodes = fine if lod == 0 else coarse
    gz = [ground(p.x, p.y) for p in nodes]
    # posts
    step = 1 if lod == 0 else 1
    for i in range(0, len(nodes), 4 if lod == 0 else 1):
        p = nodes[i]; z = gz[i]
        m.tube("metal", [(p.x, p.y, z), (p.x, p.y, z + 2.2)], .045, 6, "#716d66")
    # horizontal wires
    hs = (.35, .95, 1.55, 2.05) if lod == 0 else (2.05,)
    for h in hs:
        pts = [(p.x, p.y, z + h) for p, z in zip(nodes, gz)]
        pts.append(pts[0])
        m.tube("metal_dark", pts, .012, 4, "#55524d")
    if lod == 0:
        # verticals of the mesh
        for p, z in zip(nodes, gz):
            m.tube("metal_dark", [(p.x, p.y, z + .12), (p.x, p.y, z + 2.12)], .008, 4, "#55524d")


def build(cell, m, lod):
    r = rng(cell, "details")
    if lod > 1:
        return
    step = 4 if lod == 0 else 8
    # desire lines (all verified clear of carriageways and buildings):
    # playground <-> 817 along the slab's south face
    _path(m, [(-2190, 4813), (-2178, 4806), (-2166, 4800)], step=step)
    # 817П stairwell -> gap between the slabs -> 818 end
    _path(m, [(-2058, 4859), (-2049, 4867), (-2044, 4874)], step=step)
    # renovated block -> retail -> the paved footway by Търново
    _path(m, [(-2046, 4897), (-2053, 4905), (-2061, 4913)], step=step)
    # school yard -> toward the hall
    _path(m, [(-2168, 4942), (-2156, 4938), (-2144, 4936)], step=step)
    # house by Търново -> the road's north footway
    _path(m, [(-2052, 4948), (-2054, 4938), (-2055, 4930)], step=step)
    # the bunker's yard: gravel apron all round the shelter works
    bunk = shapely.Polygon(D.by_id["w312085744"]["ring"])
    m.drape("gravel", bunk.buffer(6), .075, step, "#d3cec2")
    # the sports hall under construction, fenced
    hall = shapely.Polygon(D.by_id["w1284715044"]["ring"])
    _fence(m, hall.buffer(1.6), lod)
    if lod == 0:
        _clothes(m, (-2050, 4862), (-2042, 4866), r)   # gap court, sheltered by 818
        _clothes(m, (-2130, 4856), (-2120, 4860), r)   # bunker yard, out of the wind


def place(cell):
    sf = surfaces(cell)
    pav = shapely.union_all([sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None and not sf[k].is_empty]) if any(sf.get(k) is not None for k in ("pavement", "path_paved")) else shapely.Polygon()
    shapely.prepare(pav)

    def z(x, y):
        return ground(x, y) + (.13 if pav.contains(shapely.Point(x, y)) else .06)

    out = [
        ("furniture/bench", -2169, 4801, 115),
        ("furniture/bench", -2042, 4869, 70),
        ("furniture/bench", -2065, 4917, 20),
        ("furniture/bench", -2160, 4940, 45), ("furniture/bench", -2150, 4937, 30),
        ("furniture/bin_steel", -2183, 4809, 0), ("furniture/bin_steel", -2049, 4899, 0),
        ("furniture/bin_steel", -2067, 4914, 0), ("furniture/bin_steel", -2146, 4937, 0),
        ("furniture/bike_rack", -2166, 4941, 90), ("furniture/bike_rack", -2070, 4913, 0),
        ("furniture/container", -2118, 4848, 35),
    ]
    for n, x, y, rot in out:
        yield n, x, y, z(x, y), rot, 1.0