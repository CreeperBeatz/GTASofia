"""Streets and courtyards of c39_24 (north-west edge of Suhata reka): the row of old houses on
Angel voyvoda / Zelenikovets with their fenced plots, clothes lines and vegetable gardens, the
fronts of the two new apartment blocks (Angel voyvoda 109, Lyaskovets 46), the footway along the
Perlovska water with its benches, the bus stop by Stadium Georgi Asparuhov and the little garage
house on the service road.

Everything here is small town-edge furniture: timber post fences with wire or boards, gravel
paths worn from gate to door, beds of flowers by the doors, benches facing the water."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- colours -------------------------------------------------------------
WOOD = "#7a6248"          # fence posts, dark tarred timber
WOOD2 = "#8a7256"         # fence boards
WIRE = "#6e7377"          # galised wire, dull
SOIL = "#6b5a44"
ROW = "#556e3e"
HEDGE_C = ("#4e6a42", "#55704a", "#465e3c")
FLOWER = ("#a8543f", "#c9a83f", "#7d5a8c", "#b86a4a", "#c05a6a")
CLOTH = ("#c8c2b4", "#a9b4c0", "#b06a52", "#7d8d9c", "#c9b45f", "#8a9478", "#d8d2c4", "#6f7f92", "#a2543f")
GRAVEL = "#a8a294"
POLE = "#8f9498"

BX = cell_box("c39_24")
SF = surfaces("c39_24")
BLD = [shapely.Polygon(b.ring) for b in D.in_cell("buildings", "c39_24")]
WATER = SF.get("water")
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(x, y):
    p = Point(x, y)
    for k in BLOCK:
        g = SF.get(k)
        if g is not None and g.covers(p):
            return k
    for k, g in SF.items():
        if k not in BLOCK and g is not None and g.covers(p):
            return k
    return None


def _free(x, y, margin=1.0, lane=1.4, soft=("grass", "yard", "path_unpaved")):
    """Inside the cell, off the roads and off the buildings, on soft ground."""
    if not (BX.bounds[0] + 2 < x < BX.bounds[2] - 2 and BX.bounds[1] + 2 < y < BX.bounds[3] - 2):
        return False
    p = Point(x, y)
    for b in BLD:
        if b.buffer(margin).covers(p):
            return False
    if R.in_lane(x, y, lane):
        return False
    c = _cls(x, y)
    return c in soft or (c is None and _near_road(x, y) > 6)


def _near_road(x, y):
    best = 1e18
    for r in D.in_cell("roads", "c39_24"):
        if len(r["pts"]) > 1:
            best = min(best, LineString(r["pts"]).distance(Point(x, y)))
    return best


def _z(x, y):
    return float(ground(x, y))


# ---- pieces --------------------------------------------------------------
def _inb(x, y, k=0.5):
    return BX.bounds[0] + k < x < BX.bounds[2] - k and BX.bounds[1] + k < y < BX.bounds[3] - k


def _fence_run(m, pts, r, gate_at=None, gate_w=2.4):
    """Timber post fence along a polyline; gate_at = fraction 0..1 along the total length leaves a gap."""
    pts = [p for p in pts if _inb(p[0], p[1], 0.3)]
    if len(pts) < 2:
        return
    ln = LineString(pts)
    L = ln.length
    if L < 0.8:
        return
    # posts
    n = max(2, int(round(L / 2.4)) + 1)
    ss = np.linspace(0, L, n)
    posts = []
    for s in ss:
        q = ln.interpolate(float(s))
        if gate_at is not None and abs(s - gate_at * L) < gate_w / 2:
            continue
        posts.append((q.x, q.y))
    for x, y in posts:
        z = _z(x, y)
        m.box("wood", (x, y, z + 0.55), (0.08, 0.08, 1.15), color=WOOD)
    if gate_at is not None:                       # two thicker gate posts
        for s in (gate_at * L - gate_w / 2, gate_at * L + gate_w / 2):
            q = ln.interpolate(max(0.0, min(L, float(s))))
            z = _z(q.x, q.y)
            m.box("wood", (q.x, q.y, z + 0.65), (0.11, 0.11, 1.35), color=WOOD)
    # rails / boards on the spans between posts, skipping the gate gap
    boards = r.random() < 0.45
    for a, b in zip(ss[:-1], ss[1:]):
        if gate_at is not None and a < gate_at * L < b:
            continue
        pa, pb = ln.interpolate(float(a)), ln.interpolate(float(b))
        za, zb = _z(pa.x, pa.y), _z(pb.x, pb.y)
        ang = math.degrees(math.atan2(pb.y - pa.y, pb.x - pa.x))
        mx, my = (pa.x + pb.x) / 2, (pa.y + pb.y) / 2
        if boards:
            for h in (0.35, 0.72, 1.05):
                m.box("wood", (mx, my, (za + zb) / 2 + h), (L / (n - 1) + 0.05, 0.03, 0.14), rot=ang, color=WOOD2)
        else:
            for h in (0.42, 0.78, 1.12):
                m.tube("metal", [(pa.x, pa.y, za + h), (pb.x, pb.y, zb + h)], 0.014, 4, WIRE, caps=False)


def _gravel_path(m, pts, w=1.4):
    ln = LineString(pts)
    poly = ln.buffer(w / 2, cap_style=2, join_style=2)
    m.drape("gravel", poly, 0.045, step=3.0, color=GRAVEL)


def _clothes(m, x, y, ang, L, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = _z(x, y)
    a = (x - ca * L / 2, y - sa * L / 2, z + 2.3)
    b = (x + ca * L / 2, y + sa * L / 2, z + 2.3)
    for p in (a, b):
        m.tube("metal", [[p[0], p[1], z - 0.05], [p[0], p[1], z + 2.35]], 0.04, 6, color=POLE)
    pts = []
    for t in np.linspace(0, 1, 7):
        pts.append([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] - 0.2 * math.sin(math.pi * t)])
    m.tube("metal_dark", pts, 0.012, sides=4, color="#4a4a48", caps=False)
    for i in range(r.randint(3, 6)):
        j = min(int(r.uniform(0.08, 0.92) * 6), 5)
        px, py, pz = pts[j]
        wd, hh = r.uniform(0.6, 1.1), r.uniform(0.8, 1.3)
        du = np.array([-sa, ca]) * wd / 2
        sway = r.uniform(-0.12, 0.12)
        m.quad("fabric", (px + du[0], py + du[1], pz - 0.03), (px - du[0], py - du[1], pz - 0.03),
               (px - du[0] + sway, py - du[1] + sway, pz - hh), (px + du[0] + sway, py + du[1] + sway, pz - hh), color=r.choice(CLOTH))


def _garden(m, x, y, ang, r):
    """A 3.4 x 2.4 m fenced vegetable plot with two planting rows."""
    ca, sa = math.cos(ang), math.sin(ang)
    z = _z(x, y)
    P = lambda u, v: (x + ca * u - sa * v, y + sa * u + ca * v)
    L, W = 3.4, 2.4
    ring = [P(-L / 2, -W / 2), P(L / 2, -W / 2), P(L / 2, W / 2), P(-L / 2, W / 2)]
    m.polygon("soil", ring, z + 0.03, color=SOIL)
    deg = math.degrees(ang)
    for u, v in ((-L / 2, -W / 2), (0, -W / 2), (L / 2, -W / 2), (-L / 2, W / 2), (0, W / 2), (L / 2, W / 2)):
        px, py = P(u, v)
        m.box("wood", (px, py, z + 0.5), (0.07, 0.07, 1.0), rot=deg, color="#7a6248")
    for (u0, v0), (u1, v1) in (((-L / 2, -W / 2), (L / 2, -W / 2)), ((-L / 2, W / 2), (L / 2, W / 2)),
                               ((-L / 2, -W / 2), (-L / 2, W / 2)), ((L / 2, -W / 2), (L / 2, W / 2))):
        a, b = P(u0, v0), P(u1, v1)
        for h in (0.4, 0.8):
            m.box("wood", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + h), (math.dist(a, b) + 0.05, 0.04, 0.05), rot=deg, color="#8a7256")
    for v in (-W / 4, W / 4):
        a, b = P(-L / 2 + 0.3, v), P(L / 2 - 0.3, v)
        m.box("hedge", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 0.13), (L - 0.6, 0.34, 0.26), rot=deg, color=ROW)


def _flowerbed(m, x, y, ang, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = _z(x, y)
    L, W = 1.7, 0.7
    ring = [(x + ca * u - sa * v, y + sa * u + ca * v) for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    m.polygon("soil", ring, z + 0.03, color=SOIL)
    for i in range(4):
        u0, v0 = ring[i]
        u1, v1 = ring[(i + 1) % 4]
        m.box("hedge", ((u0 + u1) / 2, (v0 + v1) / 2, z + 0.16), (math.dist((u0, v0), (u1, v1)) + 0.06, 0.14, 0.3),
              rot=math.degrees(math.atan2(v1 - v0, u1 - u0)), color="#4e6a42")
    for i in range(r.randint(4, 7)):
        u, v = r.uniform(-L / 2 + 0.15, L / 2 - 0.15), r.uniform(-W / 2 + 0.1, W / 2 - 0.1)
        px, py = x + ca * u - sa * v, y + sa * u + ca * v
        m.quad("leaf", (px - 0.07, py, z + 0.05), (px + 0.07, py, z + 0.05), (px + 0.05, py, z + 0.32), (px - 0.05, py, z + 0.32), color=r.choice(FLOWER))


# ---- house plots ----------------------------------------------------------
def _plot(m, b, r):
    """Fenced front plot + gate + worn gravel path to the door for one house.
    The service lane here runs hard against the walls, so the fence offset shrinks
    until the whole line is clear of the carriageway."""
    poly = shapely.Polygon(b.ring)
    ring = b.ring
    for e in b.edges:
        if e.get("party", 0) > 0.5 or not e.get("road"):
            continue
        i = e["i"]
        a, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        L = float(np.hypot(*(q - a)))
        if L < 3:
            continue
        d = (q - a) / L
        n = np.array(e["normal"], float)
        mid0 = (a + q) / 2
        if poly.covers(Point(*(mid0 + n * 0.5))):
            n = -n
        ext = 1.6
        chosen = None
        for o in (3.2, 2.6, 2.1, 1.7):
            p0 = a + n * o - d * ext
            p1 = q + n * o + d * ext
            ts = np.linspace(0, 1, 9)
            if not any(R.in_lane(*(p0 + (p1 - p0) * t), 0.7) for t in ts):
                chosen = (o, p0, p1)
                break
        if chosen is None:
            continue
        o, p0, p1 = chosen
        gate = 0.5 + r.uniform(-0.12, 0.12)
        _fence_run(m, [(p0[0], p0[1]), (p1[0], p1[1])], r, gate_at=gate)
        # the two side runs from the wall corners out to the front fence
        for cw, fw in ((a, p0), (q, p1)):
            c0 = cw + n * 0.4
            if not any(R.in_lane(*(c0 + (fw - c0) * t), 0.6) for t in (0.33, 0.66, 1.0)):
                _fence_run(m, [(c0[0], c0[1]), (fw[0], fw[1])], r)
        gp = LineString([(p0[0], p0[1]), (p1[0], p1[1])]).interpolate(gate * float(np.hypot(*(p1 - p0))))
        gx, gy = float(gp.x), float(gp.y)
        door = mid0 + n * 0.25
        ok = not R.in_lane(gx, gy, 0.5)
        if ok:
            for t in np.linspace(0, 1, 7):
                px, py = gx + (door[0] - gx) * t, gy + (door[1] - gy) * t
                if R.in_lane(px, py, 0.4):
                    ok = False
                    break
        if ok:
            _gravel_path(m, [(gx, gy), (float(door[0]), float(door[1]))], w=1.2)
        if r.random() < 0.75:                       # a bed of flowers by the door
            _flowerbed(m, float(mid0[0]) + d[0] * 1.9 + n[0] * 1.1, float(mid0[1]) + d[1] * 1.9 + n[1] * 1.1,
                       math.atan2(d[1], d[0]), rng((b["id"], e["i"]), "bed"))


def _backyard(m, b, r):
    """Clothes line and a vegetable plot behind the house, on the side away from the roads."""
    poly = shapely.Polygon(b.ring)
    c = np.array(poly.centroid.coords[0])
    # direction away from the nearest road
    best, bn = 1e18, None
    for rd in D.in_cell("roads", "c39_24"):
        if rd["kind"] not in ("residential", "service", "primary", "primary_link", "secondary"):
            continue
        ln = LineString(rd["pts"])
        dd = ln.distance(Point(c))
        if dd < best:
            q = nearest_points(Point(c), ln)[1]
            best, bn = dd, np.array([q.x, q.y]) - c
    if bn is None or best < 5:
        return
    ang0 = math.atan2(-bn[1], -bn[0])          # away from the road
    # try a few distances and slight turns until the yard furniture fits
    done_c = done_g = False
    for dist in (6.0, 4.6, 3.4):
        for turn in (0.0, 0.45, -0.45):
            th = ang0 + turn
            x, y = c[0] + math.cos(th) * dist, c[1] + math.sin(th) * dist
            ang = th + math.pi / 2
            if not done_c and all(_free(x + math.cos(ang) * t, y + math.sin(ang) * t, margin=0.5, lane=0.9) for t in (-2.5, 0, 2.5)):
                _clothes(m, float(x), float(y), ang, r.uniform(6, 9), rng((b["id"], "cloth")))
                done_c = True
            if not done_g:
                gx, gy = x - math.sin(th) * 4.2, y + math.cos(th) * 4.2
                ca, sa = math.cos(ang), math.sin(ang)
                grid = [(u, v) for u in (-1.8, 0, 1.8) for v in (-1.3, 0, 1.3)]
                if all(_free(gx + ca * u - sa * v, gy + sa * u + ca * v, margin=0.5, lane=0.9) for u, v in grid):
                    _garden(m, float(gx), float(gy), ang + r.uniform(-0.2, 0.2), rng((b["id"], "garden")))
                    done_g = True
            if done_c and done_g:
                return


def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "plot")
    HOUSE = ("house", "detached", "semidetached_house", "bungalow", "yes")
    for b in D.in_cell("buildings", cell):
        lv = b.get("levels") or 0
        if lv <= 2 and b.area < 320 and b.get("kind") in HOUSE:               # the houses and the garage
            _plot(m, b, rng((b["id"], "plot")))
            if lv <= 1 and b.area < 200:
                _backyard(m, b, rng((b["id"], "yard")))
    # fronts of the two new blocks: flower beds and a bench by the door (bench/bin go to place())
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 0) < 5:
            continue
        try:
            e = b.main_edge()
        except Exception:
            e = None
        if e is None:
            continue
        rr = rng((b["id"], "front"))
        ring = b.ring
        i = e["i"]
        a, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        L = float(np.hypot(*(q - a)))
        d = (q - a) / L
        n = np.array(e["normal"], float)
        if shapely.Polygon(ring).covers(Point(*((a + q) / 2 + n * 0.5))):
            n = -n
        mid = (a + q) / 2
        for s in (-2.2, 2.2):
            x, y = float(mid[0] + d[0] * s + n[0] * 1.5), float(mid[1] + d[1] * s + n[1] * 1.5)
            if _free(x, y, margin=0.5, lane=1.2):
                _flowerbed(m, x, y, math.atan2(d[1], d[0]), rng((b["id"], s)))
    # worn footpaths across the grass: from the house row to the bus stop and down to the water
    for pts in (((6013, 3296), (6020, 3284), (6026, 3274), (6031, 3264)),
                ((6035, 3306), (6044, 3296), (6052, 3287), (6060, 3280))):
        ok = all(_free(x, y, margin=0.6, lane=1.4) for x, y in pts)
        if ok:
            m.drape("gravel", LineString(pts).buffer(0.8, cap_style=2, join_style=2), 0.04, step=3.0, color=GRAVEL)


def place(cell):
    """Benches and bins the map data leaves empty: along the water footway, at the bus stop,
    by the doors of the new blocks, and a pair of waste containers by the workshop shed."""
    out = []
    r = rng(cell, "place")
    sf = surfaces(cell)
    water = sf.get("water")
    # ---- benches on the footway along the Perlovska water, facing it
    for rd in D.in_cell("roads", cell):
        if rd["kind"] != "footway" or len(rd["pts"]) < 8:
            continue
        ln = LineString(rd["pts"])
        if water is None or ln.distance(Point(water.representative_point())) > 400:
            continue
        s = 6.0
        while s < ln.length - 6:
            p = ln.interpolate(s)
            if BX.bounds[0] + 3 < p.x < BX.bounds[2] - 3 and BX.bounds[1] + 3 < p.y < BX.bounds[3] - 3:
                if water is not None and water.distance(p) < 30 and not R.in_lane(p.x, p.y, 0.6):
                    q = nearest_points(Point(p.x, p.y), water)[1]
                    rot = math.degrees(math.atan2(q.y - p.y, q.x - p.x))
                    z = float(ground(p.x, p.y)) + 0.13
                    out.append(("furniture/bench_iron", p.x, p.y, z, rot + r.uniform(-6, 6), 1.0))
                    if r.random() < 0.6:
                        out.append(("furniture/bin_steel", p.x + 1.2, p.y + 0.4, z, r.uniform(0, 360), 1.0))
                    s += 34.0
                    continue
            s += 6.0
    # ---- bus stop by stadium Georgi Asparuhov: a bin and a bench near the shelter
    for p in D.points.get("bus_stop", []):
        if p["cell"] != cell:
            continue
        x, y = p["x"] + 3.0, p["y"] + 1.5
        if not R.in_lane(x, y, 0.5):
            q = R.push_out(x, y, 0.4)
            if q:
                x, y = q
            z = float(ground(x, y)) + (0.13 if _cls(x, y) in ("pavement", "path_paved") else 0.0)
            out.append(("furniture/bin_steel", x, y, z, r.uniform(0, 360), 1.0))
    # ---- benches and bins at the doors of the two apartment blocks
    for b in D.in_cell("buildings", cell):
        if (b.get("levels") or 0) < 5:
            continue
        try:
            e = b.main_edge()
        except Exception:
            continue
        if e is None:
            continue
        ring = b.ring
        i = e["i"]
        a, q2 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
        L = float(np.hypot(*(q2 - a)))
        d = (q2 - a) / L
        n = np.array(e["normal"], float)
        if shapely.Polygon(ring).covers(Point(*((a + q2) / 2 + n * 0.5))):
            n = -n
        mid = (a + q2) / 2
        x, y = float(mid[0] + n[0] * 2.6), float(mid[1] + n[1] * 2.6)
        if not R.in_lane(x, y, 0.5):
            z = float(ground(x, y)) + (0.13 if _cls(x, y) in ("pavement", "path_paved") else 0.0)
            out.append(("furniture/bench_iron", x, y, z, math.degrees(math.atan2(-n[1], -n[0])), 1.0))
            out.append(("furniture/bin_steel", x - d[0] * 1.6, y - d[1] * 1.6, z, 0.0, 1.0))
    # ---- waste containers by the workshop sheds (garage co-ops always have them)
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "industrial":
            continue
        ring = b.ring
        poly = shapely.Polygon(ring)
        c = np.array(poly.centroid.coords[0])
        for i in range(len(ring)):
            a, q2 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            L = float(np.hypot(*(q2 - a)))
            if L < 6:
                continue
            d = (q2 - a) / L
            nrm = np.array([-(q2 - a)[1], (q2 - a)[0]]) / L
            mid = (a + q2) / 2
            if poly.covers(Point(*(mid + nrm * 2))):
                nrm = -nrm
            for k in (-1, 1):
                x, y = float(mid[0] + d[0] * k * (L / 2 - 1.5) + nrm[0] * 1.6), float(mid[1] + d[1] * k * (L / 2 - 1.5) + nrm[1] * 1.6)
                if not R.in_lane(x, y, 0.6) and _cls(x, y) in ("yard", "grass", "bare", "soil"):
                    z = float(ground(x, y)) + 0.06
                    out.append(("furniture/container" if r.random() < 0.7 else "furniture/container_green", x, y, z, math.degrees(math.atan2(d[1], d[0])), 1.0))
                    if r.random() < 0.5:
                        out.append(("furniture/trashbag", x + r.uniform(-1, 1), y + 0.9, z, r.uniform(0, 360), r.uniform(0.85, 1.1)))
                    break
    return out