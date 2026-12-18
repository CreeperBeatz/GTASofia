"""Lyulin 7, cell c-3_26: what the generic modules leave empty in the courtyards —
worn dirt stubs where people really cut from the stair doors to the pavements,
concrete pads in front of the doors, clothes lines out on the grass courts and
bike racks by the stairs. The blocks themselves are panel/modern archetypes.
"""
import math
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as R

BLOCKS = ("w26666138", "w317586374", "w26650280", "w26650224", "w26650443", "w26649971")
DZ = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "grass": .06, "yard": .06,
      "parking": 0.0, "playground": .06, "pitch": .06, "flowerbed": .06}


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


def _doors(b):
    """(x, y, tx, ty, nx, ny) at every mapped entrance of a block."""
    out = []
    ring = b["ring"]
    for ent in b.get("entrances") or []:
        e = b["edges"][ent["edge"]]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        L = math.dist(p, q)
        if L < 1.0:
            continue
        tx, ty = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        at = min(max(ent.get("at") or L / 2, 0.8), L - 0.8)
        nx, ny = e["normal"]
        out.append((p[0] + tx * at, p[1] + ty * at, tx, ty, nx, ny))
    return out


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "court")
    # ---- pads and worn stubs at the stair doors
    for bid in BLOCKS:
        b = D.by_id.get(bid)
        if not b:
            continue
        for dx, dy, tx, ty, nx, ny in _doors(b):
            a = (dx - tx * 1.2 + nx * .05, dy - ty * 1.2 + ny * .05)
            bb = (dx + tx * 1.2 + nx * .05, dy + ty * 1.2 + ny * .05)
            cc = (dx + tx * 1.2 + nx * 1.8, dy + ty * 1.2 + ny * 1.8)
            dd = (dx - tx * 1.2 + nx * 1.8, dy - ty * 1.2 + ny * 1.8)
            m.drape("paving", Polygon([a, bb, cc, dd]), _dz(sf, dx + nx * 1.0, dy + ny * 1.0, .05), step=2)
            ex, ey = dx + nx * 5.0, dy + ny * 5.0
            if _free(sf, ex, ey, 1.2) and _cls(sf, ex, ey) in ("grass", "yard", "bare"):
                g = Polygon([(dx - tx * .8 + nx * 1.6, dy - ty * .8 + ny * 1.6),
                             (dx + tx * .8 + nx * 1.6, dy + ty * .8 + ny * 1.6),
                             (dx + tx * .8 + nx * 7.5, dy + ty * .8 + ny * 7.5),
                             (dx - tx * .8 + nx * 7.5, dy - ty * .8 + ny * 7.5)])
                m.drape("soil", g, _dz(sf, dx + nx * 4.5, dy + ny * 4.5, .03), step=2)
    # ---- clothes lines on the grass courts, far from blocks, walls and lanes
    grass = sf.get("grass")
    bld = sf.get("building")
    if grass is not None and bld is not None:
        x0, y0, x1, y1 = D.cells[cell]["bounds"]
        spots = []
        for gx in range(int(x0) + 4, int(x1), 6):
            for gy in range(int(y0) + 4, int(y1), 6):
                pt = Point(gx, gy)
                if not shapely.covers(grass, pt) or not shapely.distance(bld, pt) > 7.0:
                    continue
                if not _free(sf, gx, gy, 1.2):
                    continue
                spots.append((gx, gy))
        r.shuffle(spots)
        chosen = []
        for s in spots:
            if all(math.dist(s, c) > 45 for c in chosen):
                chosen.append(s)
            if len(chosen) == 3:
                break
        for sx, sy in chosen:
            ang = r.uniform(0, math.pi)
            ax, ay = math.cos(ang) * 6.0, math.sin(ang) * 6.0
            p1, p2 = (sx - ax, sy - ay), (sx + ax, sy + ay)
            if not (_free(sf, *p1, 1.0) and _free(sf, *p2, 1.0) and _free(sf, sx, sy, 1.2)):
                continue
            z1, z2 = ground(*p1), ground(*p2)
            m.tube("metal_dark", [(p1[0], p1[1], z1 - .1), (p1[0], p1[1], z1 + 2.0)], .045, 6, "#3c3e42")
            m.tube("metal_dark", [(p2[0], p2[1], z2 - .1), (p2[0], p2[1], z2 + 2.0)], .045, 6, "#3c3e42")
            for dz in (1.85, 1.55):
                m.tube("metal_dark", [(p1[0], p1[1], z1 + dz), (p2[0], p2[1], z2 + dz - .12)], .012, 4)


def place(cell):
    sf = surfaces(cell)
    for bid in BLOCKS[:4]:
        b = D.by_id.get(bid)
        if not b:
            continue
        for dx, dy, tx, ty, nx, ny in _doors(b)[:1]:
            x, y = dx + nx * 2.6 + tx * 1.6, dy + ny * 2.6 + ty * 1.6
            if not _free(sf, x, y, .6) or _cls(sf, x, y) not in ("grass", "yard", "pavement", "path_paved"):
                continue
            z = float(ground(x, y)) + DZ.get(_cls(sf, x, y), 0.0)
            yield "furniture/bike_rack", x, y, z, math.degrees(math.atan2(ty, tx)), 1.0