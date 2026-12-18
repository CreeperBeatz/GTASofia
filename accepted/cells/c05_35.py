"""Streets and courtyards of c05_35: a village quarter of Moderno predgradie.

What the generic modules leave empty here: every plot is open lawn up to the house.
Real Bulgarian village streets have a low front fence on the plot line (weathered
boards, concrete posts with wire, or a 1 m plaster/brick wall with a coping),
a gate where the worn path meets the street, and the worn path itself from gate to
front door. This file draws those: fences along the street front of the houses,
dirt or concrete-slab paths, a couple of benches and bins by the shops.
Nothing goes into a traffic lane; heights come from ground(x, y).
"""
import math
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, cell_box, surfaces
from ks import roads as R

CELL = "c05_35"

WOOD = ["#8a7a63", "#7d6f58", "#948468", "#6f6350", "#a08c6a", "#857358"]   # sun-bleached boards
WALLP = ["#cfc8b8", "#c4bda9", "#d6d0c0", "#c9b896", "#d3b49c"]             # faded plot walls
BRICKW = "#a87e64"
CONCPOST = "#a9a49a"
WIRE = "#66686a"
PATH_SLAB = "#b9b5aa"
GATE_W = 3.0          # gap in the fence for the path (2.2 for low walls)
EXT = 1.5             # fence extends this far past the house edge

def _house(b):
    """Houses and small co-op blocks that get a plot fence; shops and sheds do not."""
    if b.kind in ("house", "apartments") and b.area >= 35: return True
    if b.kind == "yes" and b.area >= 35 and b.levels <= 2: return True
    return False

def _front_edge(b):
    """Free edge closest to a street, with its outward normal."""
    best = None
    for e in b.edges or []:
        if e["party"] >= .5: continue
        d = e.get("road_dist")
        if d is None or d > 30: continue
        if best is None or d < best[0]: best = (d, e)
    if best is None: return None
    e = best[1]
    p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return mid, tuple(e["normal"]), p, q

def _fence_offset(mid, n, sf, roads_near):
    """Distance from the house edge outwards to the fence line.
    March over the mapped surfaces: stop just behind the pavement, or just behind
    the carriageway edge where there is no pavement. Fallback: nearest road line."""
    hit = None
    cw = sf.get("carriageway")
    for t in np.arange(1.0, 22.0, 0.4):
        if cw and cw.contains(Point(mid[0] + n[0] * t, mid[1] + n[1] * t)):
            hit = t; break
    if hit is None:
        best = None
        for rd in roads_near:
            ln = LineString([p[:2] for p in rd["pts"]])
            d = ln.distance(Point(mid))
            if d < 24 and (best is None or d < best[0]): best = (d, rd.get("width", 6))
        if best is None: return None
        return max(2.0, best[0] - best[1] / 2 - 1.1)       # never into the lane
    t1 = hit
    while t1 > hit - 6.0:                                   # walk back over the pavement band
        pt = Point(mid[0] + n[0] * t1, mid[1] + n[1] * t1)
        if sf.get("pavement") and sf["pavement"].contains(pt): t1 -= 0.4
        else: break
    return t1 - 0.45 if t1 < hit - 0.5 else hit - 0.9

def _segs(line, gate, gate_w):
    """Split a LineString at the gate: pieces left and right of the gap."""
    L = line.length
    if L < 2.0: return []
    s = line.project(gate)
    s0, s1 = max(0.0, s - gate_w / 2), min(L, s + gate_w / 2)
    out = []
    if s0 > 0.05: out.append(shapely.ops.substring(line, 0, s0))
    if s1 < L - 0.05: out.append(shapely.ops.substring(line, s1, L))
    return [g for g in out if g.length > 0.4]

def _shade(c, k):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    f = (lambda x: min(255, round(x + (255 - x) * k))) if k > 0 else (lambda x: max(0, round(x * (1 + k))))
    return "#" + "".join(f"{f(x):02x}" for x in v)

