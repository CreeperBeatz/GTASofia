"""c25_13 Lozenets north: the little square by пл. Патриарх Евтимий, the courtyard garden
between the blocks on Любен Каравелов, the tree grove at the south end, two billboards,
ticket machines by the underpass stairs and cafe terraces the data names.

Nothing here touches traffic lanes; heights come from ground(x, y) + the surface class."""
import math
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ helpers
SF = {}
def _sf(cell):
    if not SF:
        SF.update(surfaces(cell))
    return SF
def cls_at(cell, x, y):
    """surface class under a point, or 'terrain'"""
    for k in ("pavement", "path_paved", "carriageway", "tram_bed", "grass", "yard", "steps", "parking"):
        g = _sf(cell).get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return "terrain"
def z_at(cell, x, y, on_pave=.13, on_grass=.06):
    k = cls_at(cell, x, y)
    dz = on_pave if k in ("pavement", "path_paved", "steps") else on_grass if k in ("grass", "yard") else 0.0
    return float(ground(x, y)) + dz
def free(cell, x, y, gap=.5):
    """not inside a building, not in a traffic lane"""
    if _sf(cell).get("building") and not _sf(cell)["building"].is_empty:
        if _sf(cell)["building"].covers(Point(x, y)): return False
    return not R.in_lane(x, y, gap)

TRIM = "#c9c2b2"        # pale concrete edge

def _path(m, cell, pts, w, mat="paving", color=None, clip=None, dz=.14):
    """a worn slab / gravel path that follows the terrain. dz .14: above the worn
    grass_dry patches areas.py lays over the lawn (+.09 .. +.115), like PAVE_Z."""
    line = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    if clip is not None: line = line.intersection(clip)
    if line.is_empty: return
    for g in (line.geoms if line.geom_type.startswith("Multi") else [line]):
        if g.geom_type != "Polygon" or g.area < .5: continue
        m.drape(mat, g, dz, 3, color)

