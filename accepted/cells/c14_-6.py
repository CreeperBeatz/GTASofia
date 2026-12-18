"""c14_-6 — the village end of Manastriski livadi south.

One gravel lane (Мичман Тодор Саев) crosses the cell north-west to south-east; at its
bend a dirt drive runs east to the two old farmstead houses, and a second lane runs
along the south-west edge. The houses stand 20-40 m back in deep garden plots. What the
generic modules leave empty here is the plot level: worn dirt tracks from the lane to
every gate, a tube fence along the villa's road frontage, vegetable patches fenced with
stakes and wire, clothes lines with laundry, fruit trees and a bench by the lane.
Heights all come from ground(x, y); nothing stands in a traffic lane.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c14_-6"

# --- the measured shape of the place (metres) -------------------------------------
PAV_OFF = 4.5           # pavement edge from a road centre line (measured on this lane)
FENCE_OFF = 5.0         # the villa fence stands this far from the centre line
GATE_T = (.232, .271)   # gap in the fence where the drive comes in (fraction of the lane)

GRAY = ("#d9d5cd", "#c9c5bd", "#bab6ae")        # worn gravel tints, light so they only darken
DIRT = "#cfc4b2"                                 # packed earth of the footpaths
WOOD = ("#8a7a5e", "#7d6e54", "#948264")         # weathered stakes and poles
CONC = ("#b8b4ac", "#aca89f")                    # fence posts
TUBE = "#6e7a72"                                 # galvanised tube, already grey-green
CLOTH = ("#dcd8ce", "#c8d2d8", "#d8b8ae", "#b8c4b0", "#cfc4da", "#e0d8c0")   # washed-out laundry


def _main():
    rs = [r for r in D.in_cell("roads", CELL) if not r.get("tunnel") and not r.get("bridge")]
    return LineString(rs[0]["pts"]) if rs else None


def _others(main):
    """drivable streets that touch this cell but belong to a neighbour (by id)"""
    out = []
    if main is None: return out
    bx = main.buffer(90)
    for r in D.roads:
        if r.get("tunnel") or r.get("bridge") or r["id"] in [x["id"] for x in D.in_cell("roads", CELL)]: continue
        l = LineString(r["pts"])
        if l.intersects(bx): out.append((r, l))
    return out


def _norm(l, t):
    """point and right-hand normal at t (0..1) of a line"""
    p = l.interpolate(t, normalized=True)
    q, p2 = l.interpolate(max(0.0, t - .01), normalized=True), l.interpolate(min(1.0, t + .01), normalized=True)
    dx, dy = p2.x - q.x, p2.y - q.y
    n = math.hypot(dx, dy) or 1.0
    return p, (dy / n, -dx / n)


def _door(b):
    """front door of a house: middle of its main edge, half a metre outside"""
    e = b.main_edge(); i = e["i"]
    p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    return ((p[0] + q[0]) / 2 + e["normal"][0] * .5, (p[1] + q[1]) / 2 + e["normal"][1] * .5)


def _curve(a, b, bow=0.0, n=10):
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L, dx / L
    mx, my = (x0 + x1) / 2 + px * bow, (y0 + y1) / 2 + py * bow
    return [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1,
             (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1) for t in
            [i / n for i in range(n + 1)]]


def _track(m, r, a, b, w=1.5, bow=0.0, mat="gravel", tint=None, dz=.03, step=1.0):
    """a worn track laid on the terrain"""
    g = LineString(_curve(a, b, bow)).buffer(w / 2, cap_style=1, join_style=1, quad_segs=2)
    m.drape(mat, g, dz, step, tint or r.choice(GRAY))


def _post(m, x, y, h, s, mat, color, sink=.12):
    m.box(mat, (x, y, ground(x, y) + h / 2 - sink), (s, s, h + sink), color=color)


def _tube_fence(m, r, pts, h=1.0):
    """concrete posts + three tube rails along a polyline, posts every ~2.4 m"""
    l = LineString(pts)
    n = max(2, int(l.length / 2.4))
    P = [l.interpolate(i / n, normalized=True) for i in range(n + 1)]
    Z = [ground(p.x, p.y) for p in P]
    for p, z in zip(P, Z):
        _post(m, p.x, p.y, h, .11, "concrete", r.choice(CONC))
    for hr in (.38, .68, .98):
        m.tube("metal_dark", [(p.x, p.y, z + hr) for p, z in zip(P, Z)], .024, 4, color=TUBE, caps=False)


def _wire_fence(m, r, pts, h=.85):
    """wooden stakes with two wires — the low fence of a vegetable patch"""
    l = LineString(pts)
    n = max(2, int(l.length / 1.7))
    P = [l.interpolate(i / n, normalized=True) for i in range(n + 1)]
    Z = [ground(p.x, p.y) for p in P]
    for p, z in zip(P, Z):
        _post(m, p.x, p.y, h, .07, "wood", r.choice(WOOD), sink=.08)
    for hr in (h * .55, h * .92):
        m.tube("metal_dark", [(p.x, p.y, z + hr) for p, z in zip(P, Z)], .009, 4, color="#5c5850", caps=False)


def _gate(m, a, b, h=1.15):
    for p in (a, b):
        x, y = (p.x, p.y) if hasattr(p, "x") else p
        _post(m, x, y, h, .2, "concrete", "#b5b1a8")
        m.box("concrete", (x, y, ground(x, y) + h + .04), (.26, .26, .08), color="#c4c0b6")


def _clothes(m, r, a, b):
    """two steel posts, a sagging wire and a few sheets of laundry"""
    za, zb = ground(*a), ground(*b)
    for p, z in ((a, za), (b, zb)):
        m.tube("metal", [(p[0], p[1], z - .05), (p[0], p[1], z + 1.85)], .035, 6, color="#787d80")
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L, dx / L
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + 1.72)
    m.tube("metal_dark", [(a[0], a[1], za + 1.8), mid, (b[0], b[1], zb + 1.8)], .006, 4, color="#4c4a46")
    for _ in range(r.randint(3, 5)):
        t = r.uniform(.15, .85)
        x, y = a[0] + dx * t, a[1] + dy * t
        z = za + 1.78 + (zb - za) * t - .1 * math.sin(math.pi * t)
        wd, ln, c = r.uniform(.55, .85), r.uniform(.7, 1.15), r.choice(CLOTH)
        t1 = (x - px * wd / 2, y - py * wd / 2, z)
        t2 = (x + px * wd / 2, y + py * wd / 2, z)
        b1, b2 = (t1[0], t1[1], z - ln), (t2[0], t2[1], z - ln)
        m.quad("fabric", t1, t2, b2, b1, c)
        m.quad("fabric", b1, b2, t2, t1, c)


def _veg(m, r, cx, cy, w, h, ang):
    """a fenced vegetable patch: dug soil, stakes and wire, one side open"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ring = [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    m.drape("soil", Polygon(ring), .05, 1.0, "#c9bba6")
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        if i == 0:
            a = (a[0] + (b[0] - a[0]) * .35, a[1] + (b[1] - a[1]) * .35)
        _wire_fence(m, r, [a, b])


