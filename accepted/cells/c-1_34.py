"""c-1_34: the villa edge of Lyulin NE - small gardens, garage courts and worn paths
between the 1-2 storey houses, plus a little street furniture at the Slivnica /
Filipovsko shose triangle. Everything here is own geometry on top of the shared
ground: fences, garden plots, clothes lines, dirt paths, parked cars."""
import math
import functools
import shapely
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.build import arch_of

CELL = "c-1_34"
BOX = cell_box(CELL)

# ---- sizes (metres) ---------------------------------------------------------
FENCE_WIRE_H = 1.55          # wire fence on concrete posts
FENCE_WALL_H = 0.45          # low plaster wall under the wire
FENCE_PLANK_H = 1.62         # concrete plank fence
HEDGE_H = 1.2
POST_STEP = 2.2              # fence post spacing
GATE_W = 2.6                 # opening people actually use
PANEL_MAX = 5.5              # longest a fence panel run goes without a joint
PATH_W = 1.3                 # worn dirt path
YARD_MIN, YARD_MAX = 35.0, 4000.0

ROADSIDE = ("pavement", "path_paved", "path_unpaved", "carriageway", "parking")
PLASTER_F = ["#cfc4b0", "#c9b896", "#d5cbb8", "#bfb49f", "#c8bfae", "#d0c2a4"]
PLANK_C = ["#b2ac9f", "#a9a396", "#b8b2a4", "#9f998c"]
POST_C = "#9b958a"
WIRE_C = "#7d766b"
SOIL_C = "#b9a88e"
HEDGE_C = "#4f6a42"
HEDGE_TOP = "#587349"
WOOD_C = "#7a5c3e"


def _polys(g):
    if g is None:
        return []
    if g.geom_type == "Polygon":
        return [g]
    if g.geom_type == "MultiPolygon":
        return list(g.geoms)
    return []


def _coords_of(p):
    gt = getattr(p, "geom_type", None)
    if gt == "Polygon":
        return list(p.exterior.coords)
    if gt == "LineString":
        return list(p.coords)
    if isinstance(p, (list, tuple)) and len(p) and isinstance(p[0], (list, tuple)):
        return list(p)
    return None


def _cls_factory(sf):
    order = [k for k in ("building", "cut", "carriageway", "tram_bed", "water", "pavement",
                         "path_paved", "path_unpaved", "parking", "cycleway", "steps",
                         "flowerbed", "pitch", "playground", "wood", "grass", "bare",
                         "industrial", "yard")
             if sf.get(k) is not None and getattr(sf[k], "geom_type", "") in ("Polygon", "MultiPolygon")]
    for k in order:
        shapely.prepare(sf[k])
    prep = [(k, sf[k]) for k in order]

    def cls(x, y):
        p = Point(x, y)
        for k, g in prep:
            if shapely.covers(g, p):
                return k
        return None
    return cls


