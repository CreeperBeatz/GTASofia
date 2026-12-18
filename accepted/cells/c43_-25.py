"""c43_-25 — the new villa subdivision around Трилистник / Арх. Иван Татаров / Бяла река (2005–2020).
What the cell files add on top of the buildings: paved driveway aprons from the street to the gate and
on to the front door, clipped frontage hedges with a gap at the gate, soil beds beside the walks,
and the waste spot (containers + bags) by the garages. lod1: nothing (the far view keeps buildings only)."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks import kit

PAD_DZ = .10          # paving above the terrain (grass .06, pavement .13)
BED_DZ = .08          # soil beds just above the grass
HEDGE_H = 1.05        # m, clipped hedge
GATE_W = 2.6          # m, gap in the hedge at the driveway
PAD_TINTS = ("#f4f1ea", "#eae6dd", "#e2ded4")     # light tints: the texture is only ever darkened


def _box(cell):
    return sbox(*D.cells[cell]["bounds"])


def _roads(cell, pad=45):
    bx = D.cells[cell]["bounds"]
    area = sbox(bx[0] - pad, bx[1] - pad, bx[2] + pad, bx[3] + pad)
    return [R.line(r) for r in R.drivable() if R.line(r).intersects(area)]


def _proj(p, lns):
    """Nearest point of any road line to p."""
    best = None
    for ln in lns:
        q = ln.interpolate(ln.project(p))
        d = (q.x - p.x) ** 2 + (q.y - p.y) ** 2
        if best is None or d < best[0]: best = (d, q)
    return best[1] if best else None


def _split_free(pts, ok):
    """Split a polyline where `ok(x, y)` turns false; keep runs of >= 2 points."""
    out, run = [], []
    for a, b in zip(pts, pts[1:]):
        n = max(2, int(math.dist(a, b) / .7))
        if all(ok(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n + 1)):
            if not run: run = [a]
            run.append(b)
        elif len(run) >= 2:
            out.append(run); run = []
    if len(run) >= 2: out.append(run)
    return out


def _front(b):
    """(edge record, midpoint, along-edge unit vector) of the most road-facing free edge, else None."""
    es = [e for e in b["edges"] if e.get("road") and (e.get("party") or 0) < .5]
    if not es: return None
    e = min(es, key=lambda e: e["road_dist"])
    ring, i = b["ring"], e["i"]
    p0 = ((ring[i][0] + ring[(i + 1) % len(ring)][0]) / 2, (ring[i][1] + ring[(i + 1) % len(ring)][1]) / 2)
    L = e["len"] or 1.0
    v = ((ring[(i + 1) % len(ring)][0] - ring[i][0]) / L, (ring[(i + 1) % len(ring)][1] - ring[i][1]) / L)
    return e, p0, v


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    bx = _box(cell)
    road = sf.get("carriageway")
    pav = sf.get("pavement")
    blocked = shapely.union_all([g for g in (road, pav) if g is not None]) if (road is not None or pav is not None) else None
    if blocked is not None: shapely.prepare(blocked)
    inset = bx.buffer(1.0)

    def free(x, y):
        return (inset.contains(Point(x, y)) and not R.in_lane(x, y, .35)
                and (blocked is None or not blocked.contains(Point(x, y))))
    foot = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == cell])
    shapely.prepare(foot)
    lns = _roads(cell)
    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "yard")
        if (b.get("kind") or "").lower() == "construction": continue
        f = _front(b)
        if not f: continue
        e, p0, v = f
        q = _proj(Point(*p0), lns)
        if q is None: continue
        ux, uy = q.x - p0[0], q.y - p0[1]
        L = math.hypot(ux, uy)
        if L < 2.5: continue
        ux, uy = ux / L, uy / L
        n = e["normal"]                                    # outward from the wall
        d_ap = min(L + 1.5, 18.0)                          # driveway reaches the carriageway
        d_gate = min(max(.55 * L, 3.5), 13.0)
        apron = LineString([(p0[0] + ux * d_ap, p0[1] + uy * d_ap), (p0[0] + ux * d_gate, p0[1] + uy * d_gate)])
        walk = LineString([(p0[0] + ux * d_gate, p0[1] + uy * d_gate), p0])
        pad = shapely.union_all([apron.buffer(1.6, cap_style=2), walk.buffer(.62, cap_style=2)])
        pad = pad.difference(road.buffer(.25)).difference(foot).intersection(bx)
        if not pad.is_empty and pad.area > 3:
            m.drape("paving_slab", pad, PAD_DZ, 2, r.choice(PAD_TINTS))
        # ---- frontage hedge with a gate gap at the driveway (about a third of the plots)
        if r.random() < .38 and e["len"] >= 7:
            off = 1.5
            A = (p0[0] + v[0] * (e["len"] / 2) + n[0] * off, p0[1] + v[1] * (e["len"] / 2) + n[1] * off)
            B = (p0[0] - v[0] * (e["len"] / 2) + n[0] * off, p0[1] - v[1] * (e["len"] / 2) + n[1] * off)
            vx, vy = B[0] - A[0], B[1] - A[1]
            LL = math.hypot(vx, vy) or 1.0
            g = (p0[0] + ux * d_gate, p0[1] + uy * d_gate)
            t = ((g[0] - A[0]) * vx + (g[1] - A[1]) * vy) / (LL * LL)
            segs = [(0.0, max(0.0, t - GATE_W / 2 / LL)), (min(1.0, t + GATE_W / 2 / LL), 1.0)]
            for t0, t1 in segs:
                if t1 - t0 < .15: continue
                P = [(A[0] + vx * t0, A[1] + vy * t0), (A[0] + vx * t1, A[1] + vy * t1)]
                for run in _split_free(P, free):
                    kit.hedge(m, run, [ground(x, y) for x, y in run], HEDGE_H, 0, r)
        # ---- a soil bed beside the gate on the side away from the driveway
        if r.random() < .32 and e["len"] >= 6:
            g = (p0[0] + ux * d_gate, p0[1] + uy * d_gate)
            side = 1.0 if (g[0] - p0[0]) * v[0] + (g[1] - p0[1]) * v[1] <= 0 else -1.0
            fc = (p0[0] + n[0] * 2.1 + v[0] * side * (e["len"] * .28), p0[1] + n[1] * 2.1 + v[1] * side * (e["len"] * .28))
            hw, hd = min(1.6, e["len"] * .3), .55
            bed = Polygon([(fc[0] + v[0] * hw + n[0] * hd, fc[1] + v[1] * hw + n[1] * hd),
                           (fc[0] + v[0] * hw - n[0] * hd, fc[1] + v[1] * hw - n[1] * hd),
                           (fc[0] - v[0] * hw - n[0] * hd, fc[1] - v[1] * hw - n[1] * hd),
                           (fc[0] - v[0] * hw + n[0] * hd, fc[1] - v[1] * hw + n[1] * hd)])
            bed = bed.difference(foot).intersection(bx)
            if not bed.is_empty and bed.area > 2:
                m.drape("soil", bed, BED_DZ, 2)


def place(cell):
    """The waste spot of the garage cooperative: containers and bags that did not fit, by the garages."""
    lns = _roads(cell)
    foot = shapely.union_all([b.poly() for b in D.buildings if b["cell"] == cell])
    shapely.prepare(foot)
    for b in D.in_cell("buildings", cell):
        if (b.get("kind") or "").lower() not in ("garage", "garages"): continue
        r = rng(b["id"], "waste")
        cx, cy = b["centre"]
        q = _proj(Point(cx, cy), lns)
        if q is None: continue
        dx, dy = q.x - cx, q.y - cy
        L = math.hypot(dx, dy) or 1.0
        dx, dy = dx / L, dy / L
        spot = None
        for a in (0, .9, -.9, 1.8, -1.8):               # by the garage, out of any neighbouring wall
            ca, sa = math.cos(a), math.sin(a)
            x, y = cx + (dx * ca - dy * sa) * 3.6, cy + (dx * sa + dy * ca) * 3.6
            if not R.in_lane(x, y, .5) and not foot.contains(Point(x, y)):
                spot = (x, y); break
        if spot is None: continue
        x, y = spot
        ang = math.degrees(math.atan2(dy, dx)) + 90 + r.uniform(-8, 8)
        yield "furniture/container", x, y, ground(x, y), ang, 1.0
        for _ in range(int(r.choice((0, 1, 2, 3)))):
            xx, yy = x + r.uniform(-2.0, 2.0), y + r.uniform(-2.0, 2.0)
            if R.in_lane(xx, yy, .5) or foot.contains(Point(xx, yy)): continue
            yield "furniture/trashbag", xx, yy, ground(xx, yy), r.uniform(0, 360), r.uniform(.8, 1.1)