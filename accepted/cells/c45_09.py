"""c45_09 - ж.к. Христо Смирненски: panel slabs + Geo Milev houses + the Rogлец corner.

What the cell adds on top of the automatic ground/props:
  - worn dirt desire lines from every staircase door to the nearest paved surface
  - clothes lines strung across the grass courts behind the slab staircases
  - a gravel apron and bollards in front of the hardware shop and the pavilions
  - a couple of benches / bins the map data does not carry
All sizes in metres; everything sits on ground(x, y)."""
import math

import numpy as np
import shapely
from ks import D, ground, rng

# worn path: a little above the grass (0.06) but under the pavement (0.13) so it
# shows on lawns and hides under kerbs and slabs where they already are
PATH_DZ = .09
PATH_W = 1.5
SOIL = "#8a7c64"                       # trodden dirt, darker than the soil texture


def _ent_pts(b, kinds=("staircase",)):
    """World xy + outward normal of every mapped entrance / shop door of b."""
    out = []
    for e in (b.entrances or []) + (b.pois or []):
        if "edge" not in e or (kinds and e.get("kind") not in kinds and e["kind"] != "shop=hardware"):
            continue
        R = b.ring
        i = e["edge"]
        p, q = np.array(R[i], float), np.array(R[(i + 1) % len(R)], float)
        d = (q - p) / (np.linalg.norm(q - p) or 1)
        n = np.array(e.get("normal") or next((ed["normal"] for ed in b.edges if ed["i"] == i), d), float)
        out.append((p + d * e["at"], n, d))
    return out


def _ribbon(m, pts, w, dz, color):
    """One worn strip following pts, lying on the terrain."""
    z = [ground(x, y) + dz for x, y in pts]
    m.ribbon("soil", pts, w, z, color)


def _worn_paths(m, cell, bx):
    """Dirt desire lines from staircase doors to the paved network."""
    paved = None
    for k in ("pavement", "path_paved", "path_unpaved", "parking"):
        g = _surfaces.get(k)
        if g is not None and not g.is_empty:
            paved = g if paved is None else paved.union(g)
    if paved is None:
        return
    for b in D.in_cell("buildings", cell):
        for (pt, n, d) in _ent_pts(b):
            x, y = pt + n * 1.1
            if not (bx[0] < x < bx[2] and bx[1] < y < bx[3]):
                continue
            a = shapely.geometry.Point(x, y)
            near = shapely.ops.nearest_points(a, paved)[1]
            L = a.distance(near)
            if L < 2.5 or L > 40:
                continue
            r = rng(b.id, round(x, 1), round(y, 1), "path")
            # a couple of kinks: nobody walks a straight line across a lawn
            A = np.array([a.x, a.y])
            N = np.array([near.x, near.y])
            mid = [tuple(A + (N - A) * f + np.array([r.uniform(-1.2, 1.2), r.uniform(-1.2, 1.2)]))
                   for f in (.35, .7)]
            pts = [(A[0], A[1])] + mid + [(N[0], N[1])]
            _ribbon(m, pts, PATH_W + r.uniform(-.2, .3), PATH_DZ, SOIL)


_surfaces = {}


