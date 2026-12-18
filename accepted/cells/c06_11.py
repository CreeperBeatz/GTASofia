"""c06_11: the depot village on the Kosteneets slope.

The map has the big boxes (Домостроителен комбинат, warehouses, garage rows); what the
generic modules leave empty is the worn ground between them: dirt paths people actually
take between garages and thecombine's doors, a transformer hut (ТП) by the garage row,
waste containers by the sheds. No lawns here: soil and gravel.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, Wall, ground, rng, surfaces
from ks import roads as R

PATH_DZ = .095          # above the terrain's building apron (.08) and yard patches
FURN_DZ = .10
HUT = dict(l=2.6, w=1.9, h=2.5)          # transformer hut footprint / height, m

# worn paths people actually take (metres): garage row <-> combine <-> road
PATHS = [
    # spine along the garage row, m31 -> m100 -> up to m24
    ((-482, 666), (-488, 685), (-480, 705), (-468, 718), (-461, 726)),
    # spur to the old foreman's house
    ((-469, 668), (-478, 672), (-486, 676)),
    # combine's east doors out to the service road and the garages
    ((-466, 700), (-476, 712), (-488, 720)),
    ((-455, 745), (-448, 736), (-440, 728), (-434, 719)),
    # from the sheds by addr. 14 down to the road
    ((-590, 626), (-580, 632), (-570, 640), (-560, 646)),
]
PATH_W = (2.6, 3.2)

# transformer huts: (x, y, facing deg) - pushed out of lanes at runtime
HUTS = [(-474, 694, 230), (-532, 664, 10)]


def _free(sf, g):
    """Clip a strip to the open yard ground: inside industrial/yard, off the buildings and roads."""
    keep = None
    for k in ("industrial", "yard"):
        if sf.get(k) is not None and not sf[k].is_empty:
            keep = sf[k] if keep is None else keep.union(sf[k])
    if keep is None:
        return None
    for k in ("building", "carriageway", "cut", "water", "tram_bed", "pavement", "path_paved",
              "path_unpaved", "steps", "cycleway", "parking"):
        g2 = sf.get(k)
        if g2 is not None and not g2.is_empty:
            keep = keep.difference(g2)
    r = g.intersection(keep)
    return r if (not r.is_empty and r.area > 2) else None


def build(cell, m, lod):
    sf = surfaces(cell)
    if lod == 1:                       # far away: only the ground tells the story
        for pts, wdt in zip(PATHS, [w for _, w in zip(PATHS, [3] * len(PATHS))]):
            g = LineString(pts).buffer(wdt / 2, cap_style=2)
            r = _free(sf, g)
            if r is not None:
                m.drape("soil", r, PATH_DZ, 4.0)
        return
    for (pts, wdt) in zip(PATHS, PATH_W):
        g = LineString(pts).buffer(wdt / 2, cap_style=2)
        r = _free(sf, g)
        if r is None:
            continue
        m.drape("gravel", r, PATH_DZ, 2.0)
        # a darker wheel-rut line down the middle of the longer paths
        mid = _free(sf, LineString(pts).buffer(.55, cap_style=2))
        if mid is not None:
            m.drape("gravel", mid, PATH_DZ + .015, 2.0, "#c9c4b8")
    for x, y, face in HUTS:
        _hut(m, x, y, face, lod)


def _hut(m, x, y, face, lod):
    """Transformer station (ТП): plastered kiosk, louvred steel door, warning sign, gravel pad."""
    lx, ly, h = HUT["l"], HUT["w"], HUT["h"]
    a = math.radians(face)
    ca, sa = math.cos(a), math.sin(a)
    z = ground(x, y)
    p = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    ring = [p(-lx / 2, -ly / 2), p(lx / 2, -ly / 2), p(lx / 2, ly / 2), p(-lx / 2, ly / 2)]
    m.drape("gravel", sbox(x - 2.2, y - 2.2, x + 2.2, y + 2.2), .04, 2.0)
    m.prism("plaster", ring, z, z + h, [], color="#c6c4b6", top_mat="flat", top_color="#8b8a86")
    # parapet lip and a vent grille high on the door wall
    m.prism("concrete", [p(-lx / 2 - .06, -ly / 2 - .06), p(lx / 2 + .06, -ly / 2 - .06),
                         p(lx / 2 + .06, ly / 2 + .06), p(-lx / 2 - .06, ly / 2 + .06)],
            z + h, z + h + .18, [[p(-lx / 2, -ly / 2), p(lx / 2, -ly / 2), p(lx / 2, ly / 2), p(-lx / 2, ly / 2)]],
            top_mat="flat", top_color="#8b8a86", color="#9b978d")
    w = Wall(p(-.85, -ly / 2), p(.85, -ly / 2), z, z + h)     # front wall (local -y)
    m.panel("metal", w, .12, .05, 1.6, 2.1, -.05, "#66716d")
    n = 7
    for i in range(n):                                          # louvre slats
        m.block("metal_dark", w, .2, .2 + i * .26, 1.5, .12, -.07, .02, "#4a534f" if i % 2 else "#5b6460")
    m.block("metal_dark", w, lx / 2 - .95, 1.0, .12, .05, -.07, .02, "#33383a")
    m.panel("metal_dark", w, .55, h - .55, 1.4, .3, .02, "#45433d")     # high vent
    # yellow warning triangle
    s = .38
    m.tri("sign", [w.at(.95, 1.35, .03), w.at(.95 + s, 1.35, .03), w.at(.95 + s / 2, 1.35 + s * .9, .03)],
          None, "#d8b52a")
    m.tri("metal_dark", [w.at(.95 + s / 2, 1.42, .04), w.at(.95 + s / 2 + .05, 1.62, .04),
                         w.at(.95 + s / 2 - .04, 1.58, .04)], None, "#2c2c2c")


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "a11")
    spots = [(-463, 720, 110), (-452, 742, 300), (-586, 622, 20), (-437, 714, 60)]
    for x, y, rot in spots:
        x, y = R.push_out(x, y) or (x, y)
        if _near_building(cell, x, y):
            continue
        yield "furniture/container", x, y, ground(x, y) + FURN_DZ, rot + r.uniform(-8, 8), 1.0
    # a bench and a hydrant where the foreman's house meets the yard
    for name, x, y, rot in (("furniture/bench_iron", -458, 668, 180), ("furniture/hydrant", -489, 688, 0)):
        x, y = R.push_out(x, y) or (x, y)
        yield name, x, y, ground(x, y) + FURN_DZ, rot, 1.0


def _near_building(cell, x, y, gap=1.2):
    for b in D.buildings:
        if b.cell == cell:
            poly = b.poly()
            if poly.buffer(gap).contains(Point(x, y)):
                return True
    return False