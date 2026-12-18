"""c-17_16 - Suhodol centre, the village-type quarter between Орех and Кирил Христов.

What the generic modules leave empty here, and what this file adds:
  * worn gravel paths from the pavement to every front door (people do not walk on grass),
  * a footpath cutting through the green wedge between the two streets (the short cut
    locals take between Орех and Кирил Христов),
  * clothes lines, low wire fence bits and gravel aprons in the front gardens,
  * a garage apron at the garage row west of Кирил Христов,
  * one transformer hut (ТП) at the edge of the wedge,
  * benches, bins and a picnic table by the pavement (place()).
All heights come from ground(x, y); nothing stands in a traffic lane or in a building.
lod 1 draws nothing (the details are metre-size and unseen from 700 m).
"""
import math
import numpy as np
from shapely.geometry import Point, Polygon, LineString, box as shbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks import roads as R

CELL = "c-17_16"

PATH_W = 1.15                 # worn path to a front door
CUT_W = 1.6                   # the footpath through the wedge
DZ = 0.125                    # paths just under pavement height: above the worn grass_dry
                             # patches (they drape at .09-.115) and hidden where they
                             # cross the pavement (which drapes at .13)
GRAVEL_TINT = "#d9d2c0"
APRON_TINT = "#b6ad9c"
WOOD = "#8a7458"
WIRE = "#6e7a72"
CLOTH = ["#d8d4c6", "#b7c3cc", "#c9a2a2", "#a8b0ac"]
TP_WALL = "#a8b0ac"
TP_DOOR = "#5f6d74"


def _ccw(r):
    a = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
    return list(r) if a > 0 else list(r)[::-1]


def _front(b):
    """(wall point, outward normal, road_dist) of the edge that faces its street, or None."""
    best = None
    for e in b.edges or []:
        rd = e.get("road_dist")
        if not rd or not e.get("road"):
            continue
        if best is None or rd < best[0]:
            best = (rd, e)
    if not best:
        return None
    rd, e = best
    i = e["i"]
    p = np.array(b.ring[i], float)
    q = np.array(b.ring[(i + 1) % len(b.ring)], float)
    mid = (p + q) / 2
    n = np.array(e["normal"], float)
    n = n / max(1e-9, math.hypot(*n))
    return mid, n, rd


def _quad2(m, mat, a, b, c, d, color=None):
    """A thin detail (wire, cloth, door) seen from both sides: the same quad twice, reversed."""
    m.quad(mat, a, b, c, d, color)
    m.quad(mat, a, d, c, b, color)


