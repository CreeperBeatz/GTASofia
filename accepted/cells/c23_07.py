"""Cell c23_07 — quiet Lozenets streets: Плана планина, Лозенска планина,
Йоан Екзарх, Св. Теодосий Търновски. Mostly 1930s–1990s 3–6 floor blocks with
detached houses between, plus a kiosk on the corner Лозенска планина 4.

The cell file adds the worn life between the buildings: dirt/gravel paths from
the street doors over the yard to the pavement, small gravel aprons under the
doors, a couple of benches and bins where people actually stand (kiosk, the two
ground-floor shops on Йоан Екзарх). Nothing new is built tall; lod1 gets the
paths only as simple ribbons so the far view keeps the worn look.

Metres, z-up, everything draped on ground(x, y). Nothing stands in a traffic
lane (roads.in_lane) and nothing inside a building footprint.
"""
import math
from shapely.geometry import Point, LineString, box as sbox
from shapely import union_all
from ks import D, ground, rng, surfaces
from ks import roads as RO

CELL = "c23_07"
PATH_W = 0.7            # half width of a worn path
DZ = 0.06              # gravel over the yard surface
BENCH = ["#8d7c66", "#7c6c58"]      # weathered wood / iron frames handled by the prop itself


# ------------------------------------------------------------------ helpers
def _site():
    """Cell box, the union of building footprints (shrunk) and the traffic lanes."""
    cb = sbox(*D.cells[CELL]["bounds"])
    near = cb.buffer(30)
    hs = union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(near)]
                   or [Point(1e7, 1e7)])
    lane = union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                      for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
                      and RO.line(r).intersects(near)] or [Point(1e7, 1e7)])
    return cb, hs, lane


def _edge_pt(b, e, at, off=0.0):
    """Point 'at' metres along edge e, 'off' metres outside its normal, plus the normal."""
    ring = b.ring
    p0, p1 = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    L = e["len"]
    at = min(max(at, .8), L - .8)
    dx, dy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    nx, ny = e["normal"]
    return (p0[0] + dx * at + nx * off, p0[1] + dy * at + ny * off), (nx, ny)


def _street_edge(b):
    """The longest free wall that faces a near road, or None."""
    best = None
    for e in b["edges"]:
        if e.get("party", 0) > .5 or e["len"] < 6: continue
        rd = e.get("road_dist")
        if not rd or rd > 22: continue
        score = e["len"] - rd * .4
        if best is None or score > best[0]: best = (score, e)
    return best[1] if best else None


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if cell != CELL: return
    r = rng(cell, "paths")
    cb, hs, lane = _site()
    free = hs.union(lane)

    for b in D.in_cell("buildings", cell):
        e = _street_edge(b)
        if e is None: continue
        rd = e.get("road_dist") or 8
        n_w = max(1, round(e["len"] / 12))            # one worn path per 12 m of frontage
        for k in range(n_w):
            at = e["len"] * (k + .5) / n_w + r.uniform(-1.2, 1.2)
            (x0, y0), (nx, ny) = _edge_pt(b, e, at, .2)
            ln = min(rd - .8, 14) * r.uniform(.75, 1.0)
            x1, y1 = x0 + nx * ln, y0 + ny * ln
            g = LineString([(x0, y0), (x0 + nx * ln * .5 + r.uniform(-.5, .5), y0 + ny * ln * .5 + r.uniform(-.5, .5)), (x1, y1)])
            g = g.buffer(PATH_W * r.uniform(.85, 1.15), cap_style=2).intersection(cb).difference(free)
            if g.is_empty or g.area < .5: continue
            if lod == 0:
                m.drape("gravel", g, dz=DZ, step=2)
            else:
                m.drape("gravel", g, dz=DZ, step=8)
        if lod == 0:                                 # gravel apron right under the door line
            (x0, y0), (nx, ny) = _edge_pt(b, e, e["len"] / 2, .45)
            apr = Point(x0, y0).buffer(r.uniform(1.0, 1.5)).intersection(cb).difference(free)
            if not apr.is_empty and apr.area > .3:
                m.drape("gravel", apr, dz=DZ + .01, step=2)


# ------------------------------------------------------------------ place
def place(cell):
    if cell != CELL: return
    r = rng(cell, "life")
    cb, hs, lane = _site()

    def ok(x, y, gap=.3):
        return (cb.contains(Point(x, y)) and not hs.contains(Point(x, y))
                and not lane.contains(Point(x, y).buffer(gap)))

    # worn spots and furniture in front of the kiosk and the two shop blocks
    for bid, n_bench, n_bin in (("w920064077", 1, 2), ("w491284879", 1, 1), ("w166217656", 0, 1),
                                 ("w302501029", 0, 1), ("w166215735", 1, 0)):
        b = D.by_id.get(bid)
        if b is None: continue
        e = _street_edge(b)
        if e is None: continue
        rd = e.get("road_dist") or 8
        for k in range(n_bench):
            at = e["len"] * r.uniform(.25, .75)
            (x, y), (nx, ny) = _edge_pt(b, e, at, min(rd - 1.2, 3.2))
            if not ok(x, y, .6): continue
            rot = math.degrees(math.atan2(ny, nx)) + 180     # bench faces the street
            yield "furniture/bench_iron", x, y, ground(x, y) + .13, rot, .95 + .1 * r.random()
        for k in range(n_bin):
            at = e["len"] * r.uniform(.2, .8)
            (x, y), (nx, ny) = _edge_pt(b, e, at, min(rd - 1.0, 2.2))
            if not ok(x, y, .4): continue
            yield "furniture/bin_steel", x, y, ground(x, y) + .13, r.uniform(0, 360), 1.0