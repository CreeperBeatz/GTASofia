"""c49_21 - the villa quarter between Ген. Инзов and Летоструй, south of the railway.

The generic modules already give the houses, the patchwork yards, the mapped trees
and the street. What only a neighbour knows is missing here, so this file adds:
  * one continuous low fence per street and side (plaster wall or metal rails, some
    with close vertical bars), with a gate where a door path crosses it,
  * the worn dirt path from every front door to that gate,
  * gravel / concrete driveways from the garage rows to the lane in front,
  * clothes lines behind the houses, flower beds beside the paths,
  * benches under the old trees, a picnic table by the footway, bags by the
    garages, a cabinet or two - through place().
No buildings, no brands, nothing in a traffic lane. All heights from ground()."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as RO
from ks.build import arch_of

PLASTER = ("#cfc9ba", "#c7c0af", "#d6d0c1", "#bbb5a7", "#cabfae")     # garden walls, as everywhere here
CAP = "#a4a096"
METAL = "#7d8388"
METAL_D = "#61676d"
CONCRETE = "#b2aea5"
WOOD = "#8b765e"
CLOTH = ("#b9b2a4", "#8a9b7c", "#a85548", "#7a8894", "#cfc3a5", "#6d5a49", "#d8d2c2")
FLOWER = ("#7d8a5f", "#9aa06a", "#a34b3c", "#c9a13b", "#b05a6a", "#8a9b7c")
PATH_DZ = .08            # above the yard patches (max .055), below the pavement (.13)

_cache = {}


# ---------------------------------------------------------------- helpers
def _inner(cell):
    bx = D.cells[cell]["bounds"]
    return sbox(bx[0] + 1.5, bx[1] + 1.5, bx[2] - 1.5, bx[3] - 1.5)


def _roadset(cell):
    """(records, lines) of every drivable road that comes through the cell - a door may
    face a street tagged to the neighbour cell, and the check counts its lanes too."""
    bx = D.cells[cell]["bounds"]
    cb = sbox(*bx)
    roads = [r for r in RO.drivable() if r["kind"] not in ("footway", "rail_tram", "rail_subway") and RO.line(r).intersects(cb)]
    return roads, [LineString([p[:2] for p in r["pts"]]) for r in roads]


def _lanes(cell):
    """The traffic lanes exactly as the check sees them: every drivable road whose line comes
    within 30 m of the cell (even one tagged to a neighbour), its carriageway minus 10 cm."""
    bx = D.cells[cell]["bounds"]
    near = sbox(*bx).buffer(30)
    gs = [RO.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
          for r in RO.drivable() if not r["tunnel"] and not r["bridge"] and RO.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else Point(1e7, 1e7)


def _outward(ring, i, mid):
    """Unit normal of ring edge i pointing away from the centroid."""
    p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
    t = q - p
    t = t / (np.linalg.norm(t) or 1)
    n = np.array([t[1], -t[0]])
    c = np.asarray(Polygon(ring).centroid.coords[0])
    return n if float(np.dot(n, mid - c)) > 0 else -n


def _free(x, y, inner, bpolys, lane, gap=.45):
    """A spot nobody minds: inside the cell, out of the traffic, out of the buildings."""
    if not inner.contains(Point(x, y)): return False
    if lane.contains(Point(x, y)): return False
    p = Point(x, y)
    for g in bpolys:
        if g.distance(p) < gap: return False
    return True


# ---------------------------------------------------------------- the plan for one cell
def _plan(cell):
    if cell in _cache: return _cache[cell]
    inner = _inner(cell)
    blds = D.in_cell("buildings", cell)
    bpolys = [Polygon(b["ring"]) for b in blds]
    for g in bpolys: shapely.prepare(g)
    roads, lines = _roadset(cell)
    lane = _lanes(cell)
    lane_x = lane.buffer(.25)                            # a little comfort around the exact lane
    # every building near the cell, shrunk like the check does - nothing may stand in one
    bx = D.cells[cell]["bounds"]; near = sbox(*bx).buffer(30)
    hs = shapely.union_all([shapely.buffer(b.poly(), -.3) for b in D.buildings if b.poly().intersects(near)])
    fronts, paths, drives = [], [], []
    for b in blds:
        kind = b["kind"]
        # ---- houses: one fence run on their street, a gate and the door path
        if arch_of(b) == "house":
            e = b.main_edge() or {}
            i = e.get("i")
            if i is None: continue
            ring = b["ring"]
            p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
            mid = (p + q) / 2
            n = _outward(ring, i, mid)
            dp = mid + n * .7                                   # in front of the door
            best = None
            for r, ls in zip(roads, lines):
                s = ls.project(Point(dp))
                cpt = ls.interpolate(s)
                d = math.dist(dp, (cpt.x, cpt.y))
                if best is None or d < best[0]: best = (d, r, ls, cpt, s)
            d, r, ls, cpt, s = best
            v = np.array([dp[0] - cpt.x, dp[1] - cpt.y])
            v = v / (np.linalg.norm(v) or 1)
            f = r["width"] / 2 + 2.4                            # fence stands 2.4 m outside the carriageway
            gate = np.array([cpt.x, cpt.y]) + v * f
            if d < 17 and d > f + 2.0 and _free(gate[0], gate[1], inner, bpolys, lane_x):
                # worn path: door -> gate, one gentle bend
                midp = (dp + gate) / 2 + np.array([-v[1], v[0]]) * rng(b["id"], "bend").uniform(-1.2, 1.2)
                pp = [tuple(dp)] + [tuple(midp)] + [tuple(gate)]
                if all(_free(x, y, inner, bpolys, lane_x, .3) or math.dist((x, y), dp) < 1 for x, y in pp[1:]):
                    paths.append((pp, rng(b["id"], "pw").uniform(.85, 1.1)))
                fronts.append(dict(b=b, ls=ls, s=s, v=v, f=f, rid=r["id"]))
            elif d < 17 and d > r["width"] / 2 + 1.0:
                # house on the building line: no room for a fence, only the worn path
                # from the door over the grass verge to the kerb
                end = np.array([cpt.x, cpt.y]) + v * (r["width"] / 2 + .25)
                midp = (dp + end) / 2 + np.array([-v[1], v[0]]) * rng(b["id"], "bend").uniform(-.6, .6)
                pp = [tuple(dp)] + [tuple(midp)] + [tuple(end)]
                if all(_free(x, y, inner, bpolys, lane_x, .3) for x, y in pp[1:]):
                    paths.append((pp, rng(b["id"], "pw").uniform(.85, 1.1)))
        # ---- garages: driveway to the lane in front
        elif kind in ("garages", "garage"):
            es = [e for e in b["edges"] if e.get("road") and (e.get("road_dist") or 99) < 22]
            if not es: continue
            e = min(es, key=lambda e: e["road_dist"])
            ring = b["ring"]
            p, q = np.asarray(ring[e["i"]], float), np.asarray(ring[(e["i"] + 1) % len(ring)], float)
            mid = (p + q) / 2
            best = None
            for r, ls in zip(roads, lines):
                s2 = ls.project(Point(mid))
                cpt = ls.interpolate(s2)
                dd = math.dist(mid, (cpt.x, cpt.y))
                if best is None or dd < best[0]: best = (dd, r, cpt)
            dd, r, cpt = best
            v = np.array([mid[0] - cpt.x, mid[1] - cpt.y])
            v = v / (np.linalg.norm(v) or 1)
            end = np.array([cpt.x, cpt.y]) + v * (r["width"] / 2 + .15)
            start = mid - v * .3
            w = min(5.5, e["len"] + 1.2)
            if math.dist(start, end) > 2.5:
                drives.append(([tuple(start), tuple(end)], w, rng(b["id"], "drv")))
    # ---- merge the house fronts into one continuous fence per road and side
    groups = {}
    for fp in fronts:
        cpt = fp["ls"].interpolate(fp["s"])
        s2 = min(fp["s"] + .3, fp["ls"].length); q2 = fp["ls"].interpolate(s2)
        t = np.array([q2.x - cpt.x, q2.y - cpt.y]); t = t / (np.linalg.norm(t) or 1)
        nrm = np.array([t[1], -t[0]])
        side = 1 if float(np.dot(nrm, fp["v"])) > 0 else -1
        groups.setdefault((fp["rid"], side), []).append((fp["s"], fp))
    runs = []
    for (rid, side), members in groups.items():
        members.sort(key=lambda t: t[0])
        ls = members[0][1]["ls"]
        v = sum(m[1]["v"] for m in members)
        v = v / (np.linalg.norm(v) or 1)
        L = ls.length
        for k, (s, fp) in enumerate(members):
            r = rng(fp["b"]["id"], "fence")
            s0 = (members[k - 1][0] + s) / 2 if k else max(0.0, s - r.uniform(8, 14))
            s1 = (members[k + 1][0] + s) / 2 if k < len(members) - 1 else min(L, s + r.uniform(8, 14))
            if s1 - s0 > 4:
                runs.append(dict(ls=ls, s0=s0, s1=s1, sg=s, v=v, f=fp["f"], inner=inner, bpolys=bpolys, lane_x=lane_x, hs=hs))
    _cache[cell] = dict(fronts=runs, paths=paths, drives=drives, inner=inner, bpolys=bpolys, lane=lane, lane_x=lane_x, hs=hs)
    return _cache[cell]


# ---------------------------------------------------------------- small builders
def _path(m, pts, width, r):
    g = LineString(pts).buffer(width / 2, cap_style=1, join_style=1)
    m.drape("soil", g, PATH_DZ, 1.0, "#a08a68" if r.random() < .5 else "#ab9673")


def _post(m, x, y, h, w, mat, col, z0=-.12):
    zg = ground(x, y)
    m.box(mat, (x, y, zg + (h - z0) / 2 + z0), (w, w, h - z0), 0.0, col)


def _wall_run(m, P, h, col, cap=True):
    """Plaster garden wall: two faces (it is seen from both sides) + coping."""
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        za, zb = ground(*a) - .1, ground(*b) - .1
        m.quad("plaster", (a[0], a[1], za + h), (b[0], b[1], zb + h), (b[0], b[1], zb), (a[0], a[1], za), col)
        m.quad("plaster", (b[0], b[1], za + h), (a[0], a[1], zb + h), (a[0], a[1], zb), (b[0], b[1], zb), col)
        if cap:
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L * .14, dx / L * .14
            m.quad("concrete", (a[0] - nx, a[1] - ny, za + h + .07), (b[0] - nx, b[1] - ny, zb + h + .07),
                   (b[0] + nx, b[1] + ny, zb + h + .07), (a[0] + nx, a[1] + ny, za + h + .07), CAP)


def _rail_run(m, P, h, bars):
    """Metal rail fence: posts every point, 3 rails, optional close vertical bars."""
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        za, zb = ground(*a), ground(*b)
        for hr in (.4, .85, h - .08):
            m.tube("metal", [(a[0], a[1], za + hr), (b[0], b[1], zb + hr)], .022, 4, METAL, caps=False)
        if bars:
            n = max(1, int(round(math.dist(a, b) / .5)))
            for k in range(1, n):
                t = k / n
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                zz = za + (zb - za) * t
                m.tube("metal_dark", [(x, y, zz + .12), (x, y, zz + h - .05)], .014, 3, METAL_D, caps=False)
    for x, y in P:
        _post(m, x, y, 1.5 + rng(round(x * 7), round(y * 7), "fp").uniform(-.08, .12), .06, "metal_dark", METAL_D)


def _gate(m, at, along, r, lane_x, hs, v):
    """Two posts and one leaf standing open across the gate; anything that would
    stand in a traffic lane or inside a building is simply left out."""
    posts = []
    for sgn in (-1, 1):
        x, y = at[0] + along[0] * 1.35 * sgn, at[1] + along[1] * 1.35 * sgn
        if lane_x.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        posts.append((x, y))
        if r.random() < .6:
            _post(m, x, y, 1.55, .11, "concrete", CONCRETE)
        else:
            _post(m, x, y, 1.5, .06, "metal_dark", METAL_D)
    if posts and r.random() < .75:                                 # leaf open at ~120 degrees, into the yard
        x0, y0 = posts[0]
        base = math.atan2(along[1], along[0])
        a = max((base + 2.1, base - 2.1), key=lambda a: math.cos(a) * v[0] + math.sin(a) * v[1])
        x1, y1 = x0 + math.cos(a) * 1.25, y0 + math.sin(a) * 1.25
        if any(lane_x.contains(Point(p)) or hs.contains(Point(p)) for p in ((x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2))): return
        z0, z1 = ground(x0, y0), ground(x1, y1)
        m.quad("metal", (x0, y0, z0 + 1.25), (x1, y1, z1 + 1.15), (x1, y1, z1 + .25), (x0, y0, z0 + .3), "#6e767c")
        m.quad("metal", (x1, y1, z1 + 1.25), (x0, y0, z0 + 1.15), (x0, y0, z0 + .25), (x1, y1, z1 + .3), "#6e767c")


def _fence(m, fp, lod, r):
    """One plot's street fence: samples along the road from s0 to s1, gate gap at the path."""
    ls, v, f = fp["ls"], fp["v"], fp["f"]
    inner, bpolys, lane_x, hs = fp["inner"], fp["bpolys"], fp["lane_x"], fp["hs"]
    L = ls.length
    kind = r.choice(("wall", "rails", "rails", "bars"))
    h = {"wall": r.uniform(1.45, 1.8), "rails": r.uniform(1.3, 1.45), "bars": r.uniform(1.35, 1.5)}[kind]
    col = r.choice(PLASTER) if kind == "wall" else None
    step = 2.2
    us = np.arange(fp["s0"], fp["s1"] + step / 2, step)
    run = []
    for u in us:
        uu = min(max(u, 0.0), L)
        cpt = ls.interpolate(uu)
        tng = np.array(ls.interpolate(min(uu + .3, L)).coords[0]) - np.array(ls.interpolate(max(uu - .3, 0)).coords[0])
        tng = tng / (np.linalg.norm(tng) or 1)
        nrm = np.array([tng[1], -tng[0]])
        if float(np.dot(nrm, v)) < 0: nrm = -nrm
        x, y = cpt.x + nrm[0] * f, cpt.y + nrm[1] * f
        ok = inner.contains(Point(x, y)) and not lane_x.contains(Point(x, y)) and all(g.distance(Point(x, y)) > .5 for g in bpolys)
        gap = abs(u - fp["sg"]) < 1.5
        if ok and not gap:
            run.append((x, y))
        else:
            if len(run) > 1: _run(m, run, kind, h, col, lod)
            run = []
            if ok and gap and not lod and not fp.get("gate_done"):
                fp["gate_done"] = True
                _gate(m, (x, y), tuple(tng), r, lane_x, hs, fp["v"])
    if len(run) > 1: _run(m, run, kind, h, col, lod)


