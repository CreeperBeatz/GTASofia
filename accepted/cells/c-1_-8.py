"""Cell c-1_-8 (region r-1_-1) - Boyana North-West, the Tri кладенци / Иваница Данчев /
Байкал corner: a 1930-60s villa quarter of 1-2 floor houses with deep gardens, three small
co-op apartment blocks (1950, 1954 and a 1970s six-storey on the Байкал corner), a clinic,
a corner restaurant, garage rows and old workshop sheds to the north.

What the generic modules leave empty, filled here:
  - worn gravel paths from every house gate to the pavement, concrete door steps,
  - clothes lines and low wire garden edges with a tyre or two in the front yards,
  - paved walks from the apartment blocks, the clinic and the restaurant to the street,
  - a gravel yard binding the northern workshop sheds together, with a track to the street,
  - benches, bins and a post box at the block entrances, the bus stop and the clinic.

Nothing stands in a traffic lane or inside a building; heights come from ground(x, y).
"""
import math

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from ks import D, ground, rng, surfaces
from ks import roads as R

# ------------------------------------------------------------------ constants
PATH_W = 1.35          # worn footpath width (m)
WALK_W = 2.0           # paved walk to the blocks (m)
GRAVEL_DZ = 0.09       # worn path sits 3 cm above the grass (0.06), below the pavement (0.13)
WALK_DZ = 0.12         # paved walk, a centimetre under the pavement top
WIRE_H = 0.95          # low wire garden fence
POST_STEP = 2.2        # wire fence post spacing
TYRE_R = 0.34          # car tyre planter radius


# ------------------------------------------------------------------ helpers
def _ctx(cell):
    """Buildings of the cell, clip box, drivable-lane union and building union
    (everything within 30 m of the cell, so neighbours' houses block too)."""
    bs = D.in_cell("buildings", cell)
    bx = D.cells[cell]["bounds"]
    clip = box(bx[0], bx[1], bx[2], bx[3])
    near = clip.buffer(30)
    ls = [LineString([p[:2] for p in r["pts"]]).buffer(r["width"] / 2 - 0.1, cap_style=2)
          for r in R.drivable() if not r["tunnel"] and not r["bridge"]
          and LineString([p[:2] for p in r["pts"]]).intersects(near)]
    lane = unary_union(ls) if ls else Point(1e7, 1e7)
    hs = unary_union([b.poly() for b in D.buildings if b.poly().intersects(near)])
    return bs, clip, lane, hs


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


def _door_pt(b, f, t=None):
    """A deterministic point on the front wall where the path meets."""
    p, q, nx, ny, L, rd = f
    t = 0.35 + 0.3 * rng(b.id, "door").random() if t is None else t
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def _street_end(door, nx, ny, rd, lane, max_reach=26.0):
    """Where the path from the door meets the traffic: step out along the normal."""
    end = None
    for d in range(1, int(max_reach) + 1):
        x, y = door[0] + nx * d, door[1] + ny * d
        if R.in_lane(x, y, 0.5):
            end = (door[0] + nx * (d - 1), door[1] + ny * (d - 1))
            break
    if end is None:
        reach = min(max_reach, (rd or 8) + 5)
        end = (door[0] + nx * reach, door[1] + ny * reach)
    return end


def _trim(ls, lane, hs, clip, keep=1.2):
    """Clip a candidate line to the cell (shrunk: a ribbon has width), off the lanes
    and buildings; keep long pieces."""
    out = ls.intersection(clip.buffer(-1.5))
    if out is None or out.is_empty:
        return []
    out = out.difference(lane.buffer(0.35)).difference(hs.buffer(0.2))
    keep_g = []
    for g in getattr(out, "geoms", [out]):
        if isinstance(g, LineString) and g.length >= keep:
            keep_g.append(g)
    return keep_g


def _clear(p, lane, hs, lb=0.3, hb=0.15):
    pt = Point(p)
    return not lane.buffer(lb).contains(pt) and not hs.buffer(hb).contains(pt)


def _gz(x, y, dz=0.0):
    return float(ground(x, y)) + dz


def _step(m, at, nx, ny, ang, w=1.3, d=0.8):
    """Concrete door step: a low slab from the door out into the yard."""
    x, y = at[0] + nx * (d / 2 + 0.1), at[1] + ny * (d / 2 + 0.1)
    gz = float(ground(x, y))
    m.box("concrete", (x, y, gz + 0.02), (w, d, 0.2), ang, "#b3aea4")


def _clothesline(m, a, b2):
    """Two steel posts and a sagging wire between them."""
    for p in (a, b2):
        gz = float(ground(*p))
        m.box("metal_dark", (p[0], p[1], gz + 1.05), (0.06, 0.06, 2.1), 0, "#4a4d51")
    za, zb = float(ground(*a)) + 2.0, float(ground(*b2)) + 2.0
    mid = ((a[0] + b2[0]) / 2, (a[1] + b2[1]) / 2, (za + zb) / 2 - 0.12)
    m.tube("metal_dark", [(a[0], a[1], za), mid, (b2[0], b2[1], zb)], 0.012, 4, "#55585c")


