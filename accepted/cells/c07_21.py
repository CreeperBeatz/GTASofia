"""c07_21 - the corner of bul. Vardar and bul. Aleksander Stamboliyski by Zapaden Park: T-Market and
a row of small shops, two 1954 brick blocks (bl. 1, 2) and a 9-floor panel (bl. 1), restaurants with
a terrace, garage row, tram stops. Courtyard life: worn paths through the green belt between the
shops and the boulevard, a wooden terrace with tables and parasols at the restaurant, aprons in
front of the garages, benches by the tram stop and the park edge."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, Mesh, Wall, surfaces, cell_box
from ks import roads as R


def _site(cell):
    bx = cell_box(cell)
    near = bx.buffer(35)
    bl = [shapely.Polygon(b["ring"]).buffer(.45) for b in D.buildings
          if shapely.Polygon(b["ring"]).intersects(near)]
    skip = ("footway", "path", "steps", "cycleway", "rail_subway")
    avoid = [R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in R.drivable()
             if R.kind(r) not in skip and not r.get("tunnel") and not r.get("bridge")
             and R.line(r).intersects(near)]
    keep = bx.difference(unary_union(bl)).difference(unary_union(avoid))
    return surfaces(cell), keep


def _drape(m, g, dz, step, mat, color=None):
    for q in shapely.get_parts(g) if g.geom_type.startswith("Multi") else [g]:
        if q.is_empty or q.geom_type != "Polygon" or q.area < 1.5:
            continue
        m.drape(mat, q, dz, step, color)


def _path(m, keep, segs, w=1.7, dz=.09, mat="gravel", step=2.0):
    for pts in segs:
        _drape(m, LineString(pts).buffer(w / 2, cap_style=2, join_style=2).intersection(keep), dz, step, mat)


def _parasol(m, x, y, z, r=.13, color=None):
    m.tube("wood", [(x, y, z), (x, y, z + 2.3)], r, 6, "#86643f")
    m.revolve("fabric", [(1.25, 1.9), (0.0, 2.32)], (x, y, z), 8, color or "#c8bfa8", smooth=False)


def build(cell, m, lod):
    if lod >= 2:
        return
    sf, keep = _site(cell)
    r = rng(cell, "life")
    step = 2.0 if lod == 0 else 6.0

    # ---- worn paths: shop row to the boulevard, blocks to the pavements, T-Market to the service road
    _path(m, keep, [
        [(-284, 2712), (-284, 2732)],                       # shops -> Stamboliyski pavement
        [(-300, 2710), (-300, 2730)],
        [(-330, 2712), (-330, 2733)],
        [(-326, 2704), (-324, 2716)],                       # bl. 1 (brick) north doors
        [(-390, 2692), (-380, 2698), (-374, 2706)],         # bl. 2 -> link road
        [(-300, 2652), (-289, 2658)],                       # T-Market -> service road
        [(-321, 2632), (-318, 2626)],                       # T-Market south -> south street
        [(-226, 2726), (-222, 2734)],                       # little shop by Vardar
        [(-268, 2700), (-266, 2694)],                       # restaurant door -> terrace
    ], w=1.7, step=step)

    if lod == 0:
        # ---- Kalimnos terrace: wooden deck south of the restaurant
        deck = sbox(-280.5, 2691.5, -257.5, 2699.0)
        _drape(m, deck.intersection(keep), .12, step, "wood", color="#9a7a52")
        for x, y in [(-276.5, 2695.2), (-269.5, 2695.2), (-262.5, 2695.2)]:
            _parasol(m, x, y, ground(x, y) + .12, color=r.choice(["#c8bfa8", "#b9c2b0", "#c2a48a"]))
        # ---- garage row: concrete apron on the west side
        _drape(m, sbox(-249.0, 2602.0, -245.5, 2622.0).intersection(keep), .05, step, "paving")
        # ---- park edge: a strip of worn grass where people cut the corner
        _drape(m, LineString([(-243, 2690), (-243, 2740)]).buffer(1.1, cap_style=2).intersection(keep), .08, step, "grass", color="#b7c9a0")


def place(cell):
    sf = surfaces(cell)
    out = []

    def z(x, y):
        c = None
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, pt):
                c = k
        return ground(x, y) + {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06,
                               "bare": .02, "wood": .12, "parking": 0}.get(c, .03)

    for x, y, rot in [(-273.0, 2695.2, 90), (-266.0, 2695.2, 90), (-259.0, 2695.2, 90)]:
        out.append(("furniture/picnic_table", x, y, ground(x, y) + .12, rot, 1.0))
    for x, y, rot in [(-280.0, 2760.0, 0), (-244.0, 2712.0, 90), (-288.0, 2730.0, 0), (-324.0, 2718.0, 0)]:
        out.append(("furniture/bench", x, y, z(x, y), rot, 1.0))
    for x, y in [(-284.0, 2714.0), (-300.0, 2731.0), (-295.0, 2652.0), (-283.0, 2697.0)]:
        out.append(("furniture/bin_steel", x, y, z(x, y), rng(x, y).uniform(0, 360), 1.0))
    return out