def _disc(m, x, y, r, mat, z, color=None, n=18):
    ring = [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    m.polygon(mat, ring, z, color=color)

_LANE = None
def _lane():
    """the drivable lanes round the square, a hand wider than the checker's lane"""
    global _LANE
    if _LANE is None:
        parts = [R.line(r).buffer(r["width"] / 2 + .25, cap_style=2) for r in R.drivable()
                 if not r.get("tunnel") and not r.get("bridge")
                 and R.line(r).intersects(sbox(3255, 1150, 3320, 1205))]
        _LANE = shapely.union_all(parts) if parts else sbox(1e7, 1e7, 1e7 + 1, 1e7 + 1)
    return _LANE

def _dpath(m, pts, w, mat="paving_slab", color="#c8c4ba", clip=None, dz=.15):
    """a slab path that follows the terrain, like paths.py lays the pavements"""
    line = LineString(pts).buffer(w / 2, cap_style=1, join_style=1)
    if clip is not None: line = line.intersection(clip)
    if line.is_empty: return
    for g in (line.geoms if line.geom_type.startswith("Multi") else [line]):
        if g.geom_type != "Polygon" or g.area < .5: continue
        m.drape(mat, g, dz, 3, color)

def _ring(x, y, rx, ry, n):
    return [(x + rx * math.cos(2 * math.pi * k / n), y + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]

# ================================================================== build
def build(cell, m, lod):
    if lod > 1: return
    sf = _sf(cell)
    grass = sf.get("grass")
    step = 3.0 if lod == 0 else 9.0

    # ---- the square by пл. Патриарх Евтимий: paved circle round the monument,
    #      two paths out to the metro and the tram stop, two round flower beds.
    #      The boulevard curves round the south-west of the square: paving stays
    #      off the lane, and drapes the terrain like the shared pavements do.
    mx, my = 3285.4, 1191.9                                  # Св. Патриарх Евтимий memorial
    off = sbox(mx - 25, my - 25, mx + 25, my + 25).difference(_lane())
    disc = lambda x, y, r, n: Polygon(_ring(x, y, r, r, n))
    if lod == 0:
        m.drape("paving_slab", disc(mx, my, 5.6, 24).intersection(off), .15, 3, "#c8c4ba")
        m.drape("paving_slab", disc(mx, my, 2.2, 24).intersection(off), .17, 3, "#b9b2a2")
    else:
        m.drape("flat", disc(mx, my, 5.6, 12).intersection(off), .15, 3, "#c6bfae")
    # path west to the metro entrance (stops short of the stair landings), east
    # to the tram platform (clipped off the ballast)
    _dpath(m, [(3263.6, 1193.7), (mx - 4.5, my)], 2.2, clip=off)
    tram = sf.get("tram_bed")
    east = off if tram is None or tram.is_empty else off.difference(tram)
    _dpath(m, [(mx + 4.5, my), (3295.0, 1194.4)], 2.2, clip=east)
    # flower beds either side of the monument (lod 0 only: curbs + soil)
    if lod == 0:
        for bx, by in ((3281.6, 1195.2), (3289.4, 1194.6)):
            zb = float(ground(bx, by)) + .15
            m.prism("concrete", _ring(bx, by, 1.5, 1.15, 16), zb, zb + .14, top=False, color=TRIM)
            m.polygon("soil", _ring(bx, by, 1.38, 1.03, 16), zb + .10)
        # low hedges by the west walk, framing the bench group
        for hx in (3274.6, 3279.8):
            m.box("hedge", (hx, 1190.6, float(ground(hx, 1190.6)) + .35), (1.6, .5, .6), color="#5d7a4a")

    # ---- courtyard garden between the blocks (grass 3272-3340, 1084-1127)
    court = None
    if grass is not None and not grass.is_empty:
        probe = sbox(3271, 1083, 3341, 1128)
        parts = [g for g in (grass.geoms if grass.geom_type == "MultiPolygon" else [grass])
                 if g.intersection(probe).area > 300]
        if parts:
            court = shapely.union_all(parts)
            # main walk: from the two north-west entrances across to the south-east corner
            _path(m, cell, [(3277.6, 1122.8), (3288, 1114), (3302, 1107), (3318, 1101), (3332, 1097)],
                  2.0, clip=court)
            # spur north to the gap by w166213397 / w299748436
            _path(m, cell, [(3302, 1107), (3309, 1116), (3316, 1124)], 1.6, clip=court)
            # and one to the east gate by w299748438
            _path(m, cell, [(3318, 1101), (3330, 1108), (3338, 1114)], 1.6, clip=court)
            if lod == 0:
                # a worn shortcut across the grass, nobody plans it
                _path(m, cell, [(3283, 1119), (3295, 1112), (3308, 1108)], 1.1,
                      mat="gravel", color="#a89f8d", clip=court)

    # ---- the grove at the south end: an L of grass between four blocks. Two
    #      footpaths along its arms, clipped to the grass so they never cross a block.
    grove = None
    if grass is not None and not grass.is_empty:
        gzone = sbox(3292, 998, 3400, 1056)
        gp = [g for g in (grass.geoms if grass.geom_type == "MultiPolygon" else [grass])
              if g.intersection(gzone).area > 50]
        if gp: grove = shapely.union_all(gp)
    if grove is not None:
        _path(m, cell, [(3308, 1009), (3322, 1013), (3340, 1012), (3355, 1009)],
              1.6, mat="gravel", color="#a89f8d", clip=grove)
        _path(m, cell, [(3322, 1037), (3342, 1039), (3362, 1040), (3380, 1043)],
              1.6, mat="gravel", color="#a89f8d", clip=grove)
    # ---- small path stubs in the two west green pockets
    _path(m, cell, [(3204, 1155), (3214, 1153), (3224, 1150)], 1.2, mat="gravel",
          color="#a89f8d")

    if lod == 0:
        _billboard(m, 3299.6, 1146.3, 218)
        _billboard(m, 3273.6, 1152.1, 202)
        _terrace(m, cell, "w299748431", 3, 12.0, n=3)          # Какаду, front on Васил Левски
        _terrace(m, cell, "w299916765", 0, 8.53, n=2)           # Quick coffee and more
        _machines(m, cell)

# ================================================================== pieces
def _billboard(m, x, y, rot):
    """two-post billboard: steel frame, three pasted ad panels (plain colour fields)"""
    z = float(ground(x, y))
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    def pt(u, w, zz): return (x + u * ca - w * sa, y + u * sa + w * ca, z + zz)
    for u in (-1.5, 1.5):
        m.tube("metal", [pt(u, 0, 0), pt(u, 0, 2.9)], .09, 6, "#7d8286")
    W, H, Z0 = 4.3, 2.5, 2.8
    m.box("metal_dark", pt(0, .06, Z0 + H / 2), (W + .16, .10, H + .16), math.degrees(a), "#4a4d50")
    cols = ["#d9d3c3", "#7e93a1", "#ad6a54"]
    for k in range(3):
        u0 = -W / 2 + k * W / 3 + .05
        m.quad("sign", pt(u0, -.062, Z0 + .08), pt(u0 + W / 3 - .1, -.062, Z0 + .08),
               pt(u0 + W / 3 - .1, -.062, Z0 + H - .08), pt(u0, -.062, Z0 + H - .08),
               color=cols[k] if k != 0 else "#d9d3c3")
        # a light band across the middle panel field, abstract, no logos
        if k != 1:
            m.quad("flat", pt(u0, -.065, Z0 + H * .45), pt(u0 + W / 3 - .1, -.065, Z0 + H * .45),
                   pt(u0 + W / 3 - .1, -.065, Z0 + H * .62), pt(u0, -.065, Z0 + H * .62),
                   color="#efe9da" if k == 0 else "#c9c2b0")

def _terrace(m, cell, bid, edge_i, at, n=3):
    """cafe terrace named by the data: bistro tables and chairs beside the facade.
    The spot slides along the edge and steps outwards until every table clears
    the lanes, the buildings and the bare lawn."""
    b = D.by_id[bid]
    p, q = b.ring[edge_i], b.ring[(edge_i + 1) % len(b.ring)]
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    if L < 1: return
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, ny = dy, -dx                                        # outward normal (ring ccw)
    r = rng(bid, "terrace")
    jit = [r.uniform(-.2, .2) for _ in range(n)]
    spots = [(cx, cy) for a0 in (at, at - 1.5, at + 1.5, at - 3, at + 3, at - 4.5, at + 4.5)
             if 0.8 < a0 < L - 0.8
             for off in (2.0, 2.5, 3.0)
             for cx, cy in ((p[0] + dx * a0 + nx * off, p[1] + dy * a0 + ny * off),)]
    for cx, cy in spots:
        if cls_at(cell, cx, cy) not in ("pavement", "path_paved", "yard"): continue
        tabs = [(cx + dx * (k - (n - 1) / 2) * 1.5 + jit[k],
                 cy + dy * (k - (n - 1) / 2) * 1.5 + jit[k]) for k in range(n)]
        if any(R.in_lane(tx, ty, 1.3) or not free(cell, tx, ty, .3) for tx, ty in tabs): continue
        z = float(ground(cx, cy)) + .13
        for (tx, ty), k in zip(tabs, range(n)):
            _bistro(m, tx, ty, z, r.uniform(0, 360))
        return

def _bistro(m, x, y, z, rot):
    a = math.radians(rot)
    _disc(m, x, y, .37, "wood", z + .74, color="#8a6a42", n=10)
    m.tube("metal_dark", [(x, y, z), (x, y, z + .74)], .035, 6, "#3e4245")
    _disc(m, x, y, .22, "metal_dark", z + .015, color="#3e4245", n=8)
    for k in range(3):                                      # chairs around the table
        ca = a + 2 * math.pi * k / 3 + .4
        px, py = x + .75 * math.cos(ca), y + .75 * math.sin(ca)
        m.box("plastic", (px, py, z + .23), (.36, .36, .05), math.degrees(ca), "#5c6a70")
        for sx, sy in ((-.15, -.15), (.15, -.15), (-.15, .15), (.15, .15)):
            m.tube("metal", [(px + sx, py + sy, z), (px + sx, py + sy, z + .22)], .014, 4, "#4a4e52")
        bx, by = px + .17 * math.cos(ca), py + .17 * math.sin(ca)
        m.box("plastic", (bx, by, z + .48), (.36, .04, .42), math.degrees(ca), "#5c6a70")

def _machines(m, cell):
    """public-transport ticket machines by the underpass stairs (west of the square)"""
    for x, y, rot in ((3227.2, 1181.3, 250), (3228.8, 1190.3, 250)):
        if not free(cell, x, y, .3): continue
        z = float(ground(x, y)) + .13
        a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
        m.box("concrete", (x, y, z + .05), (.8, .55, .1), math.degrees(a), "#a5a094")
        m.box("metal", (x, y, z + .95), (.66, .42, 1.7), math.degrees(a), "#5d7060")   # faded green cabinet
        # screen + ticket slot facing the stairs
        sx, sy = x - .215 * ca, y - .215 * sa
        m.quad("flat", (sx - .18 * sa, sy + .18 * ca, z + 1.55), (sx + .18 * sa, sy - .18 * ca, z + 1.55),
               (sx + .18 * sa, sy - .18 * ca, z + 1.25), (sx - .18 * sa, sy + .18 * ca, z + 1.25), color="#2c3136")
        m.quad("flat", (sx - .12 * sa, sy + .12 * ca, z + 1.05), (sx + .12 * sa, sy - .12 * ca, z + 1.05),
               (sx + .12 * sa, sy - .12 * ca, z + .99), (sx - .12 * sa, sy + .12 * ca, z + .99), color="#1e2226")

# ================================================================== place
def place(cell):
    z = lambda x, y: z_at(cell, x, y)
    # courtyard garden: benches by the big trees, bin where the walks meet
    yield "furniture/bench", 3304.5, 1103.0, z(3304.5, 1103.0), 20, 1.0
    yield "furniture/bench", 3321.0, 1105.5, z(3321.0, 1105.5), 350, 1.0
    yield "furniture/bin_steel", 3300.5, 1108.6, z(3300.5, 1108.6), 0, 1.0
    # the grove: two benches by the footpaths, a bin where the arms meet
    yield "furniture/bench", 3334.0, 1014.6, z(3334.0, 1014.6), 265, 1.0
    yield "furniture/bench", 3352.0, 1038.4, z(3352.0, 1038.4), 190, 1.0
    yield "furniture/bin_steel", 3343.0, 1010.0, z(3343.0, 1010.0), 0, 1.0
    # west pocket and the north-east strip
    yield "furniture/bench", 3213.0, 1153.6, z(3213.0, 1153.6), 80, 1.0
    yield "furniture/bench", 3389.5, 1150.0, z(3389.5, 1150.0), 185, 1.0
    yield "furniture/bench", 3388.5, 1177.0, z(3388.5, 1177.0), 175, 1.0
    yield "furniture/bin_steel", 3390.5, 1163.0, z(3390.5, 1163.0), 0, 1.0
    # the square: two more benches facing the monument, shrubs in the flower beds
    zsqb = float(ground(3285.4, 1191.9)) + .15               # top of the paved circle
    yield "furniture/bench", 3282.8, 1189.4, zsqb, 44, 1.0
    yield "furniture/bench", 3289.6, 1189.6, zsqb, 151, 1.0
    r = rng("c25_13", "beds")
    for bx, by in ((3281.6, 1195.2), (3289.4, 1194.6)):
        for k in range(5):
            a = 2 * math.pi * k / 5 + r.uniform(-.3, .3)
            rr = r.uniform(.3, .8)
            yield "trees/shrub", bx + rr * math.cos(a), by + rr * math.sin(a), \
                float(ground(bx, by)) + .24, r.uniform(0, 360), r.uniform(.35, .55)