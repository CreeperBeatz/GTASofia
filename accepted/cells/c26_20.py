"""c26_20 - streets and courtyards (Sofia, Centre/Oborishte NW).

The mapped buildings, roads and ground surfaces do the heavy work here; this module
adds the human scale the map has no tags for:
  * clothes lines strung across the back yards of the old co-op blocks
  * planter boxes beside the few shop entrances that face a pavement
  * benches and bins: none are mapped in this cell, but the school frontage on
    Росица and the gate on 11-ти август are places people sit
  * waste containers and bags in the two big back yards, away from the lanes

Standalone file: no imports from other gen/cells files.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---------------------------------------------------------------- local helpers (copied, standalone)
ORDER = ("building", "cut", "carriageway", "tram_bed", "pavement", "path_paved", "path_unpaved",
         "parking", "grass", "flowerbed", "yard", "bare", "industrial")


class _Site:
    """What class of ground a point stands on, and its height."""

    def __init__(self, cell):
        self.S = surfaces(cell)
        self.geoms = [(c, self.S[c]) for c in ORDER if c in self.S]

    def cls(self, x, y):
        p = Point(x, y)
        for c, g in self.geoms:
            if g.contains(p):
                return c
        return None

    def z(self, x, y):
        c = self.cls(x, y)
        return ground(x, y) + (0.13 if c in ("pavement", "path_paved") else 0.06)

    def ok(self, x, y, want):
        """Point stands on one of the wanted ground classes and not in a lane."""
        c = self.cls(x, y)
        return c in want and not R.in_lane(x, y, 0.3)


def _edge_point(b, i, off=1.4):
    """Point `off` m outwards from the middle of ring edge i of building b, and the edge angle."""
    Rx = b.ring
    p, q = Rx[i], Rx[(i + 1) % len(Rx)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return None, None
    nx, ny = dy / L, -dx / L                      # outward normal (CCW ring)
    return (mx + nx * off, my + ny * off), math.degrees(math.atan2(dy, dx))


def _in_box(x, y, m=1.0):
    bx0, by0, bx1, by1 = cell_box("c26_20").bounds
    return bx0 + m <= x <= bx1 - m and by0 + m <= y <= by1 - m


def _bigs_yards(site, min_area=140.0):
    """Interior points of the big yard polygons, biggest first, spread out."""
    g = site.S.get("yard")
    if g is None:
        return []
    polys = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
    polys.sort(key=lambda p: -p.area)
    out = []
    for p in polys:
        if p.area < min_area:
            continue
        q = p.representative_point()
        if not p.buffer(-3.0).contains(q):
            continue
        if all(math.dist((q.x, q.y), o) > 25 for o in out):
            out.append((q.x, q.y))
    return out


# ---------------------------------------------------------------- build: clothes lines and planters
WIRE_H = (1.9, 1.55)
POLE_H = 2.15


def build(cell, m, lod):
    if lod > 0:
        return
    site = _Site(cell)
    r = rng(cell, "cells")

    # ---- clothes lines across three of the back yards
    for (cx, cy) in _bigs_yards(site)[:3]:
        ang = r.uniform(0, 180)
        L = r.uniform(5.0, 7.5)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        x0, y0 = cx - ca * L / 2, cy - sa * L / 2
        x1, y1 = cx + ca * L / 2, cy + sa * L / 2
        if not (_in_box(x0, y0) and _in_box(x1, y1)):
            continue
        if site.cls(x0, y0) != "yard" or site.cls(x1, y1) != "yard":
            continue
        z0 = ground(x0, y0) + 0.06
        for (px, py) in ((x0, y0), (x1, y1)):
            m.box("wood", centre=(px, py, z0 + POLE_H / 2), size=(.09, .09, POLE_H))
        # wires between the poles: two thin ribbons, no coplanar faces
        for h in WIRE_H:
            m.ribbon("metal_dark", pts=[(x0, y0), (x1, y1)], width=.03, z=z0 + h)

    # ---- planter boxes at a few shop entrances that face the pavement
    for bid, edge in (("w303991826", 1), ("w609827465", 0), ("w303992702", 5), ("w304899498", 3)):
        b = D.by_id.get(bid)
        if b is None:
            continue
        pt, ang = _edge_point(b, edge, 1.6)
        if pt is None or not _in_box(*pt):
            continue
        x, y = pt
        if site.cls(x, y) not in ("pavement", "path_paved", "yard", "grass"):
            continue
        if R.in_lane(x, y, 0.4):
            continue
        z = ground(x, y) + 0.13
        m.box("concrete", centre=(x, y, z + .26), size=(1.0, .55, .52), rot=ang)
        m.box("grass", centre=(x, y, z + .54), size=(.9, .45, .06), rot=ang)


# ---------------------------------------------------------------- place: benches, bins, containers
def place(cell):
    site = _Site(cell)

    # ---- benches and bins along the school frontage on Росица
    sch = D.by_id.get("r2215197")
    if sch is not None:
        i_long = max(range(len(sch.ring)), key=lambda i: math.dist(sch.ring[i], sch.ring[(i + 1) % len(sch.ring)]))
        for k, (u, with_bin) in enumerate(((0.35, True), (0.72, False))):
            p, q = sch.ring[i_long], sch.ring[(i_long + 1) % len(sch.ring)]
            mx, my = p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy)
            nx, ny = dy / L, -dx / L
            x, y = mx + nx * 3.2, my + ny * 3.2      # beyond the hedge line, on the pavement
            if not _in_box(x, y, .5) or not site.ok(x, y, ("pavement", "path_paved")):
                continue
            rot = math.degrees(math.atan2(-ny, -nx))            # back to the wall
            yield "furniture/bench_iron", x, y, site.z(x, y), rot, 1.0
            if with_bin:
                bx, by = x + dx / L * 1.6, y + dy / L * 1.6
                if site.ok(bx, by, ("pavement", "path_paved", "grass", "yard")):
                    yield "furniture/bin_steel", bx, by, site.z(bx, by), 0, 1.0

    # ---- one bench + bin in each of the two biggest back yards, under or near where the trees are
    yards = _bigs_yards(site, min_area=200.0)
    for (cx, cy) in yards[:2]:
        r = rng(cx, cy, "court")
        ang = r.uniform(0, 360)
        x, y = cx + math.cos(math.radians(ang)) * 3, cy + math.sin(math.radians(ang)) * 3
        if not _in_box(x, y, .5) or not site.ok(x, y, ("yard", "grass")):
            continue
        yield "furniture/bench", x, y, site.z(x, y), ang + 90, 1.0
        bx, by = x + 2.0, y + 1.0
        if site.ok(bx, by, ("yard", "grass")):
            yield "furniture/bin_steel", bx, by, site.z(bx, by), 0, 1.0

    # ---- waste containers at the back of the two biggest yards, along an edge
    for (cx, cy) in yards[:2]:
        r = rng(cx, cy, "wd")
        for i in range(2):
            ang = r.uniform(0, 360)
            x, y = cx + math.cos(math.radians(ang)) * 6, cy + math.sin(math.radians(ang)) * 6
            if not _in_box(x, y, .5) or not site.ok(x, y, ("yard", "bare", "industrial")):
                continue
            yield ("furniture/container_green" if r.random() < .25 else "furniture/container"), \
                  x, y, site.z(x, y), ang + 90, 1.0
            if r.random() < .6:
                bx, by = x + 1.4, y + .8
                if site.ok(bx, by, ("yard", "bare", "industrial")):
                    yield "furniture/trashbag", bx, by, site.z(bx, by), r.uniform(0, 360), r.uniform(.8, 1.1)