def _fence(m, seg, kind, col, r, gate):
    """One fence piece: boards / posts+wire / low wall with coping. gate = (x, y)."""
    pts = np.asarray(seg.coords)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(*(b - a))
        if L < 0.15: continue
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        za, zb = ground(*a), ground(*b)
        if kind == "wall":
            h, t = 1.05 + 0.1 * r.random(), 0.24
            nx, ny = -math.sin(ang) * t / 2, math.cos(ang) * t / 2
            p0 = [a - np.array([nx, ny]), b - np.array([nx, ny])]
            p1 = [a + np.array([nx, ny]), b + np.array([nx, ny])]
            for side, z0, z1 in ((p0, za, za), (p1, zb, zb)):
                m.quad("plaster", (*side[0], z0), (*side[1], z1), (*side[1], z1 + h), (*side[0], z0 + h), color=col)
            m.quad("plaster", (*p0[0], za + h), (*p0[1], zb + h), (*p1[1], zb + h), (*p1[0], za + h), color=_shade(col, .18))
            continue
        h = 1.62 if kind == "plank" else 1.35
        if kind == "plank":
            t = 0.05
            nx, ny = -math.sin(ang) * t / 2, math.cos(ang) * t / 2
            for sgn in (1, -1):
                A = (a[0] + sgn * nx, a[1] + sgn * ny); B = (b[0] + sgn * nx, b[1] + sgn * ny)
                m.quad("wood", (*A, za), (*B, zb), (*B, zb + h), (*A, za + h), color=col)
        else:
            for z in (0.45, 0.8, 1.1, 1.35):                # four strands of wire
                m.quad("metal_dark", (*a, za + z), (*b, zb + z), (*b, zb + z + .045), (*a, za + z + .045), color=WIRE)
        npost = max(1, round(L / 2.8))
        for k in range(npost + 1):
            f = k / npost
            px, py = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            if math.hypot(px - gate[0], py - gate[1]) < GATE_W / 2 + 0.25: continue   # posts of the gate itself
            z = za + (zb - za) * f
            w = 0.11 if kind == "plank" else 0.09
            m.box("concrete", (px, py, z + (h + .12) / 2), (w, w, h + .12), color=CONCPOST if kind == "wire" else _shade(col, -.25))

