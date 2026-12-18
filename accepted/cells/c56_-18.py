"""c56_-18, Gorublyane centre: the old village core between the new streets.

Low family houses of 1950-2006 with tile roofs, side yards, sheds and a dirt
track to the south-east. What the generic modules leave empty here: the worn
earth paths people actually take from the pavement to every front door, the
little flower beds beside them, clothes lines in the yards, low front fences
on the plots that stand back from the road, gravel aprons in front of the
garage sheds, and a bench or two on the green path to the west.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box, Wall
from ks import roads as R

PATH_DZ = .07            # worn earth path lies 7 cm over the terrain, grass is at 6
PATH_W = 1.25
FENCE_OFF = 1.8          # fence line this far beyond the carriageway edge
FLOWERS = ["#b04a4a", "#c9a13b", "#d8d3c8", "#7a5aa0", "#c96a3b", "#a83a5a", "#c2b04a"]
CLOTH = ["#d8d4c6", "#a8b0b8", "#c9b8a8", "#8a94a0"]


def _dbl(m, mat, A, B, C, D, color=None):
    """Double-sided quad."""
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    """One flower clump: two crossed double-sided quads (copied from ground/areas)."""
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z),
             (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _roads(cell):
    """Every street whose line passes near this cell, including the ones named in
    the next cell over - the village houses here face roads that start elsewhere."""
    bx = cell_box(cell).buffer(40)
    out = []
    for r in D.roads:
        k = r["kind"]
        if k in ("residential", "track", "path", "footway", "service", "unclassified", "living_street"):
            ln = LineString([p[:2] for p in r["pts"]])
            if ln.intersects(bx): out.append((r, ln, float(r.get("width") or 3.0), k))
    return out


def _door(b):
    """(point, along-dir, outward-normal) of the front door the house module draws."""
    e = b.main_edge() or {}
    i = e.get("i")
    if i is None: return None
    ring = b.ring
    p = np.asarray(ring[i], float); q = np.asarray(ring[(i + 1) % len(ring)], float)
    L = float(np.hypot(*(q - p))) or 1e-9
    d = (q - p) / L; nrm = np.array([d[1], -d[0]])
    n = max(1, round(L / (3.4 + .8 * min(1, max(0, (b.area - 160) / 120)))))
    s = L / n
    du = (n // 2) * s + (s - 1.0) / 2 if n >= 3 else L / 2 - .5
    return p + d * (du + .5), d, nrm, L


def build(cell, m, lod):
    rs = _roads(cell)
    if not rs: return
    bx = cell_box(cell).buffer(1.4)
    blds = D.in_cell("buildings", cell)
    hs = shapely.union_all([b.poly() for b in blds]) if blds else Point(1e7, 1e7)
    shapely.prepare(hs)
    # traffic lanes exactly as the checker defines them, so nothing we add stands in one
    near = shapely.box(*cell_box(cell).bounds).buffer(30)
    drv = [r for r in R.drivable() if not r["tunnel"] and not r["bridge"] and R.line(r).intersects(near)]
    lane_u = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2) for r in drv] or [Point(1e7, 1e7)])
    shapely.prepare(lane_u)
    for b in blds:
        r = rng(b.id, "yard")
        dr = _door(b)
        if dr is None: continue
        door, d, nrm, L = dr
        door = np.asarray(door, float)
        # nearest road line and the point on it
        best = None
        for ro, ln, w, k in rs:
            sp = ln.interpolate(ln.project(Point(door)))
            dist = float(sp.distance(Point(door)))
            if best is None or dist < best[0]: best = (dist, ln, w, k, sp)
        dist, ln, w, k, sp = best
        spn = np.array([sp.x, sp.y], float)
        vv = np.array([door[0] - sp.x, door[1] - sp.y])
        vl = float(np.hypot(*vv)) or 1e-9
        if vl < .5: continue
        u = vv / vl
        # worn path: from beyond the pavement to the door, never over the carriageway
        if dist > 30: continue
        start = spn + u * (w / 2 + 1.5)
        end = door + nrm * .25
        mid = (start + end) / 2 + np.array([-u[1], u[0]]) * r.uniform(-.6, .6)
        strip = LineString([start, mid, end]).buffer(PATH_W / 2, cap_style=1, join_style=1)
        strip = strip.intersection(bx).difference(hs).difference(lane_u)
        if not strip.is_empty:
            m.drape("soil", strip, PATH_DZ, 2.0)
        if lod: continue
        # flower bed beside the door
        if r.random() < .62 and dist > 3:
            side = 1 if r.random() < .5 else -1
            c = door + d * (side * (1.5 + r.uniform(0, 1.2))) + nrm * (0.8 + r.uniform(0, .5))
            bl = 2.0 + r.uniform(0, .8); bd = .9
            rect = shapely.affinity.rotate(Polygon([(c[0] - bl / 2, c[1] - bd / 2), (c[0] + bl / 2, c[1] - bd / 2),
                                                    (c[0] + bl / 2, c[1] + bd / 2), (c[0] - bl / 2, c[1] + bd / 2)]),
                                           math.degrees(math.atan2(d[1], d[0])), origin=(c[0], c[1]))
            rect = rect.intersection(bx).difference(hs).difference(lane_u)
            if not rect.is_empty and rect.area > 1:
                m.drape("soil", rect, PATH_DZ, 1.5)
                x0, y0, x1, y1 = rect.bounds
                for _ in range(int(rect.area * 2.2)):
                    cx, cy = r.uniform(x0, x1), r.uniform(y0, y1)
                    if not rect.contains(Point(cx, cy)): continue
                    _clump(m, cx, cy, ground(cx, cy) + PATH_DZ, r.uniform(.4, .7), r.uniform(.2, .38), r.choice(FLOWERS))
        # clothes line in the yard
        if r.random() < .4:
            pos = door + nrm * (3.2 + r.uniform(0, 2.0)) + d * (r.choice([-1, 1]) * (2.5 + r.uniform(0, 3)))
            corners = [pos + d * a + nrm * b for a in (-1.6, 1.6) for b in (-.55, .05)]
            if all(bx.contains(Point(*q)) for q in corners) and not hs.contains(Point(pos)) and not R.in_lane(pos[0], pos[1]):
                z0 = ground(pos[0], pos[1])
                for s in (-1.6, 1.6):
                    px, py = pos[0] + d[0] * s, pos[1] + d[1] * s
                    m.tube("metal", [[px, py, z0], [px, py, z0 + 2.0]], .035, 5)
                m.tube("metal", [[pos[0] - d[0] * 1.6, pos[1] - d[1] * 1.6, z0 + 1.95],
                                 [pos[0] + d[0] * 1.6, pos[1] + d[1] * 1.6, z0 + 1.95]], .008, 4)
                for s in (-.8, .3):
                    cc = r.choice(CLOTH)
                    a = [pos[0] + d[0] * s, pos[1] + d[1] * s, z0 + 1.9]
                    bpt = [pos[0] + d[0] * (s + .75), pos[1] + d[1] * (s + .75), z0 + .75]
                    _dbl(m, "fabric", [a[0], a[1], a[2]], [bpt[0], bpt[1], bpt[2]],
                         [bpt[0] - nrm[0] * .5, bpt[1] - nrm[1] * .5, bpt[2]], [a[0] - nrm[0] * .5, a[1] - nrm[1] * .5, a[2]], cc)
        # low front fence on plots that stand back from the road
        if dist > w / 2 + FENCE_OFF + .8 and r.random() < .8:
            s0 = ln.project(sp); s1 = ln.project(Point(spn + u * 2))
            a = ln.interpolate(s0); bb = ln.interpolate(s1)
            tv = np.array([bb.x - a.x, bb.y - a.y]); tl = float(np.hypot(*tv))
            t = tv / tl if tl > .5 else None   # clamped projection: no road direction here
            if t is not None:
                c = spn + u * (w / 2 + FENCE_OFF)
                half = min(13, L / 2 + 3.5)
                gu = float((door[0] - c[0]) * t[0] + (door[1] - c[1]) * t[1])
                segs = [(-half, gu - 1.0), (gu + 1.0, half)]
                wooden = r.random() < .45
                for a0, b0 in segs:
                    if b0 - a0 < .8: continue
                    p1 = c + t * a0; p2 = c + t * b0
                    lnseg = float(np.hypot(*(p2 - p1)))
                    if lnseg < .3: continue
                    fit = LineString([p1, p2]).intersection(bx)
                    if fit.is_empty: continue
                    fc = list(fit.coords)
                    p1 = np.array(fc[0]); p2 = np.array(fc[-1])
                    lnseg = float(np.hypot(*(p2 - p1)))
                    if lnseg < .3 or lane_u.intersects(LineString([p1, p2])): continue
                    ang = math.degrees(math.atan2(t[1], t[0]))
                    zc = ground((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
                    if wooden:
                        m.box("wood", ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, zc + .55), (lnseg, .06, 1.15), ang, r.choice(["#8a7a62", "#9a8a70", "#7d6f5a"]))
                    else:
                        npost = max(2, int(lnseg / 2.6) + 1)
                        for k2 in range(npost):
                            pp = p1 + t * (lnseg * k2 / (npost - 1))
                            m.box("concrete", (pp[0], pp[1], zc + .45), (.07, .07, .95), ang, "#a5a099")
                        for hz in (.55, .9):
                            m.tube("metal", [[p1[0], p1[1], zc + hz], [p2[0], p2[1], zc + hz]], .012, 4)
        # gravel apron in front of sheds and garages
        if b.kind in ("shed", "service") or (b.levels <= 1 and b.area < 70):
            c = door + nrm * 1.5
            ap = shapely.affinity.rotate(Polygon([(c[0] - 2, c[1] - 1.4), (c[0] + 2, c[1] - 1.4),
                                                  (c[0] + 2, c[1] + 1.4), (c[0] - 2, c[1] + 1.4)]),
                                         math.degrees(math.atan2(d[1], d[0])), origin=(c[0], c[1])).intersection(bx).difference(lane_u)
            if not ap.is_empty: m.drape("gravel", ap, .05, 2.0)


def place(cell):
    """Benches on the green path to the west, bins where people stop."""
    rs = _roads(cell)
    bx = cell_box(cell).buffer(-4)
    out = []
    # benches only on path pieces that really run through this cell, longest first
    pieces = []
    for r, ln, w, k in rs:
        if k not in ("path", "footway"): continue
        part = ln.intersection(bx)
        if part.is_empty: continue
        if part.geom_type == "MultiLineString": part = max(part.geoms, key=lambda g: g.length)
        if part.length < 15: continue
        pieces.append(part)
    pieces.sort(key=lambda g: -g.length)
    for part in pieces:
        if len(out) >= 3: break
        for t, side in ((.3, 1), (.7, -1)):
            if len(out) >= 3: break
            p = part.interpolate(t * part.length)
            a = part.interpolate(max(0, t * part.length - 1)); bpt = part.interpolate(min(part.length, t * part.length + 1))
            tan = np.array([bpt.x - a.x, bpt.y - a.y]); tan /= (np.hypot(*tan) or 1)
            nrm = np.array([-tan[1], tan[0]])
            pos = np.array([p.x, p.y]) + nrm * side * 1.5
            if not bx.contains(Point(pos)) or R.in_lane(pos[0], pos[1]): continue
            if any((pos[0] - q[1]) ** 2 + (pos[1] - q[2]) ** 2 < 100 for q in out): continue
            rot = math.degrees(math.atan2(p.y - pos[1], p.x - pos[0]))
            out.append(("furniture/bench", float(pos[0]), float(pos[1]), float(ground(pos[0], pos[1])), rot, 1.0))
    for x, y in ((9503.5, -5036.5), (9486.5, -5125.5)):
        pos = R.push_out(x, y)
        if not pos or R.in_lane(pos[0], pos[1]): continue
        out.append(("furniture/bin_steel", float(pos[0]), float(pos[1]), float(ground(pos[0], pos[1])), 0.0, 1.0))
    return out