def _run(m, run, kind, h, col, lod):
    if lod:                                                      # far: one flat strip per run
        a, b = run[0], run[-1]
        za, zb = ground(*a), ground(*b)
        m.quad("flat", (a[0], a[1], za + h), (b[0], b[1], zb + h), (b[0], b[1], zb), (a[0], a[1], za), col or "#84898e")
        return
    if kind == "wall":
        _wall_run(m, run, h, col)
        # a stouter post at each end, set in a little: the plot boundary, as on every street here
        for (a, b) in ((run[0], run[1]), (run[-1], run[-2])):
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1
            px, py = a[0] + dx / L * .12, a[1] + dy / L * .12
            _post(m, px, py, h + .12, .13, "concrete", CAP)
    else:
        _rail_run(m, run, h, kind == "bars")


def _clothesline(m, x, y, ang, r):
    c, s = math.cos(ang), math.sin(ang)
    ax, ay = x + c * 2.6, y + s * 2.6
    bx, by = x - c * 2.6, y - s * 2.6
    za, zb = ground(ax, ay), ground(bx, by)
    for (px, py, pz) in ((ax, ay, za), (bx, by, zb)):
        m.box("wood", (px, py, pz + 1.05), (.07, .07, 2.3), math.degrees(ang), WOOD)
    m.tube("metal_dark", [(ax, ay, za + 2.12), (bx, by, zb + 2.12)], .011, 3, "#4a4d50", caps=False)
    for k in range(r.randrange(2, 5)):
        t = r.uniform(.15, .85)
        px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        pz = za + (zb - za) * t + 2.1
        w = r.uniform(.55, .8)
        col = r.choice(CLOTH)
        m.quad("fabric", (px - c * w / 2, py - s * w / 2, pz), (px + c * w / 2, py + s * w / 2, pz - .06),
               (px + c * w / 2, py + s * w / 2, pz - r.uniform(.75, 1.05)), (px - c * w / 2, py - s * w / 2, pz - r.uniform(.7, 1.0)), col)