def build(cell, m, lod):
    if cell != CELL: return
    bs = [b for b in D.buildings if b.cell == cell and _house(b)]
    sf = surfaces(cell)
    bb = cell_box(cell).bounds
    clip = sbox(bb[0] + .7, bb[1] + .7, bb[2] - .7, bb[3] - .7)
    roads_near = [r for r in D.in_cell("roads", cell)
                  if r.get("kind") in ("residential", "service", "unclassified", "tertiary", "primary", "secondary")]
    # everything that must stay clear: car lanes (a bit wider than the checker's) and building footprints
    near = sbox(*bb).buffer(30)
    lane_bad = shapely.union_all([LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 + .25, cap_style=2)
                                  for r in D.roads if r.get("kind") in R.DRIVE and not r.get("tunnel") and not r.get("bridge")
                                  and LineString([p[:2] for p in r["pts"]]).intersects(near)])
    house_bad = shapely.union_all([b.poly().buffer(-.25) for b in D.buildings if b.poly().intersects(near)])
    shapely.prepare(lane_bad); shapely.prepare(house_bad)
    clear = shapely.union_all([lane_bad, house_bad])
    for b in bs:
        r = rng(b.id, "fence")
        fe = _front_edge(b)
        if fe is None: continue
        mid, n, p, q = fe
        off = _fence_offset(mid, n, sf, roads_near)
        if off is None or off < 2.0: continue
        a = (p[0] + n[0] * off, p[1] + n[1] * off)
        bpt = (q[0] + n[0] * off, q[1] + n[1] * off)
        L = math.hypot(bpt[0] - a[0], bpt[1] - a[1])
        if L < 3.0: continue
        ux, uy = (bpt[0] - a[0]) / L, (bpt[1] - a[1]) / L
        a = (a[0] - ux * EXT, a[1] - uy * EXT); bpt = (bpt[0] + ux * EXT, bpt[1] + uy * EXT)
        line = LineString([a, bpt]).intersection(clip)
        if line.is_empty: continue
        if line.geom_type == "MultiLineString": line = max(line.geoms, key=lambda g: g.length)
        cx, cy = b.centre
        gate = line.interpolate(line.project(Point(cx, cy)))
        kind = r.choices(["plank", "wire", "wall"], [.38, .42, .20])[0]
        col = r.choice(WOOD if kind == "plank" else (WALLP if r.random() < .75 else [BRICKW]))
        gw = 2.2 if kind == "wall" else GATE_W
        for seg in _segs(line, gate, gw):
            seg = seg.difference(clear)
            if seg.is_empty: continue
            if seg.geom_type != "LineString":
                seg = max(seg.geoms, key=lambda g: g.length)
            if seg.length < 0.4: continue
            _fence(m, seg, kind, col, r, (gate.x, gate.y))
            if lod == 0:                                    # two heavier posts at the gate
                for s in (seg.coords[0], seg.coords[-1]):
                    if math.hypot(s[0] - gate.x, s[1] - gate.y) < gw / 2 + 0.3:
                        if kind == "plank":
                            m.box("wood", (s[0], s[1], ground(*s) + .95), (.14, .14, 1.9), color=_shade(col, -.35))
                        else:
                            m.box("concrete", (s[0], s[1], ground(*s) + .8), (.15, .15, 1.6), color=_shade(CONCPOST, -.1))
        # worn path: gate -> front of the house, on soil or old slabs
        poly = Polygon(b.ring)
        hp = poly.exterior.interpolate(poly.exterior.project(Point(gate.x, gate.y)))
        d = math.hypot(hp.x - gate.x, hp.y - gate.y)
        if d > 1.2:
            ux2, uy2 = (gate.x - hp.x) / d, (gate.y - hp.y) / d
            start = (gate.x - ux2 * .3, gate.y - uy2 * .3)
            end = (hp.x + ux2 * .8, hp.y + uy2 * .8)
            midp = ((start[0] + end[0]) / 2 + (.35 if r.random() < .5 else -.35),
                    (start[1] + end[1]) / 2 + (.35 if r.random() < .5 else -.35))
            strip = LineString([start, midp, end]).buffer(.55, cap_style=2).intersection(clip).difference(clear)
            if not strip.is_empty and strip.area > 1:
                slab = r.random() < .22
                m.drape("paving_slab" if slab else "gravel", strip, .03 if slab else .025, step=2.0,
                        color=PATH_SLAB if slab else None)
            # and the stub across the grass to the street edge, where people catch a ride
            away = (-ux2, -uy2)
            probe = LineString([(gate.x, gate.y), (gate.x + away[0] * 7, gate.y + away[1] * 7)])
            on_pave = sf.get("pavement") and sf["pavement"].intersects(Point(gate.x + away[0] * 1.5, gate.y + away[1] * 1.5).buffer(.8))
            hit = probe.intersection(lane_bad)
            if not on_pave and hit is not None and not hit.is_empty and hit.length > .8:
                s0, s1 = probe.project(hit.coords[0]), probe.project(hit.coords[-1])
                stub = LineString(probe.interpolate([min(s0, s1) + .15, max(s0, s1) - .35]).coords)
                stub = LineString(list(stub.coords)).buffer(.5, cap_style=2).intersection(clip).difference(clear)
                if not stub.is_empty and stub.area > .8:
                    m.drape("gravel", stub, .025, step=2.0)

def place(cell):
    """A bench and bins where people actually stand: by the two shops on 367-ma."""
    if cell != CELL: return
    sf = surfaces(cell)
    def z_at(x, y):
        for k in ("pavement", "path_paved", "steps", "cycleway"):
            if sf.get(k) and sf[k].contains(Point(x, y)): return ground(x, y) + .13
        return ground(x, y) + .06
    for x, y, rot in [(-640.5, 5487.5, 160), (-621.5, 5458.0, 250)]:    # benches by the shops
        p = R.push_out(x, y)
        if p: yield "furniture/bench_iron", p[0], p[1], z_at(*p), rot, 1.0
    for x, y in [(-641.0, 5488.0), (-619.5, 5460.0), (-652.0, 5493.0)]:
        p = R.push_out(x, y)
        if p: yield "furniture/bin_steel", p[0], p[1], z_at(*p), rng(f"c05_35 bin {x} {y}").random() * 360, 1.0