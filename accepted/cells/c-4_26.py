"""Cell c-4_26 (Dertliev / Sitovo side of Lyulin 7): the hypermarket entrance forecourt
with bollards, worn dirt stubs where people walk from the warehouse and kiosk doors to
the roads, and a paved walk across the yard in front of the garages."""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "yard": .06,
      "parking": 0.0, "industrial": 0.0, "bare": .02}

HYPER = "w178660975"


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, pt):
            return k
    return None


def _free(sf, x, y, lane=0.8):
    if R.in_lane(x, y, lane):
        return False
    return _cls(sf, x, y) != "building"


def _dz(sf, x, y, extra=.04):
    """Drape height: the mapped surface meshes sit up to 13 cm over the terrain,
    so a pad has to stand just above its own surface class or it disappears."""
    return DZ.get(_cls(sf, x, y), .06) + extra


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "yard")
    # ---- entrance forecourt of the hypermarket: concrete slab, kept clear of the lane
    b = D.by_id.get(HYPER)
    if b:
        ring = b["ring"]
        for ent in b.get("entrances") or []:
            e = b["edges"][ent["edge"]]
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 6:
                continue
            tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            at = min(max(ent.get("at") or L / 2, 3.0), L - 3.0)
            nx, ny = e["normal"]
            dx, dy = p[0] + tx * at, p[1] + ty * at
            a = (dx - tx * 6 + nx * .02, dy - ty * 6 + ny * .02)
            bb = (dx + tx * 6 + nx * .02, dy + ty * 6 + ny * .02)
            cc = (dx + tx * 6 + nx * 4.4, dy + ty * 6 + ny * 4.4)
            dd = (dx - tx * 6 + nx * 4.4, dy - ty * 6 + ny * 4.4)
            m.drape("concrete", Polygon([a, bb, cc, dd]), _dz(sf, dx + nx * 2.2, dy + ny * 2.2), step=2)
    # ---- worn stubs from the doors of the sheds, warehouses and kiosks to their road
    for bb2 in D.in_cell("buildings", cell):
        if bb2["id"] == HYPER:
            continue
        if bb2["kind"] not in ("utility", "retail", "industrial", "transportation", "service", "yes", "warehouse"):
            continue
        for e in bb2["edges"]:
            if e["len"] < 6 or not e.get("road_dist") or e["road_dist"] > 9 or e["party"] > .5:
                continue
            ring = bb2["ring"]
            p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
            L = math.dist(p, q)
            tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            nx, ny = e["normal"]
            dx, dy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            ex, ey = dx + nx * 4.5, dy + ny * 4.5
            if not _free(sf, ex, ey, 1.2) or _cls(sf, ex, ey) not in ("yard", "industrial", "bare", "grass"):
                continue
            g = Polygon([(dx - tx * .8 + nx * .3, dy - ty * .8 + ny * .3),
                         (dx + tx * .8 + nx * .3, dy + ty * .8 + ny * .3),
                         (dx + tx * .8 + nx * 7.0, dy + ty * .8 + ny * 7.0),
                         (dx - tx * .8 + nx * 7.0, dy - ty * .8 + ny * 7.0)])
            m.drape("soil", g, _dz(sf, dx + nx * 3.5, dy + ny * 3.5), step=2)


def place(cell):
    sf = surfaces(cell)
    b = D.by_id.get(HYPER)
    if not b:
        return
    ring = b["ring"]
    for ent in b.get("entrances") or []:
        e = b["edges"][ent["edge"]]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 6:
            continue
        tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        at = min(max(ent.get("at") or L / 2, 3.0), L - 3.0)
        nx, ny = e["normal"]
        dx, dy = p[0] + tx * at, p[1] + ty * at
        for s in (-2.0, 2.0):
            x, y = dx + tx * s + nx * 2.2, dy + ty * s + ny * 2.2
            if not _free(sf, x, y, .5):
                continue
            z = float(ground(x, y)) + DZ.get(_cls(sf, x, y), 0.0)
            yield "furniture/bollard", x, y, z, 0.0, 1.0