def _bed(m, cx, cy, along, r, hs):
    """A soil bed with a few flower tufts beside the path."""
    c, s = math.cos(along), math.sin(along)
    hw, hd = .8, .35
    ring = [(cx - c * hw - s * hd, cy - s * hw + c * hd), (cx + c * hw - s * hd, cy + s * hw + c * hd),
            (cx + c * hw + s * hd, cy + s * hw - c * hd), (cx - c * hw + s * hd, cy - s * hw - c * hd)]
    m.drape("soil", Polygon(ring), .07, 1.0, "#6f5f49")
    for k in range(r.randrange(2, 5)):
        t = r.uniform(-.7, .7)
        px, py = cx + c * t + r.uniform(-.12, .12), cy + s * t + r.uniform(-.12, .12)
        if hs.contains(Point(px, py)): continue
        zz = ground(px, py)
        hgt = r.uniform(.12, .22)
        col = r.choice(FLOWER)
        for (dx, dy) in ((.05, 0), (0, .05)):
            m.quad("fabric", (px - dx * 2, py - dy * 2, zz + hgt), (px + dx * 2, py + dy * 2, zz + hgt),
                   (px + dx, py + dy, zz + .02), (px - dx, py - dy, zz + .02), col)


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    P = _plan(cell)
    if not (P["fronts"] or P["paths"] or P["drives"]): return
    if lod:
        # far away: only the plot structure - the fence lines as flat strips and the driveways
        for fp in P["fronts"]:
            _fence(m, fp, lod, rng(fp_ls_key(fp), "fence"))
        for (pts, w, r) in P["drives"]:
            mat = r.choice(("gravel", "gravel", "paving_slab", "asphalt_old"))
            m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + .07, None if mat != "asphalt_old" else "#75767a")
        return
    # ---- near: the worn paths from the doors, the driveways, the fences
    for pts, w in P["paths"]:
        _path(m, pts, w, rng(tuple(pts), "p"))
    for (pts, w, r) in P["drives"]:
        mat = r.choice(("gravel", "gravel", "paving_slab", "asphalt_old"))
        m.ribbon(mat, pts, w, lambda xs, ys: ground(xs, ys) + .07, None if mat != "asphalt_old" else "#75767a")
        if mat == "gravel" and r.random() < .6:                  # a couple of weeds at the edges
            for _ in range(2):
                t = r.uniform(.2, .9)
                x = pts[0][0] + (pts[1][0] - pts[0][0]) * t + r.uniform(-w / 2, w / 2)
                y = pts[0][1] + (pts[1][1] - pts[0][1]) * t + r.uniform(-w / 2, w / 2)
                if not P["lane_x"].contains(Point(x, y)) and not P["hs"].contains(Point(x, y)):
                    m.tube("grass_dry", [(x, y, ground(x, y)), (x + r.uniform(-.1, .1), y + r.uniform(-.1, .1), ground(x, y) + r.uniform(.25, .5))], .02, 3, "#9aa06a", caps=False)
    for fp in P["fronts"]:
        _fence(m, fp, 0, rng(fp_ls_key(fp), "fence"))
    # ---- lod 0 only: the small life in the yards
    blds = D.in_cell("buildings", cell)
    inner, bpolys, lane_x, hs = P["inner"], P["bpolys"], P["lane_x"], P["hs"]
    n = 0
    for b in blds:
        if arch_of(b) != "house": continue
        r = rng(b["id"], "yard")
        e = b.main_edge() or {}
        i = e.get("i")
        if i is None: continue
        ring = b["ring"]
        p, q = np.asarray(ring[i], float), np.asarray(ring[(i + 1) % len(ring)], float)
        mid = (p + q) / 2
        nrm = _outward(ring, i, mid)
        cen = np.asarray(Polygon(ring).centroid.coords[0])
        back = cen - nrm * (max(b["box"]) / 2 + r.uniform(3.5, 6))
        # clothes line behind the house
        if r.random() < .5 and n < 12:
            x, y = back
            ang = math.atan2(nrm[1], nrm[0]) + math.pi / 2 + r.uniform(-.4, .4)
            c, s = math.cos(ang), math.sin(ang)
            if _free(x, y, inner, bpolys, lane_x, 1.2) and not any(hs.contains(Point(px, py)) for px, py in ((x + c * 2.6, y + s * 2.6), (x - c * 2.6, y - s * 2.6))):
                _clothesline(m, x, y, ang, r)
                n += 1
        # flower beds beside the front path
        if r.random() < .45:
            t = np.array([-nrm[1], nrm[0]])
            sides = [s for s in (1, -1) if r.random() < .6]
            for sgn in sides:
                cx, cy = mid + nrm * r.uniform(1.6, 2.6) + t * sgn * r.uniform(1.3, 2.0)
                if _free(cx, cy, inner, bpolys, lane_x, .8):
                    _bed(m, cx, cy, math.atan2(t[1], t[0]), r, hs)