def _big_roads():
    """Lane lines of tertiary and up near the cell - no garden fences on these."""
    minx, miny, maxx, maxy = BOX.bounds
    out = []
    for r in D.roads:
        if R.RANK.get(r["kind"], 0) < 11:
            continue
        co = _coords_of(r["pts"])
        if not co or len(co) < 2:
            continue
        xs = [q[0] for q in co]
        ys = [q[1] for q in co]
        if max(xs) < minx - 80 or min(xs) > maxx + 80 or max(ys) < miny - 80 or min(ys) > maxy + 80:
            continue
        g = LineString(co)
        shapely.prepare(g)
        out.append(g)
    return out


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
            for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def _outward(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1e-9
    return (dx / L, dy / L, dy / L, -dx / L)          # along, (outward nx, ny)


def _edge_ok(yard, cls, a, b, nx, ny):
    """A yard edge is fenceable when it stays clear of buildings and lanes:
    samples just inside must be open yard, samples just outside clear of the lane."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(2, int(L / 1.5))
    for k in range(n + 1):
        t = k / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        ix, iy = x - nx * 0.35, y - ny * 0.35
        if not yard.covers(Point(ix, iy)) or cls(ix, iy) == "building":
            return False
        if R.in_lane(x + nx * 0.3, y + ny * 0.3, 0.15):
            return False
    return True


def _trim_lane(line, pad=0.35):
    """Longest stretch of a polyline that stays out of the traffic lanes."""
    pts = []
    for a, b in zip(line[:-1], line[1:]):
        n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1])))
        for k in range(n + 1):
            t = k / n
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    best, cur = [], []
    for x, y in pts:
        if R.in_lane(x, y, pad):
            if len(cur) > len(best):
                best = cur
            cur = []
        else:
            cur.append((x, y))
    if len(cur) > len(best):
        best = cur
    return LineString(best) if len(best) >= 2 else None


def _offset_strip(line, w):
    """Rectangle strip of width w around a 2-3 point polyline."""
    parts = []
    for a, b in zip(line[:-1], line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1e-9
        ux, uy = dx / L, dy / L
        px, py = uy * w / 2, -ux * w / 2
        parts.append(Polygon([(a[0] + px, a[1] + py), (b[0] + px, b[1] + py),
                              (b[0] - px, b[1] - py), (a[0] - px, a[1] - py)]))
    for p in line:
        parts.append(Point(p).buffer(w / 2, 8))
    return unary_union(parts)


@functools.lru_cache(None)
def _plan(cell):
    """What to put in this cell's gardens: fences, paths, lines, cars. Deterministic.

    The shared ground module (gen/ground/barriers._gardens) already fences the
    pavement-side edges of house yards, so this cell only fences the frontages
    it leaves open: shops, brick houses, garages and yards no house touches.
    The claim test below mirrors that module's acceptance rule."""
    sf = surfaces(cell)
    cls = _cls_factory(sf)
    big = _big_roads()
    blds = unary_union(_polys(sf.get("building"))) if sf.get("building") is not None else None
    yards = [q for q in _polys(sf.get("yard")) if YARD_MIN <= q.area <= YARD_MAX]
    hp = [Polygon(b.ring) for b in D.buildings if b["cell"] == cell and arch_of(b) == "house"]
    pav = sf.get("pavement")
    pb = pav.buffer(0.9) if pav is not None and not pav.is_empty else None
    out = {"fences": [], "paths": [], "lines": [], "beds": [], "cars": [], "benches": []}
    garages = [b for b in D.buildings if b["cell"] == cell
               and b["kind"] in ("garage", "shed") and b.get("levels", 1) <= 2]
    for i, yard in enumerate(yards):
        ring = _ccw(list(yard.exterior.coords)[:-1])
        r = rng(cell, "yard", i, round(yard.centroid.x, 1), round(yard.centroid.y, 1))
        shareable = yard.area >= 60 and any(yard.distance(h) < 14 for h in hp)
        edges = []                                   # dict per ring edge >= 1 m
        for k in range(len(ring)):
            a, b = ring[k], ring[(k + 1) % len(ring)]
            ux, uy, nx, ny = _outward(a, b)
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 1.0:
                continue
            mx, my = (a[0] + b[0]) / 2 + nx * 1.4, (a[1] + b[1]) / 2 + ny * 1.4
            claimed = False
            if shareable and pb is not None:
                claimed = LineString([a, b]).intersection(pb).length > 1.0
            edges.append({"k": k, "L": L, "a": a, "b": b, "nx": nx, "ny": ny,
                          "road": cls(mx, my) in ROADSIDE, "claimed": claimed,
                          "mx": mx, "my": my})
        if not edges:
            continue
        # the shared module skips chained runs under 3 m - un-claim those too
        if shareable and pb is not None:
            byk = {e["k"]: e for e in edges}
            ks_ = sorted(e["k"] for e in edges if e["claimed"])
            if ks_:
                groups, cur = [], [ks_[0]]
                for k in ks_[1:]:
                    if k == cur[-1] + 1:
                        cur.append(k)
                    else:
                        groups.append(cur)
                        cur = [k]
                groups.append(cur)
                if len(groups) > 1 and groups[0][0] == 0 and groups[-1][-1] == len(ring) - 1:
                    groups[0] = groups.pop() + groups[0]          # wrap-around merge
                for g in groups:
                    if sum(byk[j]["L"] for j in g) < 3.0:
                        for j in g:
                            byk[j]["claimed"] = False
        roads_edges = sorted((e for e in edges if e["road"]), key=lambda e: -e["L"])
        if not roads_edges:
            continue
        e0 = roads_edges[0]
        ux, uy = (e0["b"][0] - e0["a"][0]) / e0["L"], (e0["b"][1] - e0["a"][1]) / e0["L"]
        gate_s = e0["L"] * (0.35 + 0.3 * r.random())  # gate not always in the middle
        gx, gy = e0["a"][0] + ux * gate_s, e0["a"][1] + uy * gate_s
        # my fence: first roadside edge the shared module leaves open, no
        # tertiary-or-up road runs along, it stays clear of buildings/lanes
        # and it is long enough to read as a fence
        fe = None
        for e in roads_edges:
            if e["claimed"] or e["L"] < 3.0:
                continue
            if any(g.distance(Point(e["mx"], e["my"])) < 10.0 for g in big):
                continue
            if not _edge_ok(yard, cls, e["a"], e["b"], e["nx"], e["ny"]):
                continue
            fe = e
            break
        tgt = None
        if blds is not None:
            _, q = nearest_points(Point(gx, gy), blds)
            tgt = (q.x, q.y)
        if fe is not None:
            a, b, nx, ny, L = fe["a"], fe["b"], fe["nx"], fe["ny"], fe["L"]
            fux, fuy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            fgs = L * (0.35 + 0.3 * r.random())
            for _ in range(6):                         # gate where people can actually stand
                fgx, fgy = a[0] + fux * fgs, a[1] + fuy * fgs
                if not R.in_lane(fgx + nx * 0.3, fgy + ny * 0.3, 0.3) and cls(fgx - nx * 0.3, fgy - ny * 0.3) != "building":
                    break
                fgs = L * (0.2 + 0.6 * r.random())
            else:
                fe = None
        if fe is not None:
            a, b, nx, ny, L = fe["a"], fe["b"], fe["nx"], fe["ny"], fe["L"]
            fux, fuy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            kind = r.choices(["wire", "wall", "plank", "hedge"], [24, 34, 22, 20])[0]
            out["fences"].append((a, b, nx, ny, kind, (fgx, fgy), [fe]))
            # worn path: from the road through the gate to the front door side
            out_pt = (fgx + nx * 1.6, fgy + ny * 1.6)
            if tgt:
                dx, dy = fgx - tgt[0], fgy - tgt[1]
                d = math.hypot(dx, dy) or 1e-9
                ap = (tgt[0] + dx / d * 1.3, tgt[1] + dy / d * 1.3)
                line = [out_pt, (fgx, fgy), ap] if math.hypot(ap[0] - fgx, ap[1] - fgy) > 2.0 else [out_pt, (fgx, fgy)]
                tl = _trim_lane(line)
                if tl is not None and tl.length >= 1.5:
                    out["paths"].append(_offset_strip(list(tl.coords), PATH_W).intersection(BOX))
            # flower bed along the inside of the fence
            if r.random() < 0.6:
                s0 = 0.8 + 2.0 * r.random()
                s1 = min(L - 0.8, s0 + 4.0 + 6.0 * r.random())
                if s1 - s0 > 2.0:
                    f1 = (a[0] + fux * s0 - nx * 0.75, a[1] + fuy * s0 - ny * 0.75)
                    f2 = (a[0] + fux * s1 - nx * 0.75, a[1] + fuy * s1 - ny * 0.75)
                    out["beds"].append(_offset_strip([f1, f2], 0.9).intersection(yard).intersection(BOX))
        # clothes line between two points in the yard, away from the house
        if r.random() < 0.55 and tgt:
            dx, dy = gx - tgt[0], gy - tgt[1]
            d = math.hypot(dx, dy) or 1e-9
            cx, cy = tgt[0] + dx / d * min(6.0, d * 0.55), tgt[1] + dy / d * min(6.0, d * 0.55)
            px, py = -dy / d, dx / d
            half = 2.2 + 1.3 * r.random()
            p1 = (cx - px * half, cy - py * half)
            p2 = (cx + px * half, cy + py * half)
            if cls(*p1) == "yard" and cls(*p2) == "yard":
                out["lines"].append((p1, p2))
    # cars parked in the garage courts: scan each garage on its own, the courts
    # are small yards of their own and have no gate to anchor to
    for gi, g in enumerate(garages):
        gc = g["centre"]
        r = rng(cell, "court", gi, round(gc[0], 1), round(gc[1], 1))
        if r.random() < 0.45:
            continue
        spot = None
        for k in range(12):
            ang = math.tau * k / 12 + r.random() * 0.3
            for off in (4.6, 5.6, 6.6):
                cx, cy = gc[0] + math.cos(ang) * off, gc[1] + math.sin(ang) * off
                if cls(cx, cy) not in ("yard", "bare", "grass", "ground", "dirt", "parking"):
                    continue
                if R.in_lane(cx, cy, 0.6):
                    continue
                bad = False
                for s in (-1.7, 1.7):
                    px, py = cx - math.sin(ang) * s, cy + math.cos(ang) * s
                    if R.in_lane(px, py, 0.3) or cls(px, py) == "building":
                        bad = True
                if bad:
                    continue
                spot = (cx, cy, ang)
                break
            if spot:
                break
        if not spot:
            continue
        cx, cy, ang = spot
        rot = math.degrees(ang) + 90                      # nose-in towards the garage
        out["cars"].append((cx, cy, rot))
    # benches at the triangle: where people stand for the bus
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        for off in (1.0, 1.6, 2.2, 3.0, 4.0):
            for s in (1, -1):
                bang = p.get("road_dir", 0.0)
                pa = math.radians(bang + 90 * s)
                x, y = p["x"] + math.cos(pa) * off, p["y"] + math.sin(pa) * off
                if cls(x, y) in ("pavement", "path_paved") and not R.in_lane(x, y, 0.3):
                    out["benches"].append((x, y, bang))
                    break
            if out["benches"] and out["benches"][-1][0] == x:
                break
        if len(out["benches"]) >= 2:
            break
    return out


def _panels(s0, s1, cell, ax, ay, base, tag):
    """Split a fence run into patched-together panels; yields (c, Lr, color, jitter)."""
    L = s1 - s0
    n = max(1, round(L / PANEL_MAX))
    w = L / n
    r = rng(cell, tag, round(ax, 1), round(ay, 1))
    for k in range(n):
        col = PLASTER_F[int(r.random() * len(PLASTER_F))] if base is None else PLANK_C[int(r.random() * len(PLANK_C))]
        jit = 0.0 if base is not None else (r.random() - 0.5) * 0.10
        yield s0 + k * w, w, col, jit


def _fence(m, cell, a, b, nx, ny, kind, gate, side):
    """One fenced frontage with a gate gap where the worn path crosses."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    gx, gy = gate
    gs = (gx - a[0]) * ux + (gy - a[1]) * uy
    has_gate = 0.4 < gs < L - 0.4
    runs = [(0.0, L)]
    if has_gate:
        runs = [(0.0, gs - GATE_W / 2), (gs + GATE_W / 2, L)]
    z = ground((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    ang = math.degrees(math.atan2(uy, ux))
    for s0, s1 in runs:
        if s1 - s0 < 0.5:
            continue
        Lr = s1 - s0
        if kind == "hedge":
            cx, cy = a[0] + ux * (s0 + s1) / 2, a[1] + uy * (s0 + s1) / 2
            m.box("hedge", (cx, cy, z + HEDGE_H / 2 - 0.05), (Lr, 0.5, HEDGE_H), rot=ang, color=HEDGE_C, bottom=False)
            m.box("hedge", (cx, cy, z + HEDGE_H - 0.02), (Lr * 0.985, 0.34, 0.3), rot=ang, color=HEDGE_TOP, bottom=False)
            continue
        if kind == "plank":
            for ps0, pw, col, jit in _panels(s0, s1, cell, a[0], a[1], True, "plank"):
                h = FENCE_PLANK_H + jit
                cx, cy = a[0] + ux * (ps0 + pw / 2), a[1] + uy * (ps0 + pw / 2)
                m.box("concrete_panel", (cx, cy, z + h / 2 - 0.05), (pw - 0.05, 0.06, h), rot=ang, color=col)
            n = max(2, int(Lr / POST_STEP) + 1)
            for k in range(n):
                s = s0 + Lr * k / (n - 1)
                m.box("concrete", (a[0] + ux * s, a[1] + uy * s, z + 0.86), (0.13, 0.13, 1.72), rot=ang, color=POST_C)
                m.box("concrete", (a[0] + ux * s, a[1] + uy * s, z + 1.75), (0.17, 0.17, 0.06), rot=ang, color="#8e887d")
            continue
        # wire fence, optionally on a low plaster wall
        if kind == "wall":
            for ps0, pw, col, jit in _panels(s0, s1, cell, a[0], a[1], False, "wall"):
                cx, cy = a[0] + ux * (ps0 + pw / 2), a[1] + uy * (ps0 + pw / 2)
                m.box("plaster", (cx, cy, z + FENCE_WALL_H / 2 - 0.05), (pw - 0.04, 0.16, FENCE_WALL_H), rot=ang, color=col)
            z0 = z + FENCE_WALL_H
        else:
            z0 = z
        h = FENCE_WIRE_H - (FENCE_WALL_H if kind == "wall" else 0)
        n = max(2, int(Lr / POST_STEP) + 1)
        for k in range(n):
            s = s0 + Lr * k / (n - 1)
            m.box("concrete", (a[0] + ux * s, a[1] + uy * s, z0 + h / 2 - 0.05), (0.06, 0.06, h + 0.08), rot=ang, color=POST_C)
        for t, rad in ((0.16, 0.014), (0.40, 0.014), (0.64, 0.014), (0.88, 0.014), (0.985, 0.018)):
            m.tube("metal_dark", [(a[0] + ux * s0, a[1] + uy * s0, z0 + h * t), (a[0] + ux * s1, a[1] + uy * s1, z0 + h * t)],
                   rad, 4, WIRE_C, caps=False)
    # gate posts only where the gate really is
    if has_gate:
        for s in (gs - GATE_W / 2, gs + GATE_W / 2):
            m.box("concrete", (a[0] + ux * s, a[1] + uy * s, z + 0.78), (0.09, 0.09, 1.56), rot=ang, color=POST_C)


def build(cell, m, lod):
    if lod >= 1:
        return                                      # far view: the shared ground is enough
    pl = _plan(cell)
    for a, b, nx, ny, kind, gate, side in pl["fences"]:
        _fence(m, cell, a, b, nx, ny, kind, gate, side)
    for g in pl["paths"]:
        m.drape("soil", g, dz=0.09, step=2.0, color=SOIL_C)
    for g in pl["beds"]:
        m.drape("soil", g, dz=0.12, step=2.0, color="#8a6f4d")
    for p1, p2 in pl["lines"]:
        z1, z2 = ground(*p1), ground(*p2)
        for p, zz in ((p1, z1), (p2, z2)):
            m.box("wood", (p[0], p[1], zz + 1.1), (0.09, 0.09, 2.2), color=WOOD_C)
        for t in (1.9, 1.55):
            m.tube("metal_dark", [(p1[0], p1[1], z1 + t), (p2[0], p2[1], z2 + t)], 0.006, 4, "#8d8880", caps=False)


def place(cell):
    pl = _plan(cell)
    for x, y, rot in pl["benches"]:
        yield "furniture/bench_iron", x, y, ground(x, y) + 0.13, rot + 90, 1.0
    cars = ("punto", "hatch", "logan", "wagon", "vaz", "ducato", "compact", "saloon")
    for i, (x, y, rot) in enumerate(pl["cars"]):
        yield "vehicles/" + cars[i % len(cars)], x, y, ground(x, y) + 0.06, rot, 1.0