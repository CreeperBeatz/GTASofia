"""c44_20 — the old village of Сухата река around бл. 20 (1990, 9 fl): the small
houses of the 1930s-60s along Бесарабия and Добромир Стрез, the workshop sheds and
garage rows on the service road, and the green patch with the playground west of
Бесарабия. Detail: sand playground, worn village paths, park paths to the block,
clothes lines in the yards, low garden fences, a transformer hut, bins and benches.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import ground, surfaces


def _z(x, y):
    return float(ground(x, y))


def _free(cell, keys=("yard", "grass", "bare")):
    sf = surfaces(cell)
    gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(gs) if gs else None


def _worn(m, pts, free, w=1.2, dz=.08):
    q = LineString(pts).buffer(w, cap_style=2, join_style=2).intersection(free)
    if not q.is_empty and q.area > 2:
        m.drape("soil", q, dz, step=2)


def _paved(m, pts, free, w=1.2, dz=.12):
    """square-slab path: 1 cm under the mapped pavement so the two never share a plane"""
    q = LineString(pts).buffer(w, cap_style=2, join_style=2).intersection(free)
    if not q.is_empty and q.area > 2:
        m.drape("paving", q, dz, step=2)


def _clothesline(m, x, y, ang, L=6.0, h=1.9):
    """two wooden poles and a wire: every village yard has one"""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z = _z(x, y)
    for s in (-.5, .5):
        m.box("wood", (x + ca * L * s, y + sa * L * s, z + h / 2 - .15), (.09, .09, h + .3))
    m.box("metal_dark", (x, y, z + h - .03), (L, .025, .025), rot=ang)


def _fence(m, pts, h=1.0):
    """low wire fence of a village garden: posts every 2.2 m, two rails"""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        if L < .3:
            continue
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        for hz in (.55, 1.0):
            m.box("metal", (mx, my, _z(mx, my) + hz), (L, .05, .05), rot=ang)
        n = max(1, int(L / 2.2))
        for i in range(n + 1):
            t = i / n
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            m.box("metal", (px, py, _z(px, py) + h / 2 - .15), (.07, .07, h + .3))


def _hut(m, x, y, ang):
    """transformer hut on a concrete pad: grey-green metal box, door, vent slots"""
    z = _z(x, y)
    m.box("concrete", (x, y, z + .08), (2.2, 1.7, .3), rot=ang)
    m.box("metal_dark", (x, y, z + 1.35), (1.8, 1.4, 2.2), rot=ang, color="#7e8a80")
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.box("metal", (x + ca * .72, y + sa * .72, z + 1.15), (.06, .9, 1.8), rot=ang, color="#6e7a72")
    for dz in (.5, .7, .9):
        m.box("metal_dark", (x - sa * .71, y + ca * .71, z + 2.0 - dz), (.5, .04, .06), rot=ang)


def build(cell, m, lod):
    if lod > 0:
        return
    free = _free(cell)
    grass = _free(cell, ("grass",))
    if free is None:
        return
    # playground: sand pad where the mapped point says one is, with a low concrete edge
    if grass is not None:
        pad = Point(7079, 2546).buffer(6.5, 24).intersection(grass)
        if not pad.is_empty and pad.area > 2:
            m.drape("sand", pad, .13, step=2, color="#d9c8a4")
            m.sweep("kerb", [(-.06, 0), (.06, 0), (.06, .16), (-.06, .16)], list(pad.exterior.coords),
                    z=lambda xs, ys: ground(xs, ys), closed=True, color="#b6b0a2")
    # park paths: from the pavement on Бесарабия to the playground and on to бл. 20
    _paved(m, [(7117, 2552), (7102, 2549), (7086, 2547)], free)
    _paved(m, [(7102, 2549), (7096, 2528), (7090, 2502), (7089, 2499)], free)
    # village: worn path down the alley between the old houses (between the two service lanes)
    _worn(m, [(7166.5, 2453), (7166.5, 2462), (7166.4, 2470), (7166, 2479)], free, w=0.9)
    # clothes lines in the yards
    _clothesline(m, 7165, 2471, 90)
    _clothesline(m, 7172, 2530, 80)
    _clothesline(m, 7186, 2536, 0)
    # low garden fences: along the workshop yard and between the house rows
    _fence(m, [(7151.5, 2459.5), (7163, 2459.5)])
    _fence(m, [(7182, 2534), (7192, 2534)])
    # transformer hut at the edge of the village
    _hut(m, 7136, 2518, 0)


def place(cell):
    g = _z
    # playground equipment on the sand
    yield "furniture/swing", 7076.0, 2544.0, g(7076.0, 2544.0) + .13, 0.0, 1.0
    yield "furniture/slide", 7082.0, 2547.0, g(7082.0, 2547.0) + .13, 180.0, 1.0
    yield "furniture/climbing_frame", 7079.0, 2550.0, g(7079.0, 2550.0) + .13, 90.0, 1.0
    yield "furniture/seesaw", 7084.0, 2543.0, g(7084.0, 2543.0) + .13, 0.0, 1.0
    # benches in the park, facing the paths
    yield "furniture/bench", 7105.0, 2540.0, g(7105.0, 2540.0) + .06, 90.0, 1.0
    yield "furniture/bench_iron", 7093.0, 2524.0, g(7093.0, 2524.0) + .06, 90.0, 1.0
    # bins: at the path from the stop, at the door of бл. 20
    yield "furniture/bin_steel", 7118.0, 2554.0, g(7118.0, 2554.0) + .06, 0.0, 1.0
    yield "furniture/bin_steel", 7090.0, 2501.0, g(7090.0, 2501.0) + .06, 0.0, 1.0
    # workshop yard: a container group and a bin
    yield "furniture/container", 7048.0, 2472.0, g(7048.0, 2472.0) + .05, 90.0, 1.0
    yield "furniture/bin_steel", 7050.5, 2478.0, g(7050.5, 2478.0) + .05, 40.0, 1.0