"""c45_-3: Mladost 1 courtyards (бл. 6, 12, 24) and the Йерусалим street front:
entrance pads, worn desire paths, benches and a bike rack by the shops."""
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

def _entrance_pads(m, b):
    for e in (b.entrances or []):
        if e.get("kind") not in ("staircase", "yes"): continue
        i = e["edge"]
        p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        d = (p1[0] - p0[0], p1[1] - p0[1]); L = math.hypot(*d) or 1
        px, py = p0[0] + d[0] * e["at"] / L, p0[1] + d[1] * e["at"] / L
        nx, ny = d[1] / L, -d[0] / L
        ang = math.degrees(math.atan2(d[1], d[0]))
        gx, gy = px + nx * 1.5, py + ny * 1.5
        if _dz(gx, gy) > .1: continue
        m.box("paving_slab", (gx, gy, ground(gx, gy) + .065), (2.6, 1.8, .13), rot=ang)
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
    for bid in ("w166112041", "w166110868", "w452379620"):
        _entrance_pads(m, D.by_id[bid])
    # worn path in the courtyard between бл. 6 and бл. 12 / the pitch
    way = shapely.LineString([(7300, -2140), (7312, -2136), (7324, -2134), (7336, -2131)]).buffer(.8)
    m.drape("gravel", way, .02, 2)
    way2 = shapely.LineString([(7312, -2136), (7316, -2146), (7318, -2156)]).buffer(.7)
    m.drape("gravel", way2, .02, 2)

def place(cell):
    global _CELL
    _CELL = cell
    r = rng(cell, "a9")
    # benches by the bus stop on Йерусалим (бл. 6) and in the courtyard
    for (x, y, ro) in ((7358, -2116, 135), (7326, -2133, 90), (7314, -2140, 60)):
        q = R.push_out(x, y, .6) or (x, y)
        if R.in_lane(q[0], q[1], .3): continue
        yield "furniture/bench_iron", q[0], q[1], ground(*q) + _dz(q[0], q[1]), ro + r.uniform(-4, 4), .95 + .12 * r.random()
    # bike rack at the Йерусалим 8 shops (in front of the mapped entrance)
    b = D.by_id["w452379620"]
    e = (b.entrances or [None])[0]
    if e:
        i = e["edge"]; p0, p1 = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        d = (p1[0] - p0[0], p1[1] - p0[1]); L = math.hypot(*d) or 1
        px, py = p0[0] + d[0] * e["at"] / L, p0[1] + d[1] * e["at"] / L
        nx, ny = d[1] / L, -d[0] / L
        q = (px + nx * 2.6, py + ny * 2.6)
        if not R.in_lane(q[0], q[1], .3):
            yield "furniture/bike_rack", q[0], q[1], ground(*q) + _dz(q[0], q[1]), math.degrees(math.atan2(d[1], d[0])), 1.0
    # bin by the Чергата shops
    q = R.push_out(7276, -2036, .6)
    if q and not R.in_lane(q[0], q[1], .3):
        yield "furniture/bin_steel", q[0], q[1], ground(*q) + _dz(q[0], q[1]), 0, 1.0