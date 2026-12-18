"""c19_39 - бл. 41 by the bend of bul. Рожен: slab aprons at the four staircase entries and
worn walks out to the service road, a trodden loop through the courtyard of the L, gravel
working aprons at the warehouses, and a path to the little house at Рожен 25."""
import math
from shapely.geometry import Polygon
from ks import D, ground, rng

PAVE_Z = 0.13
UNPAVE_Z = 0.10
SLAB = ("#d6d2ca", "#c9c5bd", "#bfbab2", "#cfcac2", "#b7b3ab")
GRAVEL = ("#d9d5cd", "#c7c3bb", "#b6b2aa", "#e0dcd4")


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


def _strip(m, r, bid, edge, w, ext=1.5):
    b = D.by_id[bid]; ring = b["ring"]; e = b["edges"][edge]
    w = min(w, (e.get("road_dist") or 99.0) - 0.5)   # never lay gravel over the service road
    p, q = ring[edge], ring[(edge + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L; nx, ny = e["normal"]
    p2 = (p[0] - ux * ext + nx * 0.2, p[1] - uy * ext + ny * 0.2)
    q2 = (q[0] + ux * ext + nx * 0.2, q[1] + uy * ext + ny * 0.2)
    m.drape("gravel", Polygon([p2, q2, (q2[0] + nx * w, q2[1] + ny * w), (p2[0] + nx * w, p2[1] + ny * w)]), UNPAVE_Z, 4.0, r.choice(GRAVEL))


def build(cell, m, lod):
    if lod: return
    r = rng(cell, "a37")

    # ---- бл. 41: aprons at the four staircases
    aps = []
    for k in range(4):
        (x, y), n, ang = _ent("w65687275", k)
        cx, cy = x + n[0] * 2.3, y + n[1] * 2.3
        m.drape("paving_slab", _rect(cx, cy, 5.0, 3.4, ang), PAVE_Z, 4.0, r.choice(SLAB))
        aps.append(((cx, cy), n))
    # the north door out to the service road; the two doors on the SE facade into the
    # courtyard of the L (the wedge SW of the facade line, x 2012-2036, y 6230-6240);
    # the fourth door faces the road and gets an apron only
    _walk(m, r, [aps[0][0], (2014.8, 6266.0), (2015.2, 6274.0)], 2.0)
    _walk(m, r, [aps[2][0], (2031.0, 6230.0), (2030.0, 6233.0)], 1.8)
    _walk(m, r, [aps[3][0], (2024.0, 6216.0), (2022.0, 6222.0), (2022.5, 6230.0)], 1.8)
    # trodden loop through the courtyard wedge
    _track(m, r, [(2016.0, 6238.0), (2022.0, 6232.5), (2030.0, 6233.5), (2028.0, 6237.0),
                  (2020.0, 6240.5), (2016.0, 6238.0)], 1.6)

    # ---- warehouses: gravel aprons on the walls that face a road
    for bid in ("w67215848", "w532872752", "w67215862"):
        b = D.by_id[bid]
        for e in b["edges"]:
            if e.get("road") and e.get("road_dist", 99) < 9.0:
                _strip(m, r, bid, e["i"], 5.0)

    # ---- the little house at the north end: worn path towards the yard
    _track(m, r, [(2002.0, 6368.0), (2003.5, 6359.0)], 1.6)


def place(cell):
    g = ground
    out = [
        # courtyard furniture in the wedge SW of the бл. 41 facade (all probed clear)
        ("furniture/bench_iron", 2018.5, 6237.5, g(2018.5, 6237.5) + 0.06, 215.0, 1.0),
        ("furniture/bench_iron", 2027.0, 6234.5, g(2027.0, 6234.5) + 0.06, 30.0, 1.0),
        ("furniture/bin_steel", 2023.0, 6236.5, g(2023.0, 6236.5) + 0.06, 0.0, 1.0),
        ("furniture/bin_steel", 2024.5, 6231.0, g(2024.5, 6231.0) + 0.06, 0.0, 1.0),
        ("lights/lamp_park", 2015.5, 6235.5, g(2015.5, 6235.5) + 0.06, 90.0, 1.0),
        ("lights/lamp_park", 2030.0, 6235.0, g(2030.0, 6235.0) + 0.06, 270.0, 1.0),
    ]
    return out