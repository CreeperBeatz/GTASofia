"""Cell c-2_-1 - Gardova glava East: front-yard life along Preki pat, Pelister, Madara and the blvd.

What the streets here really have (photos + the survey): low front gardens between pavement and
house, wooden/metal picket fences with a gap where the worn footpath meets the gate, clothes
lines in the garden strip, small fenced veg plots where the garden is deep, a booth and
bollards at the Sirius car park, benches under the plane trees by the Madara gravel road.

build():  lod 0 only - fences, worn dirt paths, clothes lines, veg plots, car-park booth.
place():  benches under the NW trees, bins by the Sirius booth, bollards at the car park edge.
"""
from ks import D, Wall, ground, rng, surfaces
from ks import roads as R
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
import math

# ---- named sizes (m) --------------------------------------------------------
FENCE_H = {"wood": 1.10, "metal": 1.20, "panel": 0.95}   # fence top above ground
POST_W = 0.09                                            # fence post section
RAIL_H = 0.06                                            # rail board height
GATE_W = 1.4                                             # gap in the fence at the footpath
FENCE_BACK = 0.35                                        # fence stands this far off the pavement edge
SPRING = 0.05                                            # how deep the posts sit in the grass
CL_H = 2.15                                              # clothes-line pole height
VEG_W, VEG_L = 4.0, 5.5                                  # veg plot size
VEG_H = 0.85                                             # veg plot fence height
BOOTH = (2.4, 2.0, 2.75)                                 # car-park booth sx, sy, h
SOIL_DZ = 0.09                                           # worn path above terrain (grass is 0.06)

WOOD = "#8a6f52"       # sun-weathered fence boards
WOOD2 = "#9c8465"
METAL = "#5d6165"
PANEL = "#a9a49a"      # precast panel fence
RAILC = "#7d6650"

# houses that get a front-yard fence (addressed, pavement close enough, not a shop/utility)
FENCED = ["w353242326", "w430867175", "w313024905", "w313024880", "w313024861", "w313024848",
          "w313024845", "w1312495287", "w313024838", "w430867121", "w1312495286", "w313024853",
          "w313024980", "w313024885", "w313024869"]


def _lane_union(near):
    return unary_union([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                       for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                       and R.line(r).intersects(near)] or [Point(1e7, 1e7)])


def _free_spans(line, lane, step=.5):
    """Contiguous stretches of a LineString that stay out of the traffic lane."""
    pts = [line.interpolate(t, normalized=True) for t in
           [i / max(1, int(line.length / step)) for i in range(int(line.length / step) + 1)]]
    n = len(pts); free = [not lane.contains(p) for p in pts]
    spans, i = [], 0
    while i < n:
        if free[i]:
            j = i
            while j + 1 < n and free[j + 1]: j += 1
            if j > i: spans.append((pts[i], pts[j]))
            i = j + 1
        else: i += 1
    return spans


def _fence_run(m, p, q, kind, zbase, r, gate=None):
    """Posts + rails (wood/metal) or solid panels (panel) from p to q, both (x, y). gate: (t0, t1) normalised gap."""
    L = math.dist(p, q)
    if L < .8: return
    dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    ang = math.degrees(math.atan2(dy, dx))
    H = FENCE_H[kind]
    def at(t): return (p[0] + dx * t, p[1] + dy * t)
    segs = [(0.0, L)]
    if gate: segs = [(0.0, gate[0] * L), (gate[1] * L, L)]
    for a, b in segs:
        if b - a < .5: continue
        n = max(1, round((b - a) / 2.4))
        for i in range(n + 1):
            t = a + (b - a) * i / n
            x, y = at(t)
            if kind == "panel":
                m.box("concrete", (x, y, zbase + H / 2 - SPRING), (POST_W * 1.6, POST_W * 1.6, H + SPRING), ang, PANEL)
            else:
                m.box("wood", (x, y, zbase + H / 2 - SPRING), (POST_W, POST_W, H + SPRING), ang,
                      WOOD if r.random() < .7 else WOOD2)
        if kind == "panel":
            cx, cy = at((a + b) / 2)
            m.box("concrete", (cx, cy, zbase + H - .09 - SPRING), (b - a, .06, .18), ang, "#9d988e")
        elif kind == "wood":
            for h in (.42, .82):
                cx, cy = at((a + b) / 2)
                m.box("wood", (cx, cy, zbase + h), (b - a, .035, RAIL_H), ang, RAILC)
        else:  # metal: one top rail
            cx, cy = at((a + b) / 2)
            m.box("metal_dark", (cx, cy, zbase + H - .05), (b - a, .03, .05), ang, METAL)