def _wire_fence(m, P, r):
    """Low wire fence: steel posts, two wires. P = 2D polyline along the garden edge."""
    pts = _densify(P, 1.0)
    prev = None
    for i, (x, y) in enumerate(pts):
        gz = float(ground(x, y))
        m.box("metal_dark", (x, y, gz + WIRE_H / 2), (0.05, 0.05, WIRE_H), 0, "#4b4e52")
        if prev is not None and i % 2 == 0:                       # posts every 2.2 m carry the wires
            pass
        prev = (x, y)
    n = max(2, int(sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:])) // POST_STEP))
    for h in (WIRE_H - 0.06, WIRE_H * 0.55):
        rail = [(x, y, float(ground(x, y)) + h) for x, y in pts]
        m.tube("metal_dark", rail, 0.014, 4, "#5a5d61")
    if r.random() < 0.5:                                          # a tyre or two at the corner
        x, y = pts[r.randrange(len(pts))]
        m.revolve("rubber", [(0, 0), (TYRE_R, 0), (TYRE_R, 0.24), (0, 0.24)],
                  (x + 0.5, y + 0.3, float(ground(x + 0.5, y + 0.3))), 10, "#3a3a38")


def _densify(P, step=1.5):
    out = [tuple(P[0])]
    for a, b in zip(P[:-1], P[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(L / step)))
        for k in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
    return out


def _house_path(m, b, f, lane, hs, clip, lod):
    """Worn gravel path from the gate to the street + door step; yard extras at lod 0."""
    p, q, nx, ny, L, rd = f
    door = _door_pt(b, f)
    end = _street_end(door, nx, ny, rd, lane)
    ls = LineString([door, end])
    r = rng(b.id, "yard")
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    ang = math.degrees(math.atan2(uy, ux))
    inner = clip.buffer(-0.8)                                          # yard props stay inside the cell
    if inner.contains(Point(door)):
        _step(m, door, nx, ny, ang)
    for g in _trim(ls, lane, hs, clip):
        pts = list(g.coords)
        if lod <= 0:
            m.ribbon("gravel", pts, PATH_W, lambda xs, ys: ground(xs, ys) + GRAVEL_DZ)
        else:
            m.ribbon("gravel", pts, PATH_W, lambda xs, ys: ground(xs, ys) + GRAVEL_DZ)
    if lod >= 1:
        return
    # clothes line in the front yard, sometimes
    if r.random() < 0.32:
        c = (door[0] + nx * 2.6, door[1] + ny * 2.6)
        a = (c[0] - ux * 1.7, c[1] - uy * 1.7)
        b2 = (c[0] + ux * 1.7, c[1] + uy * 1.7)
        if all(inner.contains(Point(t)) for t in (a, b2)) and _clear(a, lane, hs) and _clear(b2, lane, hs):
            _clothesline(m, a, b2)
    # low wire garden edge along one side of the path, sometimes
    if r.random() < 0.3:
        s = 1 if r.random() < 0.5 else -1
        a = (door[0] + nx * 1.6 + ux * s * 1.1, door[1] + ny * 1.6 + uy * s * 1.1)
        b3 = (door[0] + nx * min(6.5, (rd or 6) - 1.5) + ux * s * 1.1,
              door[1] + ny * min(6.5, (rd or 6) - 1.5) + uy * s * 1.1)
        if all(inner.contains(Point(t)) for t in (a, b3)) and _clear(a, lane, hs) and _clear(b3, lane, hs):
            _wire_fence(m, [a, b3], r)