def _free(m, x, y, sf, hs, lane, need=0.4):
    """Point usable for garden furniture: on grass/yard, clear of buildings and lanes."""
    p = Point(x, y)
    if lane.contains(p) or hs.contains(p):
        return False
    g = sf.get("grass") or Polygon()
    yd = sf.get("yard") or Polygon()
    ok = g.contains(p) or yd.contains(p)
    if not ok:
        return False
    if hs.distance(p) < need:
        return False
    return True


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    bs = [b for b in D.in_cell("buildings", cell)]
    hs = unary_union([Polygon(b.ring).buffer(-0.3) for b in bs]) if bs else Polygon()
    lane = unary_union([R.line(r).buffer(r["width"] / 2 - 0.1, cap_style=2) for r in R.drivable()
                       if not r["tunnel"] and not r["bridge"]])
    g = lambda x, y: ground(x, y) + DZ

    # ---- 1. worn paths from the pavement to every front door
    r = rng("c-17_16", "paths")
    for b in bs:
        if b.kind not in ("house", "yes"):
            continue
        f = _front(b)
        if not f:
            continue
        mid, n, rd = f
        if rd < 3.5 or rd > 30:
            continue
        start = mid + n * (rd - 2.9)
        end = mid + n * 0.55
        d = end - start
        L = math.hypot(*d)
        if L < 1.5:
            continue
        u = d / L
        side = np.array([-u[1], u[0]])
        j1 = r.uniform(-.45, .45)
        j2 = r.uniform(-.45, .45)
        pts = [start, start + u * L * .4 + side * j1, start + u * L * .75 + side * j2, end]
        # keep every point inside the cell (a few houses face roads across the boundary)
        pts = [(min(max(p[0], -5198.5), -5001.5), min(max(p[1], 1601.5), 1798.5)) for p in pts]
        # a draped strip follows the terrain; a flat ribbon chord sinks into the bumps
        m.drape("gravel", LineString(pts).buffer(PATH_W / 2, cap_style=2), DZ, step=2, color=GRAVEL_TINT)

    # ---- 2. the short cut through the green wedge between Орех and Кирил Христов
    # pick the x whose whole north-south line stays clear of buildings (probed: x≈-5096)
    best, best_d = None, -1
    for x in np.arange(-5125, -5020, 1.0):
        pts = [(x, y) for y in np.arange(1637, 1688, 2.0)]
        md = min(hs.distance(Point(px, py)) for px, py in pts)
        if md < 1.6:
            continue
        if md > best_d:
            best, best_d = x, md
    if best is not None:
        pts = [(best - 1.0, 1636.0), (best, 1650), (best + .8, 1665), (best, 1678), (best - .4, 1688.0)]
        m.drape("gravel", LineString(pts).buffer(CUT_W / 2, cap_style=2), DZ, step=2, color=GRAVEL_TINT)

    # ---- 3. clothes lines in eight front gardens
    r = rng("c-17_16", "lines")
    done = 0
    for b in bs:
        if done >= 8 or b.kind not in ("house", "yes"):
            continue
        f = _front(b)
        if not f:
            continue
        mid, n, rd = f
        if rd < 5 or rd > 22:
            continue
        c = mid + n * min(rd * .55, 4.6)
        u = np.array([n[1], -n[0]])                      # along the street
        p1, p2 = c - u * 2.6, c + u * 2.6
        if not (_free(m, *p1, sf, hs, lane, 1.2) and _free(m, *p2, sf, hs, lane, 1.2)):
            continue
        z1 = ground(*p1) + 2.2
        z2 = ground(*p2) + 2.2
        for p, z in ((p1, z1), (p2, z2)):
            m.box("wood", (p[0], p[1], z - 1.1), (.09, .09, 2.2), color=WOOD)
        ax = 0 if abs(p2[0] - p1[0]) > abs(p2[1] - p1[1]) else 1
        s0, s1 = (p1, p2) if ax == 0 else (p2, p1)
        za, zb = (z1, z2) if ax == 0 else (z2, z1)

        def _wire_z(x, y, s0=s0, s1=s1, ax=ax, za=za, zb=zb):
            t = np.clip((np.asarray(x if ax == 0 else y, float) - (s0[0] if ax == 0 else s0[1])) /
                        max(1e-6, (s1[0] if ax == 0 else s1[1]) - (s0[0] if ax == 0 else s0[1])), 0, 1)
            return za + (zb - za) * t - .02
        m.ribbon("metal_dark", [tuple(p1), tuple(p2)], .025, _wire_z)
        for k in range(r.randint(1, 3)):
            t0 = r.uniform(.15, .6)
            t1 = t0 + r.uniform(.18, .3)
            a = p1 + (p2 - p1) * t0
            bb = p1 + (p2 - p1) * t1
            hh = r.uniform(1.1, 1.6)
            zz = (z1 + z2) / 2 - .02
            _quad2(m, "fabric", (a[0], a[1], zz), (bb[0], bb[1], zz), (bb[0], bb[1], zz - hh), (a[0], a[1], zz - hh), r.choice(CLOTH))
        done += 1

    # ---- 4. low wire fence bits beside some path heads (garden edges)
    r = rng("c-17_16", "fence")
    done = 0
    for b in bs:
        if done >= 6 or b.kind not in ("house", "yes"):
            continue
        f = _front(b)
        if not f:
            continue
        mid, n, rd = f
        if rd < 4.5 or rd > 16:
            continue
        u = np.array([n[1], -n[0]])
        s = r.choice([-1, 1])
        c = mid + n * (rd - 2.2) + u * s * 3.4
        p1, p2 = c - u * 2.0, c + u * 2.0
        if not (_free(m, *p1, sf, hs, lane, .8) and _free(m, *p2, sf, hs, lane, .8)):
            continue
        for p in (p1, (p1 + p2) / 2, p2):
            m.box("wood", (p[0], p[1], ground(*p) + .55), (.08, .08, 1.1), color=WOOD)
        for h in (.55, 1.0):
            _quad2(m, "metal_dark", (p1[0], p1[1], ground(*p1) + h), (p2[0], p2[1], ground(*p2) + h),
                   (p2[0], p2[1], ground(*p2) + h + .015), (p1[0], p1[1], ground(*p1) + h + .015), WIRE)
        done += 1

    # ---- 5. gravel aprons in front of the garages
    r = rng("c-17_16", "aprons")
    for b in bs:
        if b.kind != "garage":
            continue
        f = _front(b)
        if not f:
            continue
        mid, n, rd = f
        u = np.array([n[1], -n[0]])
        c = mid + n * 2.2
        ring = [c - u * 2.8 - n * 1.6, c + u * 2.8 - n * 1.6, c + u * 2.8 + n * 1.6, c - u * 2.8 + n * 1.6]
        ring = [(min(max(p[0], -5198.5), -5001.5), min(max(p[1], 1601.5), 1798.5)) for p in ring]
        ring = _ccw(ring)
        if Polygon(ring).area < 2.0:      # clamped to a sliver at the cell edge: skip
            continue
        m.drape("gravel", Polygon(ring), DZ, step=2, color=APRON_TINT)

    # ---- 6. one transformer hut at the edge of the wedge
    for x, y in [(-5078, 1683), (-5084, 1681), (-5072, 1686), (-5090, 1682), (-5076, 1655), (-5086, 1652)]:
        p = Point(x, y)
        if hs.distance(p) < 2.2 or lane.distance(p) < 1.5:
            continue
        pad = shbox(x - 1.9, y - 1.5, x + 1.9, y + 1.5)
        m.drape("gravel", pad, .16, step=2, color=APRON_TINT)
        z = ground(x, y)
        m.box("plaster", (x, y, z + 1.25), (2.6, 1.7, 2.5), color=TP_WALL)
        _quad2(m, "metal_dark", (x - 1.31, y - .45, z + .05), (x - 1.31, y + .45, z + .05),
               (x - 1.31, y + .45, z + 1.9), (x - 1.31, y - .45, z + 1.9), TP_DOOR)
        m.box("concrete", (x, y, z + 2.52), (2.8, 1.9, .16), color="#9b9c98")   # overlaps the box top, no coplanar faces
        break