def fp_ls_key(fp):
    """A stable key for the fence rng: the road line's start point and the run's middle."""
    c = fp["ls"].interpolate((fp["s0"] + fp["s1"]) / 2)
    return (round(fp["ls"].coords[0][0], 1), round(fp["ls"].coords[0][1], 1), round(c.x, 1), round(c.y, 1))


def place(cell):
    """Benches under the mapped trees, a table by the footway, bags by the garages."""
    P = _plan(cell)
    inner, lane, bpolys = P["inner"], P["lane"], P["bpolys"]
    roads, lines = _roadset(cell)
    blds = D.in_cell("buildings", cell)
    sf = surfaces(cell)
    pave = shapely.union_all([sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None and not sf[k].is_empty]) if any(sf.get(k) for k in ("pavement", "path_paved")) else None

    def zt(x, y):
        return float(ground(x, y)) + (.13 if pave is not None and pave.contains(Point(x, y)) else .02)

    def ok(x, y, gap=.6):
        if not inner.contains(Point(x, y)): return False
        if lane.contains(Point(x, y)) or P["hs"].contains(Point(x, y)): return False
        p = Point(x, y)
        return all(g.distance(p) > gap for g in bpolys)

    def road_dir(x, y):
        best, bd = 0.0, 1e9
        for ls in lines:
            cpt = ls.interpolate(ls.project(Point(x, y)))
            d = math.dist((x, y), (cpt.x, cpt.y))
            if d < bd:
                bd = d
                best = math.degrees(math.atan2(cpt.x - x, cpt.y - y))    # compass of the road from the spot
        return 90.0 - best                                                # props face +x

    # benches under the big trees, well away from the traffic
    trees = [p for p in D.points.get("tree", []) if p["cell"] == cell]
    taken = []
    for p in sorted(trees, key=lambda p: -(p.get("crown") or 8)):
        if len(taken) >= 6: break
        x, y = p["x"], p["y"]
        if not ok(x, y, 2.5): continue
        if any(math.dist((x, y), t) < 20 for t in taken): continue
        # not right by a road either
        if any(ls.distance(Point(x, y)) < 8 for ls in lines): continue
        taken.append((x, y))
        r = rng(x, y, "bench")
        yield "furniture/bench_iron", x, y, zt(x, y), road_dir(x, y) + r.uniform(-12, 12), r.uniform(.92, 1.05)

    # rest corner where the footway meets the Летоструй bend
    for (x, y, rot) in ((8094.5, 2722.5, 200), (8096.5, 2745.0, 160)):
        if ok(x, y, 1.2):
            yield "furniture/bench", x, y, zt(x, y), rot, 1.0
    for (x, y) in ((8145.0, 2741.0), (8167.0, 2729.0), (8121.0, 2779.0)):
        if ok(x, y, 1.5):
            yield "furniture/picnic_table", x, y, zt(x, y), rng(x, y, "pt").uniform(0, 180), 1.0

    # litter that gathers by the garage rows and the sheds
    for (x, y) in ((8117.5, 2694.0), (8060.5, 2658.0), (8017.0, 2724.5), (8007.5, 2764.0), (8156.0, 2701.5)):
        if ok(x, y, .8):
            r = rng(x, y, "bag")
            yield "furniture/trashbag", x, y, zt(x, y), r.uniform(0, 360), r.uniform(.8, 1.1)

    # utility cabinets of the quarter's own power
    for (x, y) in ((8158.5, 2703.5), (8010.0, 2761.5)):
        if ok(x, y, 1.0):
            yield "furniture/cabinet", x, y, zt(x, y), road_dir(x, y), 1.0

    if ok(8093.0, 2720.0, .8):
        yield "furniture/bin_steel", 8093.0, 2720.0, zt(8093.0, 2720.0), 40.0, 1.0
    for (x, y) in ((8113.0, 2760.5), (8091.8, 2721.8)):
        if ok(x, y, .5):
            yield "furniture/bollard", x, y, zt(x, y), 0.0, 1.0
    if ok(8124.5, 2663.0, 1.0):
        yield "furniture/hydrant", 8124.5, 2663.0, zt(8124.5, 2663.0), 0.0, 1.0