def _paved_walk(m, b, f, lane, hs, clip, lod):
    """Paved walk from the door of a block / clinic / restaurant to the street."""
    p, q, nx, ny, L, rd = f
    door = _door_pt(b, f, 0.5)
    end = _street_end(door, nx, ny, rd, lane)
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    ang = math.degrees(math.atan2(uy, ux))
    _step(m, door, nx, ny, ang, w=1.6, d=1.0)
    for g in _trim(LineString([door, end]), lane, hs, clip):
        pts = list(g.coords)
        m.ribbon("paving", pts, WALK_W, lambda xs, ys: ground(xs, ys) + WALK_DZ)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod >= 2:
        return
    bs, clip, lane, hs = _ctx(cell)
    for b in bs:
        k = b["kind"]
        f = _front(b)
        if f is None:
            continue
        rd = f[5]
        if k in ("apartments", "hospital", "restaurant", "retail", "commercial") and rd is not None and rd < 30:
            _paved_walk(m, b, f, lane, hs, clip, lod)
        elif k in ("house", "yes", "detached", "semidetached_house", "bungalow") and (b["levels"] or 1) <= 3 \
                and (b["area"] or 0) < 320 and rd is not None and rd < 30:
            _house_path(m, b, f, lane, hs, clip, lod)

    # ---- northern workshop sheds: one gravel yard binding them, track to the street
    sheds = [b for b in bs if b["kind"] in ("shed", "industrial") and b["centre"][1] < -3030]
    if sheds:
        pad = unary_union([b.poly().buffer(2.2, join_style=2) for b in sheds])
        pad = pad.intersection(clip).difference(lane.buffer(0.4)).difference(hs)
        if not pad.is_empty and pad.area > 8:
            if lod <= 0:
                m.drape("gravel", pad, dz=0.05, step=2.0)
            # a track from the yard south to the nearest street
            c = pad.representative_point()
            best, bd = None, 1e9
            for r in R.drivable():
                if r["tunnel"] or r["bridge"]:
                    continue
                ls = LineString([p[:2] for p in r["pts"]])
                if not ls.intersects(clip.buffer(60)):
                    continue
                d = ls.distance(c)
                if d < bd:
                    bd, best = d, ls
            if best is not None and bd < 60:
                tp = best.interpolate(best.project(c))
                track = LineString([tuple(c.coords)[0], (tp.x, tp.y)])
                for g in _trim(track, lane, hs, clip, keep=3.0):
                    m.ribbon("gravel", list(g.coords), 2.6,
                             lambda xs, ys: ground(xs, ys) + GRAVEL_DZ)


# ------------------------------------------------------------------ place
def place(cell):
    """Benches, bins, post boxes at the block entrances, the bus stop and the clinic."""
    bs, clip, lane, hs = _ctx(cell)
    pav = surfaces(cell).get("pavement")
    items = []

    def ok(x, y):
        pt = Point(x, y)
        return clip.contains(pt) and not lane.buffer(0.1).contains(pt) and not hs.contains(pt)

    def z_at(x, y):
        z = float(ground(x, y))
        if pav is not None and pav.contains(Point(x, y)):
            z += 0.13
        return z

    def add(n, x, y, rot=0.0, sc=1.0):
        if ok(x, y):
            items.append((n, x, y, z_at(x, y), rot, sc))

    def facing_street(f, back=1.2, side=0.0):
        """Point `back` m out from the front wall, `side` m along it, the street-facing rot
        and the along-wall unit vector (ux, uy)."""
        p, q, nx, ny, L, rd = f
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        t = min(0.9, max(0.1, 0.5 + side / L))          # side is metres, t a fraction of the edge
        x = p[0] + (q[0] - p[0]) * t + nx * back
        y = p[1] + (q[1] - p[1]) * t + ny * back
        return x, y, math.degrees(math.atan2(ny, nx)), ux, uy

    for b in bs:
        k = b["kind"]
        f = _front(b)
        if f is None:
            continue
        r = rng(b.id, "place")
        if k == "apartments":
            # bench + bin by the entrance, a post box further along the wall now and then
            x, y, rot, ux, uy = facing_street(f, back=0.85, side=(r.random() - 0.5) * 3)
            add("furniture/bench", x, y, rot)
            add("furniture/bin_steel", x + ux * 1.4, y + uy * 1.4, rot)
            if r.random() < 0.7:
                px, py, pro, _, _ = facing_street(f, back=0.9, side=3.4)
                add("furniture/postbox", px, py, pro)
        elif k == "hospital":
            x, y, rot, ux, uy = facing_street(f, back=2.2, side=-1.0)
            add("furniture/bench", x, y, rot)
            add("furniture/bench", x + ux * 2.2, y + uy * 2.2, rot)
            hx, hy, _, _, _ = facing_street(f, back=1.2, side=-4.5)
            add("furniture/hydrant", hx, hy, 0)
        elif k in ("restaurant", "retail"):
            x, y, rot, ux, uy = facing_street(f, back=1.0, side=1.5)
            add("furniture/bin_steel", x, y, rot)

    # ---- bus stop: a bench and a bin on the pavement side
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        # push the bench 1.5 m away from the pole, toward the nearest pavement or grass
        best = None
        for a in range(0, 360, 45):
            xx = x + 1.8 * math.cos(math.radians(a))
            yy = y + 1.8 * math.sin(math.radians(a))
            if ok(xx, yy) and (pav is None or pav.contains(Point(xx, yy))):
                best = (xx, yy, a)
                break
        if best:
            add("furniture/bench", best[0], best[1], best[2] + 90)
            add("furniture/bin_steel", best[0] + 1.2, best[1] + 0.4, best[2])

    # ---- garages and the north yard: waste containers
    for b in bs:
        if b["kind"] not in ("garage", "garages", "shed", "industrial"):
            continue
        r = rng(b.id, "bin")
        if r.random() < 0.5:
            cx, cy = b["centre"]
            x, y = cx + (r.random() - 0.5) * 6, cy - 3.5 - r.random() * 2
            if _clear((x, y), lane, hs, 0.8, 0.5):
                add("furniture/container_green", x, y, r.uniform(0, 180))
    return items