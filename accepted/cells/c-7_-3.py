"""Cell c-7_-3 (region r-1_-1) - Gardova glava West, north of bulevart "Ал. Стамболийски".

Quiet villa quarter: low houses and detached villas with gardens, the school
(w170845222) with its kindergarten, garages along the service roads.
Cell details: worn gravel paths from every gate to its door, garden fences
(plaster with coping / hedge / metal bars) with gate posts and a leaf,
laundry lines, sand playgrounds at the kindergartens, bollards and seating
at the school, post boxes at the gates, bins and containers at the garages.

Every line / pad is clipped to the cell box and subtracted from the traffic
lanes and the buildings, so nothing stands in a lane or inside a house.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from ks import D, ground, kit, rng, surfaces

# ------------------------------------------------------------------ helpers
WALL_H = 1.90          # plaster garden wall height (m)
WALL_T = 0.22          # its thickness
PIER = 0.42            # plaster pier every ~3 m
HEDGE_H = 1.55         # hedge height
BAR_H = 1.35           # metal fence total height
PATH_W = 1.8           # worn path width


def _ctx(cell):
    """Buildings of the cell, the clip box, the checker's lane and building
    unions (lanes = drivable lines buffered width/2 - 0.1, buildings = full
    outlines of everything within 30 m of the cell)."""
    bs = D.in_cell("buildings", cell)
    bx = D.cells[cell]["bounds"]
    clip = box(bx[0], bx[1], bx[2], bx[3])
    near = clip.buffer(30)
    ls = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 - 0.1,
                                                       cap_style=2)
          for r in _drivable() if not r["tunnel"] and not r["bridge"]
          and LineString([p[:2] for p in r["pts"]]).intersects(near)]
    lane = unary_union(ls) if ls else Point(1e7, 1e7)
    hs = unary_union([b.poly() for b in D.buildings
                      if b.poly().intersects(near)])
    return bs, clip, lane, hs


def _drivable():
    from ks import roads as RO
    return RO.drivable()


def _densify(P, step=1.5):
    out = [tuple(P[0])]
    for a, b in zip(P[:-1], P[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(L / step)))
        for k in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * k / n,
                        a[1] + (b[1] - a[1]) * k / n))
    return out


def _pieces(ls, lane, hs, clip, min_len=1.5):
    """Clip a candidate line to the cell, subtract lanes (+0.4) and buildings
    (+0.25); return the fragments at least min_len long."""
    out = ls.intersection(clip)
    if out is None or out.is_empty:
        return []
    out = out.difference(lane.buffer(0.4)).difference(hs.buffer(0.25))
    keep = []
    if not out.is_empty:
        for g in getattr(out, "geoms", [out]):
            if isinstance(g, LineString) and g.length >= min_len:
                keep.append(g)
    return keep


def _clear_pt(p, lane, hs, lb=0.3, hb=0.1):
    """True when a point is clear of lanes and buildings (with margin)."""
    pt = Point(p)
    return not lane.buffer(lb).contains(pt) and not hs.buffer(hb).contains(pt)


def _front(b):
    """Street-facing edge: (p, q, nx, ny, L, road_dist) or None."""
    try:
        e = b.main_edge()
    except ValueError:
        return None
    if not e or e.get("party", 0) > 0.5:
        return None
    ring = b["ring"]
    i = e["i"]
    p, q = ring[i], ring[i + 1] if i + 1 < len(ring) else ring[0]
    nx, ny = e["normal"]
    return (p, q, nx, ny, e["len"], e.get("road_dist"))


def _offset(p, q, nx, ny, d):
    return [(p[0] + nx * d, p[1] + ny * d), (q[0] + nx * d, q[1] + ny * d)]


def _fence_d(b, lane, hs, clip):
    """Distance from the front wall to the fence: the first candidate that
    keeps the fence clear of lanes, neighbours and the cell edge."""
    f = _front(b)
    if f is None or f[5] is None or f[5] > 32 or f[4] < 3.5:
        return None, None
    p, q, nx, ny, L, rd = f
    for d in (2.6, 3.6, 4.8, 6.2):
        a, b2 = _offset(p, q, nx, ny, d)
        ls = LineString([a, b2])
        if ls.intersects(lane.buffer(0.45)) or ls.intersects(hs.buffer(0.15)):
            continue
        if ls.intersection(clip).length < 3.0:
            continue
        return d, (a, b2)
    return None, None


def _door_pt(b):
    """A deterministic point on the front wall where the path meets."""
    f = _front(b)
    p, q, nx, ny, L, rd = f
    t = 0.3 + 0.4 * rng(b.id, "door").random()
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


# ------------------------------------------------------------------ fence pieces
def _jitter(hexc, dr):
    """A tiny brightness change of a #rrggbb colour, per wall panel."""
    v = [int(hexc[i:i + 2], 16) for i in (1, 3, 5)]
    v = [max(0, min(255, int(c * (1.0 + dr)))) for c in v]
    return "#%02x%02x%02x" % tuple(v)


