"""c46_03: the national guard's yard - a brick barracks with corridor rails, two depot
halls with big doors, small houses with gardens, one new 6-floor block on the north edge.
build(): worn soil paths from the service road to the depot and barracks doors.
place(): street lamps on the service roads, a bench and bin by the barracks door,
two cars parked on the verge by the new block.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CAR = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "q7", "minivan", "vaz"]
_DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "bare": .06, "industrial": .06,
       "parking": .00, "path_unpaved": .02, "carriageway": .00}
_STAND = ("pavement", "path_paved", "grass", "yard", "bare", "parking", "path_unpaved", "industrial")


def _sur(cell):
    sf = surfaces(cell)
    for g in sf.values():
        if g is not None and not g.is_empty:
            shapely.prepare(g)
    return sf


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(pt):
            return k
    return None


def _in_box(x, y, cell, m=1.0):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return x0 + m <= x < x1 - m and y0 + m <= y < y1 - m


def _geom(b, e):
    ring = b["ring"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
    nx, ny = dy / L, -dx / L
    cx, cy = b["centre"]
    if nx * ((p[0] + q[0]) / 2 - cx) + ny * ((p[1] + q[1]) / 2 - cy) < 0:
        nx, ny = -nx, -ny
    return (p[0], p[1]), L, (dx / L, dy / L), (nx, ny)


def _doorwall(b, min_len=2.7):
    best = None
    for e in b["edges"]:
        if e["party"] >= .5 or e.get("road_dist") is None:
            continue
        p, L, udir, nrm = _geom(b, e)
        if L < min_len:
            continue
        if best is None or e["road_dist"] < best[0]:
            best = (e["road_dist"], p, L, udir, nrm)
    return best


def _rect(cx, cy, adeg, hl, hw):
    c, s = math.cos(math.radians(adeg)), math.sin(math.radians(adeg))
    return Polygon([(cx + u * hl * c - v * hw * s, cy + u * hl * s + v * hw * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


# ------------------------------------------------------------------ build: worn paths
def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sur(cell)
    for bid in ("w166110016", "w383165066", "w166109926"):
        b = next((t for t in D.buildings if t["id"] == bid), None)
        if b is None:
            continue
        dw = _doorwall(b)
        if dw is None or dw[0] < 3.0:
            continue
        d, p, L, udir, nrm = dw
        ln = max(2.0, min(d - .5, 30.0))
        cx, cy = p[0] + udir[0] * L / 2 + nrm[0] * (ln / 2 + .4), p[1] + udir[1] * L / 2 + nrm[1] * (ln / 2 + .4)
        poly = _rect(cx, cy, math.degrees(math.atan2(nrm[1], nrm[0])), ln / 2, .9)
        for kind in ("yard", "bare", "grass"):
            g = sf.get(kind)
            if g is None or g.is_empty:
                continue
            piece = poly.intersection(g)
            if piece.is_empty or piece.area < .5:
                continue
            m.drape("soil", piece, _DZ.get(kind, .06) + .02, 1.5)


# ------------------------------------------------------------------ place
def place(cell):
    sf = _sur(cell)
    out, taken = [], []
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    bb = SBox(x0 - 40, y0 - 40, x1 + 40, y1 + 40)

    # ---- street lamps
    for rd in D.in_cell("roads", cell):
        if rd["kind"] in ("footway", "steps", "path", "cycleway", "pedestrian", "track", "construction", "bridleway") or len(rd["pts"]) < 2:
            continue
        ln = LineString(rd["pts"])
        part = ln.intersection(bb)
        if part.is_empty or part.length < 20:
            continue
        r = rng(rd["id"], "lamp")
        w = rd.get("width") or 6.0
        step = 32.0 + r.uniform(-3, 5)
        s = 12.0 + r.uniform(0, 12)
        while s < part.length - 8:
            p = part.interpolate(s)
            a1 = part.interpolate(min(part.length, s + .5)); a0 = part.interpolate(max(0, s - .5))
            ddeg = math.degrees(math.atan2(a1.y - a0.y, a1.x - a0.x))
            px, py = -math.sin(math.radians(ddeg)), math.cos(math.radians(ddeg))
            for side in (1, -1):
                off = w / 2 + 1.0 + r.uniform(0, .5)
                qx, qy = p.x + px * off * side, p.y + py * off * side
                if not _in_box(qx, qy, cell, 1.5):
                    continue
                c = _cls(sf, qx, qy)
                if c not in _STAND or R.in_lane(qx, qy):
                    continue
                if any(math.dist((qx, qy), t) < 14 for t in taken):
                    continue
                taken.append((qx, qy))
                rot = math.degrees(math.atan2(p.y - qy, p.x - qx))
                out.append(("lights/lamp_steel", qx, qy, ground(qx, qy) + _DZ.get(c, 0.0), rot, .95))
                break
            s += step

    # ---- bench and bin by the barracks door
    b = next((t for t in D.buildings if t["id"] == "w166110016"), None)
    if b is not None:
        dw = _doorwall(b)
        if dw is not None:
            _, p, L, udir, nrm = dw
            a = math.degrees(math.atan2(udir[1], udir[0]))
            bx, by = p[0] + udir[0] * L * .5 + nrm[0] * 2.2, p[1] + udir[1] * L * .5 + nrm[1] * 2.2
            c = _cls(sf, bx, by)
            if c in _STAND and not R.in_lane(bx, by) and _in_box(bx, by, cell, .5):
                out.append(("furniture/bench", bx, by, ground(bx, by) + _DZ.get(c, 0.0), a, 1.0))
                taken.append((bx, by))
                sx, sy = bx + udir[0] * 2.2, by + udir[1] * 2.2
                c2 = _cls(sf, sx, sy)
                if c2 in _STAND and not R.in_lane(sx, sy):
                    out.append(("furniture/bin_steel", sx, sy, ground(sx, sy) + _DZ.get(c2, 0.0), a, 1.0))

    # ---- a row of street trees along the diagonal service road
    r = rng(cell, "row")
    for rd in D.in_cell("roads", cell):
        if rd["kind"] in ("path", "footway", "cycleway"):
            continue
        ln = LineString(rd["pts"])
        part = ln.intersection(bb)
        if part.is_empty or part.length < 100:
            continue
        w = rd.get("width") or 4.0
        s = 15.0 + r.uniform(0, 10)
        side = 1 if r.random() < .5 else -1
        while s < part.length - 10:
            p = part.interpolate(s)
            a1 = part.interpolate(min(part.length, s + .5)); a0 = part.interpolate(max(0, s - .5))
            ddeg = math.degrees(math.atan2(a1.y - a0.y, a1.x - a0.x))
            px, py = -math.sin(math.radians(ddeg)), math.cos(math.radians(ddeg))
            off = w / 2 + 2.6 + r.uniform(0, 1.5)
            tx, ty = p.x + px * off * side, p.y + py * off * side
            c = _cls(sf, tx, ty)
            s += 16.0 + r.uniform(-2, 4)
            if c not in ("grass", "yard", "bare") or R.in_lane(tx, ty) or not _in_box(tx, ty, cell, 2):
                continue
            if any(math.dist((tx, ty), t) < 9 for t in taken):
                continue
            taken.append((tx, ty))
            out.append(("trees/" + r.choice(["lime", "ash", "maple"]), tx, ty, ground(tx, ty) + _DZ.get(c, 0.0), r.uniform(0, 360), r.uniform(.62, .85)))
        break

    # ---- two cars on the verge by the new block
    b = next((t for t in D.buildings if t["id"] == "w166110751"), None)
    r = rng("w166110751", "park")
    if b is not None:
        best = None
        for rd in D.in_cell("roads", cell):
            if rd["kind"] in ("path", "footway", "cycleway"):
                continue
            ln = LineString(rd["pts"])
            d = ln.distance(Point(b["centre"]))
            if best is None or d < best[0]:
                best = (d, ln, rd)
        if best is not None and best[0] < 30:
            _, ln, rd = best
            w = rd.get("width") or 4.0
            s = ln.project(Point(b["centre"]))
            c0 = ln.interpolate(s)
            vx, vy = b["centre"][0] - c0.x, b["centre"][1] - c0.y
            vl = math.hypot(vx, vy) or 1.0
            a = math.degrees(math.atan2(ln.interpolate(min(ln.length, s + .5)).y - ln.interpolate(max(0, s - .5)).y,
                                        ln.interpolate(min(ln.length, s + .5)).x - ln.interpolate(max(0, s - .5)).x))
            for ds in (-4.5, 3.0):
                q = ln.interpolate(max(0, min(ln.length, s + ds)))
                cx, cy = q.x + vx / vl * (w / 2 + 2.2), q.y + vy / vl * (w / 2 + 2.2)
                c = _cls(sf, cx, cy)
                if c in (None, "building", "water", "tram_bed"):
                    continue
                if R.in_lane(cx, cy) or R.blocks_lane(cx, cy, a, 2.3, .95):
                    continue
                if any(math.dist((cx, cy), t) < 3.2 for t in taken):
                    continue
                taken.append((cx, cy))
                out.append(("vehicles/" + r.choice(CAR), cx, cy, ground(cx, cy) + _DZ.get(c, 0.0), a, 1.0))

    yield from out