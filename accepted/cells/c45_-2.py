"""c45_-2: courtyards of бл. 24-26: concrete entrance pads, worn desire paths
across the grass, benches under the trees of the courtyard grove."""
import math
import shapely
from ks import D, ground, rng, surfaces
from ks import roads as R

SF = None
_CELL = None
def _sf():
    global SF
    if SF is None: SF = surfaces(_CELL)
    return SF

def _dz(x, y):
    sf = _sf()
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("grass", .06), ("yard", .06), ("wood", .06), ("bare", .06)):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(shapely.Point(x, y)): return dz
    return .06

def _entrance_pads(m, b, r):
    """concrete pad + worn path in front of every mapped staircase entrance"""
    for e in (b.entrances or []):
        if e.get("kind") not in ("staircase", "yes"): continue
        i = e["edge"]
        p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        d = (p1[0] - p0[0], p1[1] - p0[1]); L = math.hypot(*d) or 1
        px, py = p0[0] + d[0] * e["at"] / L, p0[1] + d[1] * e["at"] / L
        nx, ny = d[1] / L, -d[0] / L
        ang = math.degrees(math.atan2(d[1], d[0]))
        gx, gy = px + nx * 1.5, py + ny * 1.5
        if _dz(gx, gy) > .1: continue                       # already on pavement
        m.box("paving_slab", (gx, gy, ground(gx, gy) + .065), (2.6, 1.8, .13), rot=ang)
        # worn path outward, stopped by the first traffic lane
        t = 1.5
        while t < 14:
            qx, qy = px + nx * (t + 1.2), py + ny * (t + 1.2)
            if R.in_lane(qx, qy, .3): break
            t += 1.2
        if t > 3:
            way = shapely.LineString([(px + nx * 1.2, py + ny * 1.2), (px + nx * t, py + ny * t)]).buffer(.7)
            m.drape("gravel", way, .02, 2)

def build(cell, m, lod):
    global _CELL
    _CELL = cell
    for bid in ("w166111298", "w166111315", "w166111270"):
        _entrance_pads(m, D.by_id[bid], rng(cell, "a9"))
    # worn path through the courtyard grove between бл.26 and the road, linking the benches
    loop = shapely.LineString([(7262, -1938), (7270, -1941), (7278, -1937), (7286, -1929), (7292, -1922)]).buffer(.8)
    m.drape("gravel", loop, .02, 2)
    # and from the grove to the footway on Усмивка
    link = shapely.LineString([(7270, -1941), (7266, -1947), (7262, -1952)]).buffer(.7)
    m.drape("gravel", link, .02, 2)

def place(cell):
    global _CELL
    _CELL = cell
    r = rng(cell, "a9")
    # benches under the trees of the grove, facing the path
    for (x, y, ro) in ((7266, -1944, 115), (7274, -1942, 100), (7282, -1933, 95), (7289, -1926, 80)):
        q = R.push_out(x, y, .6) or (x, y)
        if R.in_lane(q[0], q[1], .3): continue
        yield "furniture/bench_iron", q[0], q[1], ground(*q) + _dz(q[0], q[1]), ro + r.uniform(-4, 4), .95 + .12 * r.random()
    # a bin by the бл.25 shops on Усмивка
    q = R.push_out(7288, -1900, .6)
    if q and not R.in_lane(q[0], q[1], .3):
        yield "furniture/bin_steel", q[0], q[1], ground(*q) + _dz(q[0], q[1]), 0, 1.0