def _plaster_fence(m, P, r):
    """Garden wall: plaster panels ~2.8 m long in slightly varying tones,
    a pier at every panel joint, coping on top."""
    pts = _densify(P)
    cum = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    total = cum[-1] or 1.0

    def at(s):
        for i in range(len(cum) - 1):
            if cum[i] <= s <= cum[i + 1]:
                f = (s - cum[i]) / ((cum[i + 1] - cum[i]) or 1.0)
                a, b2 = pts[i], pts[i + 1]
                return (a[0] + (b2[0] - a[0]) * f, a[1] + (b2[1] - a[1]) * f)
        return pts[-1]

    npan = max(1, int(round(total / 2.8)))
    base = r.choice(["#cfc7b8", "#c6c0b4", "#d4cec2", "#bfb8ac"])
    prof = [(-WALL_T / 2, -0.1), (WALL_T / 2, -0.1), (WALL_T / 2, WALL_H),
            (-WALL_T / 2, WALL_H), (-WALL_T / 2, -0.1)]
    cap = [(-WALL_T / 2 - 0.06, WALL_H), (WALL_T / 2 + 0.06, WALL_H),
           (WALL_T / 2 + 0.06, WALL_H + 0.08),
           (-WALL_T / 2 - 0.06, WALL_H + 0.08), (-WALL_T / 2 - 0.06, WALL_H)]
    for k in range(npan):
        s0, s1 = total * k / npan, total * (k + 1) / npan
        sub = [at(s0)] + [p for i, p in enumerate(pts) if s0 < cum[i] < s1]
        sub.append(at(s1))
        col = _jitter(base, r.uniform(-0.05, 0.05))
        m.sweep("plaster", prof, sub, z=lambda xs, ys: ground(xs, ys),
                closed=True, color=col)
        m.sweep("concrete", cap, sub, z=lambda xs, ys: ground(xs, ys),
                closed=True, color="#b9b4ab")
    for k in range(npan + 1):
        x, y = at(total * k / npan)
        gz = float(ground(x, y))
        m.box("plaster", (x, y, gz + PIER_H / 2 - 0.05),
              (PIER, PIER, PIER_H + 0.1),
              color=_jitter(base, r.uniform(-0.08, 0.02)))


PIER_H = WALL_H + 0.12


