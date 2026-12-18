"""c46_19 — the villa quarter between Рилска обител, Д-р Иван Селимински and Княгиня Косара.

The map already gives the houses, the streets and the yard / grass / wood surfaces;
this file adds the foot-level life of the quarter:

* worn earth-and-gravel paths from the door of every second house across the yard,
  the way daily feet round the villa plots cut a line through the grass (drape at
  +0.10 m, above the yard surface at +0.06 so nothing flickers);
* clothes lines strung between two wooden poles in six backyards — the cream wire
  and a sagging line are the most recognisable thing in a Sofia yard;
* a children's corner on the grass east of the middle street (swing, slide,
  climbing frame, one bench for the parents), a bench and a picnic table in the
  little wood at the south-west corner, and two transformer cabinets in the yards.

Standalone file: nothing imported from other gen/cells or gen/landmarks files.
Sizes and anchors are named constants; every placement was checked against the
cell's surfaces, the building polygons and the traffic lanes before being written.
"""
import math
import shapely
from shapely.geometry import LineString
from ks import D, ground, rng, surfaces
import ks.build as KB

CELL = "c46_19"

# ---- worn door paths ---------------------------------------------------------
PATH_DZ = .10                    # earth over the yard surface (yard itself +0.06)
PATH_SHARE = .62                 # share of houses whose door gets a worn path
PATH_LEN = (4.0, 9.0)            # m from the door out into the yard
PATH_W = (.9, 1.4)               # m, worn by feet, not paved
PATH_MIN_AREA = 2.0              # m2, below this the strip reads as dirt, skip it

# ---- clothes lines: pole pairs verified clear of buildings, lanes and props --
CLOTHES = [((7515.29, 2294.31), (7512.71, 2301.09)),
           ((7522.25, 2335.57), (7530.55, 2335.63)),
           ((7500.98, 2326.58), (7495.22, 2328.62)),
           ((7499.93, 2203.99), (7498.47, 2212.61)),
           ((7556.90, 2307.91), (7548.30, 2308.09)),
           ((7551.25, 2340.59), (7548.75, 2347.21))]
POLE_H, POLE_R = 2.3, .045       # painted wooden pole, driven into the yard
WIRE_R = .008                    # galvanised wire
WIRE_TOP = -.15                  # wire just under the pole top
WIRE_SAG = .12                   # sag of the lower line
WIRE_LOW = -.62                  # second line, straight, for the upper clothes

# ---- places: name, x, y, rot_deg (z computed on the ground) ------------------
PLACES = [("furniture/swing", 7527.0, 2235.0, 25.0),
          ("furniture/slide", 7533.0, 2235.0, 235.0),
          ("furniture/climbing_frame", 7529.0, 2238.0, 115.0),
          ("furniture/bench", 7526.0, 2239.0, 205.0),
          ("furniture/bench", 7412.0, 2221.0, 115.0),
          ("furniture/picnic_table", 7414.0, 2223.0, 25.0),
          ("furniture/cabinet", 7458.0, 2288.5, 90.0),
          ("furniture/cabinet", 7486.0, 2246.0, 180.0),
          ("furniture/bench", 7513.0, 2249.0, 90.0)]
PLACE_DZ = .06                   # grass / wood / yard surface height


def _outward(b, e, p, q):
    """Edge normal, forced to point away from the (counter-clockwise) ring."""
    nx, ny = e["normal"]
    if nx * (q[1] - p[1]) - ny * (q[0] - p[0]) < 0:
        nx, ny = -nx, -ny
    return nx, ny


def build(cell, m, lod):
    """Hand-made details of this cell: worn door paths and clothes lines."""
    S = surfaces(cell)
    allow = shapely.union_all([S[k] for k in ("yard", "grass", "wood") if k in S])
    step = 2 if lod == 0 else 4
    sides = 5 if lod == 0 else 4

    for b in D.in_cell("buildings", cell):
        if KB.arch_of(b) != "house":
            continue
        r = rng(b.id, "worn_path")
        if r.random() >= PATH_SHARE:
            continue
        ed = b.get("entrances") or []
        i = ed[0]["edge"] if ed else (b.main_edge() or {}).get("i")
        if i is None or i >= len(b.ring):
            continue
        p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = _outward(b, b.edges[i], p, q)
        ln = r.uniform(*PATH_LEN)
        w = r.uniform(*PATH_W)
        strip = LineString([(mx, my), (mx + nx * ln, my + ny * ln)]).buffer(w / 2, cap_style=2)
        shp = strip.intersection(allow)
        if shp.is_empty or shp.area < PATH_MIN_AREA:
            continue
        mat = "gravel" if r.random() < .3 else "soil"
        m.drape(mat, shp, PATH_DZ, step)

    for k, (p1, p2) in enumerate(CLOTHES):
        gz1, gz2 = ground(*p1), ground(*p2)
        for (x, y, gz) in ((p1[0], p1[1], gz1), (p2[0], p2[1], gz2)):
            m.tube("wood", [(x, y, gz - .05), (x, y, gz + POLE_H)], POLE_R, sides,
                   color=None, caps=lod == 0)
        z1, z2 = gz1 + POLE_H + WIRE_TOP, gz2 + POLE_H + WIRE_TOP
        zm = (z1 + z2) / 2 - (WIRE_SAG if lod == 0 else 0)
        mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, zm)
        m.tube("rail", [(p1[0], p1[1], z1), mid, (p2[0], p2[1], z2)], WIRE_R, sides,
               color="#9aa0a2", caps=False)
        w2 = gz1 + POLE_H + WIRE_LOW, gz2 + POLE_H + WIRE_LOW
        m.tube("rail", [(p1[0], p1[1], w2[0]), (p2[0], p2[1], w2[1])], WIRE_R, sides,
               color="#9aa0a2", caps=False)


def place(cell):
    """The quarter's handful of street furniture: one playground, a rest in the wood,
    two transformer cabinets. z sits on the grass / wood / yard surface."""
    for name, x, y, rot in PLACES:
        yield name, x, y, ground(x, y) + PLACE_DZ, rot, 1.0