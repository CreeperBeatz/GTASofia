"""c47_02: garage cooperative on the gravel street "Проф. Петър Мутафчиев".
Rows of single-floor garages with shutter doors, a few rusty sheet sheds, one big hall.
build(): painted parking bays in front of the garage doors (clipped to the yard, not the road).
place(): parked cars in front of the doors, steel bins at the row ends, street lamps, a container.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces
from ks import roads as R

CAR = ["punto", "compact", "hatch", "hatch5", "logan", "suzuki", "saloon", "merc", "wagon", "tucson", "q7", "minivan", "vaz", "ducato"]
_DZ = {"pavement": .13, "path_paved": .13, "grass": .06, "yard": .06, "bare": .06, "industrial": .06,
       "parking": .00, "path_unpaved": .02, "carriageway": .00}
_STAND = ("pavement", "path_paved", "grass", "yard", "bare", "parking", "path_unpaved", "industrial")
_YARD = ("yard", "bare", "industrial", "grass", "parking", "path_unpaved")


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
    """(p, L, udir, nrm) of edge e, nrm the outward unit normal."""
    ring = b["ring"]; p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1.0
    nx, ny = dy / L, -dx / L
    cx, cy = b["centre"]
    if nx * ((p[0] + q[0]) / 2 - cx) + ny * ((p[1] + q[1]) / 2 - cy) < 0:
        nx, ny = -nx, -ny
    return (p[0], p[1]), L, (dx / L, dy / L), (nx, ny)


def _doorwall(b, min_len=2.7):
    """The wall the doors face: nearest free wall at least min_len long."""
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


# ------------------------------------------------------------------ build: painted bays
def build(cell, m, lod):
    if lod > 0:
        return
    sf = _sur(cell)
    for b in D.buildings:
        if b["cell"] != cell or b["area"] > 900 or b["levels"] > 1:
            continue
        dw = _doorwall(b)
        if dw is None or not (4.0 <= dw[0] <= 13.0):
            continue
        _, p, L, udir, nrm = dw
        n = max(1, round(L / 3.2))
        for k in range(n + 1):
            u = k * L / n
            cx, cy = p[0] + udir[0] * u + nrm[0] * 2.5, p[1] + udir[1] * u + nrm[1] * 2.5
            poly = _rect(cx, cy, math.degrees(math.atan2(udir[1], udir[0])), 2.0, .07)
            for kind in _YARD:
                g = sf.get(kind)
                if g is None or g.is_empty:
                    continue
                piece = poly.intersection(g)
                if piece.is_empty or piece.area < .3:
                    continue
                m.drape("marking", piece, _DZ.get(kind, .06) + .015, 1.0)


def _rect(cx, cy, adeg, hl, hw):
    c, s = math.cos(math.radians(adeg)), math.sin(math.radians(adeg))
    from shapely.geometry import Polygon
    return Polygon([(cx + u * hl * c - v * hw * s, cy + u * hl * s + v * hw * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


# ------------------------------------------------------------------ place
def place(cell):
    sf = _sur(cell)
    out, taken = [], []
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    bb = SBox(x0 - 40, y0 - 40, x1 + 40, y1 + 40)

    # ---- parked cars in front of the garage doors
    for b in D.buildings:
        if b["cell"] != cell:
            continue
        r = rng(b["id"], "cars")
        if b["area"] > 900 or b["levels"] > 1:
            continue
        dw = _doorwall(b)
        if dw is None or not (4.0 <= dw[0] <= 13.0):
            continue
        _, p, L, udir, nrm = dw
        n = max(1, round(L / 3.2))
        a = math.degrees(math.atan2(udir[1], udir[0]))
        for k in range(n):
            if r.random() > .5:
                continue
            u = (k + .5) * L / n
            cx, cy = p[0] + udir[0] * u + nrm[0] * 2.8, p[1] + udir[1] * u + nrm[1] * 2.8
            if not _in_box(cx, cy, cell, .5):
                continue
            c = _cls(sf, cx, cy)
            if c in (None, "building", "water", "carriageway", "tram_bed"):
                continue
            if R.blocks_lane(cx, cy, a, 2.3, .95):
                q = R.push_out(cx, cy, 1.0)
                if q is None:
                    continue
                cx, cy = q
                if R.blocks_lane(cx, cy, a, 2.3, .95):
                    continue
            if any(math.dist((cx, cy), t) < 3.2 for t in taken):
                continue
            taken.append((cx, cy))
            out.append(("vehicles/" + r.choice(CAR), cx, cy, ground(cx, cy) + _DZ.get(c, 0.0), a, 1.0))

    # ---- street lamps along the service roads
    for rd in D.in_cell("roads", cell):
        if rd["kind"] in ("footway", "steps", "path", "cycleway", "pedestrian", "track", "construction", "bridleway") or len(rd["pts"]) < 2:
            continue
        ln = LineString(rd["pts"])
        part = ln.intersection(bb)
        if part.is_empty or part.length < 20:
            continue
        r = rng(rd["id"], "lamp")
        w = rd.get("width") or 6.0
        step = 30.0 + r.uniform(-3, 4)
        s = 10.0 + r.uniform(0, 10)
        while s < part.length - 8:
            p = part.interpolate(s)
            a1 = part.interpolate(min(part.length, s + .5)); a0 = part.interpolate(max(0, s - .5))
            ddeg = math.degrees(math.atan2(a1.y - a0.y, a1.x - a0.x))
            px, py = -math.sin(math.radians(ddeg)), math.cos(math.radians(ddeg))
            for side in ((1, -1) if int(s / step) % 2 == 0 else (-1, 1)):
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

    # ---- bins at the ends of the garage rows, one container in a free yard corner
    for bid, fx in (("w438469395", .06), ("w438469379", .5), ("w166110279", .5)):
        b = next((t for t in D.buildings if t["id"] == bid), None)
        if b is None:
            continue
        dw = _doorwall(b)
        if dw is None:
            continue
        _, p, L, udir, nrm = dw
        bx, by = p[0] + udir[0] * L * fx + nrm[0] * 2.2, p[1] + udir[1] * L * fx + nrm[1] * 2.2
        c = _cls(sf, bx, by)
        if c in _STAND and not R.in_lane(bx, by) and _in_box(bx, by, cell, .5):
            out.append(("furniture/bin_steel", bx, by, ground(bx, by) + _DZ.get(c, 0.0), math.degrees(math.atan2(udir[1], udir[0])), 1.0))
    r = rng(cell, "cont")
    for b in D.buildings:
        if b["cell"] != cell or b["area"] < 300:
            continue
        ring = b["ring"]
        for i in range(len(ring)):
            p, q = ring[i], ring[(i + 1) % len(ring)]
            dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
            nx, ny = dy / L, -dx / L
            cx, cy = b["centre"]
            if nx * ((p[0] + q[0]) / 2 - cx) + ny * ((p[1] + q[1]) / 2 - cy) < 0:
                nx, ny = -nx, -ny
            gx, gy = p[0] + nx * 7.0 + dx / L * L * .5, p[1] + ny * 7.0 + dy / L * L * .5
            c = _cls(sf, gx, gy)
            if c in ("yard", "bare", "grass") and _in_box(gx, gy, cell, 2) and not R.in_lane(gx, gy) and not any(math.dist((gx, gy), t) < 6 for t in taken):
                taken.append((gx, gy))
                out.append(("furniture/container_green", gx, gy, ground(gx, gy) + _DZ.get(c, 0.0), r.uniform(0, 360), 1.0))
                break
        else:
            continue
        break

    yield from out