def build(cell, m, lod):
    if lod > 1: return
    r = rng(CELL, "plots")
    main = _main()
    step = 1.0 if lod == 0 else 2.5
    side = 1
    if main is not None:
        c = D.by_id["w174618007"].poly().centroid
        p, n = _norm(main, .25)
        side = 1 if (c.x - p.x) * n[0] + (c.y - p.y) * n[1] > 0 else -1

        # ---- the villa: gravel drive from the lane through the gate, earth to the porch
        gp, gn = _norm(main, sum(GATE_T) / 2)
        gate_c = (gp.x + gn[0] * side * FENCE_OFF, gp.y + gn[1] * side * FENCE_OFF)
        edge = (gp.x + gn[0] * side * 3.1, gp.y + gn[1] * side * 3.1)
        _track(m, r, edge, gate_c, w=3.0, dz=.035, step=step)
        _track(m, r, gate_c, (1116.5, -2735.0), w=2.6, dz=.035, step=step)
        _track(m, r, (1116.5, -2735.0), (1114.6, -2734.4), w=1.3, mat="soil", tint=DIRT, step=step)
        # ---- footpath of the shed plot to the same lane
        door = _door(D.by_id["w438034127"])
        fp, fn = _norm(main, .40)
        _track(m, r, door, (fp.x + fn[0] * side * (PAV_OFF - .3), fp.y + fn[1] * side * (PAV_OFF - .3)),
               w=1.2, mat="soil", tint=DIRT, bow=r.uniform(-2, 2), step=step)
        # ---- the farmstead drive: from the bend east between the two old houses
        _track(m, r, (1156.5, -2658.5), (1172.0, -2664.0), w=3.0, dz=.035, bow=-2.0, step=step)
        _track(m, r, (1172.0, -2664.0), (1189.0, -2667.0), w=2.6, dz=.035, step=step)
        for bid, end in (("w174618016", (1170.0, -2665.5)), ("w438034842", (1192.0, -2666.5))):
            _track(m, r, _door(D.by_id[bid]), end, w=1.2, mat="soil", tint=DIRT, step=step)
        # ---- w438034128 at the bend: path west to the continuation of the lane
        for rr, l in _others(main):
            if (rr.get("tags") or {}).get("name") == (D.in_cell("roads", CELL)[0].get("tags") or {}).get("name"):
                d = _door(D.by_id["w438034128"])
                t = min(1, max(0, l.project(Point(d)) / l.length))
                p, n = _norm(l, t)
                s2 = 1 if (d[0] - p.x) * n[0] + (d[1] - p.y) * n[1] > 0 else -1
                _track(m, r, d, (p.x + n[0] * s2 * 3.3, p.y + n[1] * s2 * 3.3), w=1.2, mat="soil", tint=DIRT, step=step)
                break

    # ---- the south-west lane: path of the big house, wire fence of its garden
    sw = None
    for rr, l in _others(main):
        if l.distance(Point(1072, -2624)) < 35: sw = l
    if sw is not None:
        d = _door(D.by_id["w174618008"])
        t = min(1, max(0, sw.project(Point(d)) / sw.length))
        p, n = _norm(sw, t)
        s2 = 1 if (d[0] - p.x) * n[0] + (d[1] - p.y) * n[1] > 0 else -1
        _track(m, r, d, (p.x + n[0] * s2 * (PAV_OFF - .3), p.y + n[1] * s2 * (PAV_OFF - .3)),
               w=1.4, mat="soil", tint=DIRT, bow=r.uniform(-1.5, 1.5), step=step)
        _wire_fence(m, r, [(1057.5, -2645.0), (1057.5, -2625.0)])
        _wire_fence(m, r, [(1057.5, -2619.0), (1057.5, -2613.0)])
        _gate(m, (1057.5, -2625.2), (1057.5, -2618.8))

    # ---- desire lines of the small plots towards the village
    for bid, tx, ty in (("w1286131298", 1070, -2645), ("w1286131297", 1077, -2637),
                        ("w1286131300", 1093, -2639), ("w1286131301", 1117, -2650)):
        _track(m, r, _door(D.by_id[bid]), (tx, ty), w=1.1, mat="soil", tint=DIRT,
               bow=r.uniform(-1.5, 1.5), step=step)

    if lod: return

    # ---- the lane fence with a gap at the drive (lod 0)
    if main is not None:
        spans = [(0.07, GATE_T[0]), (GATE_T[1], 0.52)]
        for a, b in spans:
            if b - a < .01: continue
            k = max(2, int((b - a) * main.length / 2.4))
            pts = []
            for i in range(k + 1):
                t = a + (b - a) * i / k
                p, n = _norm(main, t)
                pts.append((p.x + n[0] * side * FENCE_OFF, p.y + n[1] * side * FENCE_OFF))
            _tube_fence(m, r, pts)
        _gate(m, *[_pt(main, t, side) for t in GATE_T])

    # ---- yard life (lod 0)
    _clothes(m, r, (1131.0, -2739.0), (1136.5, -2736.5))     # behind the villa
    _clothes(m, r, (1177.0, -2672.0), (1183.0, -2670.0))     # between the farmstead houses
    _clothes(m, r, (1078.0, -2650.0), (1083.0, -2648.5))     # behind the 1950s house
    _veg(m, r, 1138.0, -2729.0, 7.0, 4.0, 14)                # patch by the shed
    _veg(m, r, 1091.5, -2644.0, 6.0, 3.5, -24)              # patch among the small plots
    # worn concrete pad for the bench by the lane
    if main is not None:
        p, n = _norm(main, .55)
        bx, by = p.x - n[0] * 5.8, p.y - n[1] * 5.8
        m.box("concrete", (bx, by, ground(bx, by) + .015), (1.6, 1.6, .07), color="#b0aca2")