def _metal_fence(m, P, r):
    """Metal bars on a low concrete base, one top rail."""
    pts = _densify(P)
    prof = [(-0.09, -0.1), (0.09, -0.1), (0.09, 0.30), (-0.09, 0.30),
            (-0.09, -0.1)]
    m.sweep("concrete", prof, pts, z=lambda xs, ys: ground(xs, ys),
            closed=True, color="#b5b0a6")
    L = sum(math.dist(a, b) for a, b in zip(P[:-1], P[1:]))
    n = max(2, int(L // 0.55))
    for k in range(n + 1):
        t = k / n
        seg = min(int(t * (len(P) - 1)), len(P) - 2)
        ft = t * (len(P) - 1) - seg
        a, b2 = P[seg], P[seg + 1]
        x = a[0] + (b2[0] - a[0]) * ft
        y = a[1] + (b2[1] - a[1]) * ft
        gz = float(ground(x, y))
        m.box("metal_dark", (x, y, gz + 0.30 + (BAR_H - 0.30) / 2),
              (0.045, 0.045, BAR_H - 0.30), color="#43464a")
    rail = [(x, y, float(ground(x, y)) + BAR_H - 0.03) for x, y in pts]
    m.tube("metal_dark", rail, 0.025, sides=6, color="#43464a")


def _gate(m, gpt, ux, uy, kind, r):
    """Gate posts on both sides of the path + a simple leaf."""
    for s in (-1.05, 1.05):
        x, y = gpt[0] + ux * s, gpt[1] + uy * s
        gz = float(ground(x, y))
        m.box("concrete", (x, y, gz + 0.75), (0.30, 0.30, 1.5),
              color="#c2bcb1")
    ang = math.degrees(math.atan2(uy, ux))
    if kind == "metal":
        m.box("metal_dark", (gpt[0], gpt[1], float(ground(*gpt)) + 0.06 + 0.575),
              (1.9, 0.05, 1.15), rot=ang, color="#63666a")
    elif kind == "wood":
        m.box("wood", (gpt[0], gpt[1], float(ground(*gpt)) + 0.06 + 0.65),
              (1.8, 0.06, 1.3), rot=ang, color="#7a5a3c")
    else:
        m.box("plaster", (gpt[0], gpt[1], float(ground(*gpt)) + 0.06 + 0.45),
              (1.8, 0.10, 0.9), rot=ang, color="#c9c2b4")


def _clothesline(m, a, b2, r):
    """Two posts, a wire and a few pieces of laundry between them."""
    for p in (a, b2):
        gz = float(ground(*p))
        m.box("metal_dark", (p[0], p[1], gz + 1.05), (0.07, 0.07, 2.1),
              color="#6a6258")
    m.tube("metal_dark",
           [(a[0], a[1], float(ground(*a)) + 1.95),
            (b2[0], b2[1], float(ground(*b2)) + 1.95)],
           0.012, sides=4, color="#55585c")
    ang = math.degrees(math.atan2(b2[1] - a[1], b2[0] - a[0]))
    for t in (0.22, 0.5, 0.78):
        x = a[0] + (b2[0] - a[0]) * t
        y = a[1] + (b2[1] - a[1]) * t
        gz = float(ground(x, y))
        m.box("fabric", (x, y, gz + 1.95 - 0.38), (0.55, 0.03, 0.76),
              rot=ang, color=r.choice(["#d8d4cc", "#b9c4cf", "#c9b8a8", "#93a0ab"]))


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    bs, clip, lane, hs = _ctx(cell)
    for b in bs:
        r = rng(b.id, "fence")
        f = _front(b)
        if f is None:
            continue
        p, q, nx, ny, L, rd = f
        kind = ("plaster", "hedge", "metal")[r.randrange(3)]
        d, ends = _fence_d(b, lane, hs, clip)
        door = _door_pt(b)
        if d is None:
            # no fence fits: still a worn strip from the door towards the street
            if rd is None or rd > 32:
                continue
            reach = max(3.0, min(rd - 3.5, 12.0))
            end = (door[0] + nx * reach, door[1] + ny * reach)
            cor = LineString([door, end]).buffer(PATH_W / 2)
            cor = cor.intersection(clip).difference(lane.buffer(0.4)).difference(hs)
            if not cor.is_empty and cor.area > 0.4:
                if lod <= 0:
                    m.drape("gravel", cor, dz=0.10, step=2.0)
                else:
                    ln = LineString([door, end]).intersection(clip)
                    ln = ln.difference(lane.buffer(0.4))
                    for g in getattr(ln, "geoms", [ln]):
                        if isinstance(g, LineString) and g.length >= 1.5:
                            m.ribbon("gravel", list(g.coords), PATH_W,
                                     lambda xs, ys: ground(xs, ys) + 0.10)
            continue
        gpt = (door[0] + nx * d, door[1] + ny * d)
        # path from the door to the gate, worn gravel, kept off the lanes
        cor = LineString([door, gpt]).buffer(PATH_W / 2)
        cor = cor.intersection(clip).difference(lane.buffer(0.4)).difference(hs)
        if not cor.is_empty and cor.area > 0.4 and lod <= 0:
            m.drape("gravel", cor, dz=0.10, step=2.0)
        if lod >= 1:
            # lod1: cheap path ribbon along the door-gate line
            ln = LineString([door, gpt]).intersection(clip)
            ln = ln.difference(lane.buffer(0.4))
            for g in getattr(ln, "geoms", [ln]):
                if isinstance(g, LineString) and g.length >= 1.5:
                    pts = list(g.coords)
                    m.ribbon("gravel", pts, PATH_W,
                             lambda xs, ys: ground(xs, ys) + 0.10)
        if kind == "hedge" and lod <= 0:
            for g in _pieces(LineString(ends), lane, hs, clip):
                P = list(g.coords)
                kit.hedge(m, P, [float(ground(x, y)) for x, y in P],
                          HEDGE_H + r.uniform(-0.1, 0.15), 0, r, half=0.45)
        elif lod <= 0:
            for g in _pieces(LineString(ends), lane, hs, clip):
                P = list(g.coords)
                if kind == "metal":
                    _metal_fence(m, P, r)
                else:
                    _plaster_fence(m, P, r)
        # gate at the path crossing (only when the fence survived there)
        if _clear_pt(gpt, lane, hs, 0.45, 0.2):
            ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            gk = "metal" if kind == "metal" else ("wood" if r.random() < 0.3 else kind)
            _gate(m, gpt, ux, uy, gk, r)
            # laundry line in the yard, sometimes
            if lod <= 0 and r.random() < 0.3:
                a = (gpt[0] - ux * 1.6 - nx * 1.2, gpt[1] - uy * 1.6 - ny * 1.2)
                b2 = (gpt[0] + ux * 1.6 - nx * 1.2, gpt[1] + uy * 1.6 - ny * 1.2)
                if _clear_pt(a, lane, hs, 0.35, 0.2) and _clear_pt(b2, lane, hs, 0.35, 0.2):
                    _clothesline(m, a, b2, r)

    # ---- school: bollards along the kerb of its front edge
    for b in bs:
        if b.kind != "school" or b.area < 200:
            continue
        f = _front(b)
        if f is None:
            continue
        p, q, nx, ny, L, rd = f
        a, b2 = _offset(p, q, nx, ny, 1.8)
        n = max(2, int(L // 2.8))
        for k in range(n + 1):
            t = k / n
            x = a[0] + (b2[0] - a[0]) * t
            y = a[1] + (b2[1] - a[1]) * t
            if not clip.contains(Point(x, y)) or not _clear_pt((x, y), lane, hs, 0.35, 0.1):
                continue
            gz = float(ground(x, y))
            m.box("metal_dark", (x, y, gz + 0.42), (0.14, 0.14, 0.85),
                  color="#4a4d51")

    # ---- kindergartens: sand pad on the garden side
    for b in bs:
        if b.kind != "kindergarten":
            continue
        r = rng(b.id, "play")
        f = _front(b)
        if f is None:
            continue
        p, q, nx, ny, L, rd = f
        door = _door_pt(b)
        cx, cy = door[0] + nx * 9.0, door[1] + ny * 9.0
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        pad = Polygon([(cx - ux * 5.5 - nx * 3.5, cy - uy * 5.5 - ny * 3.5),
                       (cx + ux * 5.5 - nx * 3.5, cy + uy * 5.5 - ny * 3.5),
                       (cx + ux * 5.5 + nx * 3.5, cy + uy * 5.5 + ny * 3.5),
                       (cx - ux * 5.5 + nx * 3.5, cy - uy * 5.5 + ny * 3.5)])
        pad = pad.intersection(clip).difference(lane.buffer(0.4)).difference(hs)
        if not pad.is_empty and pad.area > 12:
            m.drape("sand", pad, dz=0.14, step=2.5)
            prof = [(-0.08, -0.06), (0.08, -0.06), (0.08, 0.22),
                    (-0.08, 0.22), (-0.08, -0.06)]
            for pg in getattr(pad, "geoms", [pad]):
                if pg.geom_type != "Polygon" or pg.area < 4:
                    continue
                m.sweep("concrete", prof,
                        _densify(list(pg.exterior.coords)[:-1], 1.2),
                        z=lambda xs, ys: ground(xs, ys), closed=True,
                        color="#b7b1a6")


# ------------------------------------------------------------------ place
def place(cell):
    """Street furniture at the gates, schools, kindergartens and garages."""
    bs, clip, lane, hs = _ctx(cell)
    pav = surfaces(cell).get("pavement")
    items = []

    def ok(x, y):
        pt = Point(x, y)
        if not clip.contains(pt):
            return False
        if lane.buffer(0.05).contains(pt):
            return False
        if hs.contains(pt):
            return False
        return True

    def z_at(x, y):
        z = float(ground(x, y))
        if pav is not None and pav.contains(Point(x, y)):
            z += 0.13
        return z

    def add(n, x, y, rot=0.0, sc=1.0):
        if ok(x, y):
            items.append((n, x, y, z_at(x, y), rot, sc))

    for b in bs:
        r = rng(b.id, "place")
        f = _front(b)
        if f is None:
            continue
        p, q, nx, ny, L, rd = f
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        ang = math.degrees(math.atan2(uy, ux))
        d, ends = _fence_d(b, lane, hs, clip)
        t = 0.3 + 0.4 * rng(b.id, "door").random()
        door = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        if d is not None:
            # post box beside the gate, on the fence line
            gx = door[0] + nx * d + ux * 1.7
            gy = door[1] + ny * d + uy * 1.7
            if r.random() < 0.55:
                add("furniture/postbox", gx, gy, ang)
        kind = b.kind
        if kind == "kindergarten":
            cx, cy = door[0] + nx * 9.0, door[1] + ny * 9.0
            add("furniture/swing", cx - ux * 3.0 - nx * 1.0,
                cy - uy * 3.0 - ny * 1.0, ang)
            add("furniture/slide", cx + ux * 3.2 - nx * 1.0,
                cy + uy * 3.2 - ny * 1.0, ang + 180)
            add("furniture/climbing_frame", cx - nx * 2.0, cy - ny * 2.0, ang)
            add("furniture/bin_steel", cx + ux * 5.0 + nx * 1.5,
                cy + uy * 5.0 + ny * 1.5, ang)
        elif kind in ("garage", "garages", "shed") or (b.height or 9) <= 3.4:
            # bins and a container at the garage door
            gx = p[0] + (q[0] - p[0]) * 0.5 + nx * 1.6
            gy = p[1] + (q[1] - p[1]) * 0.5 + ny * 1.6
            add("furniture/container_green", gx, gy, ang,
                r.uniform(0.9, 1.05))
            add("furniture/trashbag", gx + ux * 1.4 + nx * 0.3,
                gy + uy * 1.4 + ny * 0.3)
            add("furniture/bin_steel", gx - ux * 1.2 - nx * 0.2,
                gy - uy * 1.2 - ny * 0.2, ang)
        if kind == "school" and b.area > 200:
            for t in (0.25, 0.5, 0.75):
                bx = p[0] + (q[0] - p[0]) * t + nx * 2.6
                by = p[1] + (q[1] - p[1]) * t + ny * 2.6
                add("furniture/bench", bx, by, ang + 180)
            add("furniture/bin_stone", p[0] + (q[0] - p[0]) * 0.6 + nx * 2.4,
                p[1] + (q[1] - p[1]) * 0.6 + ny * 2.4, ang)

    # hydrants along the streets around the cell
    seen = 0
    for rr in _drivable():
        ln = LineString([pt[:2] for pt in rr["pts"]])
        if not ln.intersects(clip.buffer(25)):
            continue
        L = ln.length
        s = 40.0
        while s < L - 20 and seen < 8:
            pt = ln.interpolate(s)
            t2 = ln.interpolate(min(s + 1.0, L))
            dx, dy = t2.x - pt.x, t2.y - pt.y
            ll = math.hypot(dx, dy) or 1.0
            for sgn in (1, -1):
                hx = pt.x + (-dy / ll) * sgn * (rr["width"] / 2 + 0.8)
                hy = pt.y + (dx / ll) * sgn * (rr["width"] / 2 + 0.8)
                if ok(hx, hy):
                    add("furniture/hydrant", hx, hy,
                        math.degrees(math.atan2(dy, dx)))
                    seen += 1
                    break
            s += 75.0
    return items