def _lane(bx):
    """Drivable-lane polygons, same buffers as the checker (ks/cli.py)."""
    import shapely
    from ks import roads as RO
    near = shapely.box(*bx).buffer(30)
    g = shapely.union_all([RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                           for r in RO.drivable()
                           if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
                          or [shapely.Point(1e7, 1e7)])
    shapely.prepare(g)
    return g


def _clothes_line(m, a, b, r, hung):
    """Two poles, two sagging lines and a few hung cloths between them."""
    ga, gb = ground(*a), ground(*b)
    for (x, y), gz in ((a, ga), (b, gb)):
        m.tube("metal_dark", [(x, y, gz - .05), (x, y, gz + 2.3)], .045, 5, "#8b8781")
    for h, zt in ((0.0, 2.24), (1.0, 1.92)):
        pts = []
        for i in range(5):
            f = i / 4
            x = a[0] + (b[0] - a[0]) * f
            y = a[1] + (b[1] - a[1]) * f
            z = ga + (gb - ga) * f + zt - .16 * math.sin(math.pi * f)
            pts.append((x, y, z))
        m.tube("metal_dark", pts, .012, 3, "#6d6a66", caps=False)
        for k in range(r.randint(3, 5)):                            # cloths on this line
            f = r.uniform(.12, .88)
            if any(abs(f - q) < .13 for q in hung):
                continue
            i = min(3, int(f * 4))
            p0, p1 = pts[i], pts[i + 1]
            u = np.array(p1) - np.array(p0)
            u[2] = 0
            u = u / (np.linalg.norm(u) or 1)
            ang = math.degrees(math.atan2(u[1], u[0]))
            cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            cz = (p0[2] + p1[2]) / 2 - r.uniform(.5, .62)
            w = r.uniform(.7, 1.15)
            col = r.choice(("#d8d5cc", "#b9c4cf", "#c9b8a8", "#8fa0a8", "#d3c9b0", "#a8b0a0"))
            m.box("fabric", (cx, cy, cz), (w, .03, r.uniform(.9, 1.2)), ang, col)
            hung.append(f)


def build(cell, m, lod):
    if lod > 0:
        return                                                   # far away the dirt is invisible
    bx = D.cells[cell]["bounds"]
    global _surfaces
    from ks import surfaces as _sf
    _surfaces = _sf(cell)
    _worn_paths(m, cell, bx)
    r = rng(cell, "court")
    lane_m = _lane(bx).buffer(.4)                    # keep poles and cloths off the roadway
    # clothes lines in the grass courts north of the slab staircases
    for bid in ("w166204829", "w166205060", "w166205866"):
        b = D.by_id.get(bid)
        if not b:
            continue
        for (pt, n, d) in _ent_pts(b)[:2]:
            c = pt + n * r.uniform(7, 10)
            a, b2 = c - d * r.uniform(8, 12), c + d * r.uniform(8, 12)
            if not all(bx[0] + 2 < p[0] < bx[2] - 2 and bx[1] + 2 < p[1] < bx[3] - 2 for p in (a, b2)):
                continue
            if any(lane_m.contains(shapely.geometry.Point(p[0], p[1])) for p in (a, c, b2)):
                continue
            hung = []
            _clothes_line(m, tuple(a), tuple(b2), rng(bid, "line", round(pt[0], 1)), hung)
    # gravel apron in front of the hardware pavilion (its mapped shop door)
    b = D.by_id.get("w305855186")
    if b:
        for (pt, n, d) in _ent_pts(b, kinds=(None,)):
            q0 = pt + n * .2 - d * 5
            q1 = pt + n * 5.5 - d * 5
            q2 = pt + n * 5.5 + d * 5
            q3 = pt + n * .2 + d * 5
            poly = shapely.geometry.Polygon([q0, q1, q2, q3])
            m.drape("gravel", poly, .05, 3.0)
            break


def place(cell):
    """Benches and bins the map data leaves out."""
    z = lambda x, y: ground(x, y) + .13
    yield "furniture/bench", 7206.5, 354.6, ground(7206.5, 354.6) + .06, 8, 1.0
    yield "furniture/bench", 7212.0, 361.5, ground(7212.0, 361.5) + .06, 175, 1.0
    yield "furniture/bin_steel", 7394.6, 204.2, z(7394.6, 204.2), 20, 1.0
    yield "furniture/bin_steel", 7377.6, 228.4, ground(7377.6, 228.4) + .06, 140, 1.0
    for i, (x, y, rot) in enumerate(((7265.5, 268.5, 90), (7267.1, 268.5, 90))):
        yield "furniture/container", x, y, ground(x, y) + .06, rot, 1.0
    yield "furniture/trashbag", 7264.2, 269.8, ground(7264.2, 269.8) + .06, 30, 1.0
    for i in range(3):                                            # bollards before the shop apron
        x, y = 7348.5 + i * 2.2, 303.5 + i * .4
        yield "furniture/bollard", x, y, ground(x, y) + .05, 0, 1.0