def place(cell):
    """Benches, bins and a table where people actually sit and stand."""
    sf = surfaces(cell)
    bs = [b for b in D.in_cell("buildings", cell)]
    hs = unary_union([Polygon(b.ring).buffer(-0.3) for b in bs]) if bs else Polygon()
    lane = unary_union([R.line(r).buffer(r["width"] / 2 - 0.1, cap_style=2) for r in R.drivable()
                       if not r["tunnel"] and not r["bridge"]])
    pave = unary_union([q for q in (sf.get("pavement") or Polygon()).geoms]) if sf.get("pavement") else Polygon()
    r = rng("c-17_16", "place")
    out = []
    # benches on the pavement, facing the road (props face +x at rot 0)
    for x, y, rot in [(-5110.0, 1696.0, 270.0),     # north side of Кирил Христов, west end
                      (-5090.0, 1635.0, 270.0),     # north side of Орех
                      (-5040.0, 1695.6, 270.0),     # north side of Кирил Христов
                      (-5098.0, 1626.6, 270.0)]:    # north side of Орех, west stretch
        p = Point(x, y)
        if not pave.contains(p) or lane.contains(p) or hs.distance(p) < 1.2:
            continue
        out.append(("furniture/bench", x, y, round(float(ground(x, y)) + .13, 2), rot, 1.0))
    # waste containers at the wedge edge and by the garage row
    for x, y in [(-5089.0, 1641.0), (-5101.0, 1686.0), (-5176.0, 1704.0)]:
        p = Point(x, y)
        if lane.contains(p) or hs.contains(p):
            continue
        name = "furniture/container_green" if y < 1660 else "furniture/bin_steel"
        out.append((name, x, y, round(float(ground(x, y)) + .02, 2), round(r.uniform(0, 360), 1), 1.0))
    # a picnic table in the green wedge
    x, y = -5094.0, 1662.0
    p = Point(x, y)
    if not lane.contains(p) and not hs.contains(p) and (sf.get("grass") or Polygon()).contains(p):
        out.append(("furniture/picnic_table", x, y, round(float(ground(x, y)) + .05, 2), 12.0, 1.0))
    return out