def build(cell, m, lod):
    if lod != 0: return                      # nothing at distance: the houses say enough
    bx = D.cells[cell]["bounds"]
    near = box(*bx).buffer(25)
    lane = _lane_union(near)
    blk = unary_union([lane] + [Polygon(b["ring"]).buffer(.25) for b in D.in_cell("buildings", cell)])
    S = surfaces(cell)
    pv = S.get("pavement")
    if pv is None: return
    pv_parts = list(pv.geoms) if pv.geom_type == "MultiPolygon" else [pv]

    for bid in FENCED:
        b = D.by_id.get(bid)
        if not b or b["cell"] != cell: continue
        r = rng(bid, "fence")
        P = Polygon(b["ring"])
        if P.distance(unary_union(pv_parts)) < .8: continue        # pavement touches the house: no garden strip
        # pavement edge closest to this house
        best = None
        for G in pv_parts:
            co = list(G.exterior.coords)
            for i in range(len(co) - 1):
                p, q = co[i], co[i + 1]
                mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                d = P.distance(Point(mid))
                if d > 12: continue
                L = math.dist(p, q)
                score = d - .002 * L                                # the edge nearest the house wins
                if best is None or score < best[0]: best = (score, p, q, mid, d)
        if best is None: continue
        _, p, q, mid, d = best
        if math.dist(p, q) < 3: continue
        # fence line: the pavement edge, pushed FENCE_BACK towards the house
        L = math.dist(p, q)
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        toH = Point(P.centroid)
        sgn = -1 if (toH.x - mid[0]) * dy - (toH.y - mid[1]) * dx >= 0 else 1
        nx, ny = -dy * sgn, dx * sgn                               # the edge normal that points at the house
        f0 = (p[0] + nx * FENCE_BACK, p[1] + ny * FENCE_BACK)
        f1 = (q[0] + nx * FENCE_BACK, q[1] + ny * FENCE_BACK)
        # clip to the house frontage: project the outline onto the fence direction
        us = []
        for x, y in P.exterior.coords:
            t = (x - f0[0]) * dx + (y - f0[1]) * dy
            if -.5 < t < L + .5: us.append(t)
        if not us: continue
        a, bnd = min(us) + 1.0, max(us) - 1.0
        if bnd - a < 2.5: continue
        a, bnd = max(a, .3), min(bnd, L - .3)
        line = LineString([(f0[0] + dx * a, f0[1] + dy * a), (f0[0] + dx * bnd, f0[1] + dy * bnd)])
        spans = _free_spans(line, blk)
        if not spans: continue
        # keep the span that contains the house projection
        th = (toH.x - line.coords[0][0]) * dx + (toH.y - line.coords[0][1]) * dy
        sp = min(spans, key=lambda s: abs((s[0].x - line.coords[0][0]) * dx + (s[0].y - line.coords[0][1]) * dy - th))
        p0, p1 = sp
        x0, y0, x1, y1 = p0.x, p0.y, p1.x, p1.y
        if math.dist((x0, y0), (x1, y1)) < 2.5: continue
        kind = r.choice(["wood", "wood", "wood", "metal", "panel"])
        zbase = float(ground(x0, y0))
        # worn footpath from the house to the fence, then the gate gap where it lands
        hp = min(P.exterior.coords, key=lambda c: math.dist(c, ((x0 + x1) / 2, (y0 + y1) / 2)))
        path = LineString([hp, ((x0 + x1) / 2, (y0 + y1) / 2)])
        m.drape("soil", path.buffer(.55, cap_style=2), SOIL_DZ, color="#8f8069")
        gate = None
        t_gate = path.length and ((hp[0] - x0) * (x1 - x0) + (hp[1] - y0) * (y1 - y0)) / math.dist((x0, y0), (x1, y1)) ** 2
        if t_gate is not None and .08 < t_gate < .92:
            g = GATE_W / 2 / math.dist((x0, y0), (x1, y1))
            gate = (max(0, t_gate - g), min(1, t_gate + g))
        _fence_run(m, (x0, y0), (x1, y1), kind, zbase, r, gate)

        # clothes line in the garden strip for some houses
        if r.random() < .45:
            midp = ((x0 + x1) / 2, (y0 + y1) / 2)
            off = r.uniform(-.25, .25) * math.dist((x0, y0), (x1, y1))
            c0 = (midp[0] + (x1 - x0) / math.dist((x0, y0), (x1, y1)) * off + nx * r.uniform(.8, 1.6),
                  midp[1] + (y1 - y0) / math.dist((x0, y0), (x1, y1)) * off + ny * r.uniform(.8, 1.6))
            c1 = (c0[0] - dx * 4.5, c0[1] - dy * 4.5)
            if not blk.contains(Point(c0)) and not blk.contains(Point(c1)):
                zb = float(ground(*c0))
                for c in (c0, c1):
                    m.box("wood", (c[0], c[1], zb + CL_H / 2 - SPRING), (.08, .08, CL_H + SPRING), 0, WOOD2)
                m.tube("metal_dark", [(c0[0], c0[1], zb + CL_H - .06), (c1[0], c1[1], zb + CL_H - .06)], .012, 4)

        # small fenced veg plot where the garden is deep
        if d > 5.5 and r.random() < .6:
            side = 1 if r.random() < .5 else -1
            vx = (x0 + x1) / 2 + (x1 - x0) / math.dist((x0, y0), (x1, y1)) * side * (math.dist((x0, y0), (x1, y1)) / 2 - VEG_W / 2 - 1)
            vy = (y0 + y1) / 2 + (y1 - y0) / math.dist((x0, y0), (x1, y1)) * side * (math.dist((x0, y0), (x1, y1)) / 2 - VEG_W / 2 - 1)
            cx, cy = vx + nx * (FENCE_BACK + (d - FENCE_BACK) * .55), vy + ny * (FENCE_BACK + (d - FENCE_BACK) * .55)
            ca, sa = math.cos(math.atan2(dy, dx)), math.sin(math.atan2(dy, dx))
            ring = [(cx + u * ca - v * sa, cy + u * sa + v * ca)
                    for u, v in ((-VEG_L / 2, -VEG_W / 2), (VEG_L / 2, -VEG_W / 2), (VEG_L / 2, VEG_W / 2), (-VEG_L / 2, VEG_W / 2))]
            ring = [(min(max(px, bx[0] + 1), bx[2] - 1), min(max(py, bx[1] + 1), bx[3] - 1)) for px, py in ring]
            probe = [Point((ring[i][0] + ring[(i + 1) % 4][0]) / 2, (ring[i][1] + ring[(i + 1) % 4][1]) / 2) for i in range(4)]
            probe += [Point(pt) for pt in ring] + [Point(cx, cy)]
            if all(not blk.contains(pt) for pt in probe) and LineString(ring + [ring[0]]).distance(unary_union(pv_parts)) > .5:
                zb = float(ground(cx, cy))
                m.drape("soil", Polygon(ring), SOIL_DZ + .02, color="#84725a")
                for i in range(4):
                    _fence_run(m, ring[i], ring[(i + 1) % 4], "wood", zb, r)

    # ---- Sirius car park: booth at the north-west corner of the lot
    px0, py0, px1, py1 = S["parking"].bounds if S.get("parking") else (-2172, -1771, -2135, -1692)
    bxp, byp = px0 + 2.2, py1 - 2.2                                # inside the lot, next to the north edge
    if not blk.contains(Point(bxp, byp)):
        sx, sy, h = BOOTH
        zb = float(ground(bxp, byp))
        m.box("plaster", (bxp, byp, zb + h / 2), (sx, sy, h), 0, "#c9c4b4")
        m.box("roof_metal", (bxp, byp, zb + h + .06), (sx + .3, sy + .3, .12), 0, "#6f7377")
        m.panel("glass", Wall((bxp - sx / 2, byp - sy / 2), (bxp + sx / 2, byp - sy / 2), zb + .9, zb + 2.0),
                .3, .2, sx - .8, .9, -.02)                          # serving window on the south face
        m.box("metal_dark", (bxp, byp - sy / 2 - .25, zb + 2.15), (sx - .4, .5, .06), 0, "#565a5e")   # awning


def place(cell):
    """Benches under the plane trees by Madara, bins and bollards at the Sirius car park."""
    bx = D.cells[cell]["bounds"]
    near = box(*bx).buffer(25)
    lane = _lane_union(near)
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell and p["x"] < -2130 and p["y"] > -1650]
    for p in trees[:2]:                                   # benches facing the gravel road (west)
        x, y = p["x"] + 2.2, p["y"] + .6
        if lane.contains(Point(x, y)): continue
        yield "furniture/bench", x, y, ground(x, y) + .13, 180.0, 1.0
    # bins by the booth / lot entrance
    for x, y in ((-2165.5, -1696.5), (-2164.5, -1696.8)):
        if not lane.contains(Point(x, y)):
            yield "furniture/bin_steel", x, y, ground(x, y), 0.0, 1.0
    # bollards along the west and north edge of the car park (only the free stretches)
    for x, y in ((-2172.3, -1762), (-2172.3, -1754), (-2172.3, -1714), (-2172.3, -1706), (-2172.3, -1698), (-2170, -1690.5)):
        if not lane.contains(Point(x, y)):
            yield "furniture/bollard", x, y, ground(x, y), 0.0, 1.0