def _pt(l, t, side):
    p, n = _norm(l, t)
    return (p.x + n[0] * side * FENCE_OFF, p.y + n[1] * side * FENCE_OFF)


def place(cell):
    r = rng(CELL, "props")
    out = []
    # fruit trees and shrubs in the gardens (scale = wanted height / 5.5 m nominal)
    for x, y, h in ((1126.0, -2743.0, 4.2), (1116.0, -2744.5, 3.8), (1139.5, -2733.5, 4.5),
                    (1195.0, -2682.0, 4.6), (1180.0, -2679.0, 4.0), (1066.0, -2630.5, 4.4),
                    (1079.0, -2616.0, 3.9), (1093.0, -2636.5, 3.6), (1121.0, -2641.5, 3.4)):
        out.append(("trees/fruit", x, y, ground(x, y), r.uniform(0, 360), h / 5.5))
    for x, y in ((1112.5, -2736.0), (1167.0, -2658.0), (1063.5, -2621.0), (1088.5, -2641.0)):
        out.append(("trees/shrub", x, y, ground(x, y), r.uniform(0, 360), r.uniform(.8, 1.2)))
    # bench on its pad, a post box by the villa gate, an electric cabinet by the lane
    main = _main()
    if main is not None:
        c = D.by_id["w174618007"].poly().centroid
        p, n = _norm(main, .25)
        side = 1 if (c.x - p.x) * n[0] + (c.y - p.y) * n[1] > 0 else -1
        p, n = _norm(main, .55)
        bx, by = p.x - n[0] * 5.8, p.y - n[1] * 5.8
        rot = math.degrees(math.atan2(-n[1], -n[0]))          # face the lane
        out.append(("furniture/bench", bx, by, ground(bx, by) + .07, rot, 1.0))
        out.append(("furniture/trashbag", bx + .9, by + .5, ground(bx + .9, by + .5), r.uniform(0, 360), 1.0))
        gx, gy = _pt(main, GATE_T[0], side)
        out.append(("furniture/postbox", gx - 1.2, gy - .8, ground(gx - 1.2, gy - .8), rot, 1.0))
        p, n = _norm(main, .07)
        cx, cy = p.x - n[0] * 5.4, p.y - n[1] * 5.4
        out.append(("furniture/cabinet", cx, cy, ground(cx, cy), math.degrees(math.atan2(-n[1], -n[0])), 1.0))
    return out