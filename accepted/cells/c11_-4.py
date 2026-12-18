"""c11_-4 — the Аркадия block and the kindergarten courtyard.

The map has no fence lines, no lamps and no benches here, so the cell adds:
- a low yard fence around the kindergarten area (metal pipe + mesh, wooden
  picket patches), with gate openings where the footways cross it;
- paved entrance aprons at the main edge of every building;
- playground equipment, benches and bins in the kindergarten yard;
- street lamps along Флора / Костенски водопад (no light_pole points are mapped).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c11_-4"
FENCE_H = 1.45                       # kindergarten yard fence, m
POST_STEP = 2.6                      # fence posts, m
GATE_W = 3.0                         # gate opening, m
APRON_W, APRON_D = 4.5, 3.2          # entrance apron, m
LAMP_STEP = 24.0                     # street lamp spacing, m
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06, "yard": .06, "parking": 0.0, "carriageway": 0.0, "bare": .06}
MESH_COL = "#a7adae"                 # galvanised mesh / pipe
WOOD_COL = "#8a7355"


def _areas_of(kind, cell=CELL):
    out = []
    for a in D.areas:
        if a.get("cell") == cell and (a.get("kind") or "").startswith(kind):
            out.append(Polygon(a["ring"], a.get("holes") or []))
    return out


def _kindergarten():
    g = _areas_of("amenity=kindergarten")
    return shapely.union_all(g) if g else None


def _buildings(cell):
    return [b for b in D.in_cell("buildings", cell)]


def _edge_mid(b, i):
    ring = b["ring"]; p, q = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    nx, ny = dy / L, -dx / L                             # outward normal (ring ccw)
    return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), (dx / L, dy / L), (nx, ny), L


def _main_edge(b):
    """Longest edge that touches no neighbour."""
    best, bl = None, -1
    for e in b["edges"]:
        if e.get("party", 0) > .5: continue
        if e["len"] > bl: best, bl = e, e["len"]
    return best or b["edges"][0]


def _apron(b):
    """Paved rectangle in front of the main entrance edge."""
    e = _main_edge(b); (mx, my), (tx, ty), (nx, ny), L = _edge_mid(b, e["i"])
    w = min(APRON_W, L * .6); d = APRON_D
    c = 2.0                                           # centre pushed out from the wall
    cx, cy = mx + nx * (d / 2 + .1), my + ny * (d / 2 + .1)
    ring = [(cx + u * tx * w / 2 + v * nx * d / 2, cy + u * ty * w / 2 + v * ny * d / 2)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g = Polygon(ring)
    return g if not R.in_lane(cx, cy, .5) else None


# ---------------------------------------------------------------- fence
def _fence_span(m, p, q, h, lod, r):
    """One fence span between two ground points (2D)."""
    zp, zq = ground(*p), ground(*q)
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
    if L < .3: return
    if lod >= 1:                                        # far: one rail strip only
        m.quad("metal", (p[0], p[1], zp + h - .05), (q[0], q[1], zq + h - .05),
               (q[0], q[1], zq + h + .05), (p[0], p[1], zp + h + .05), color=MESH_COL)
        return
    for pt, z in ((p, zp), (q, zq)):                    # posts
        m.box("metal", (pt[0], pt[1], z + h / 2 - .05), (.08, .08, h + .1), color=MESH_COL)
    m.quad("metal", (p[0], p[1], zp + h - .04), (q[0], q[1], zq + h - .04),
           (q[0], q[1], zq + h + .04), (p[0], p[1], zp + h + .04), color=MESH_COL)     # top rail
    m.quad("metal", (p[0], p[1], zp + h * .55), (q[0], q[1], zq + h * .55),
           (q[0], q[1], zq + h * .55 + .05), (p[0], p[1], zp + h * .55 + .05), color=MESH_COL)
    if r.random() < .3:                                 # wooden picket patch
        m.quad("wood", (p[0], p[1], zp + .12), (q[0], q[1], zq + .12),
               (q[0], q[1], zq + h - .1), (p[0], p[1], zp + h - .1), color=WOOD_COL)
    else:
        m.quad("metal", (p[0], p[1], zp + .15), (q[0], q[1], zq + .15),
               (q[0], q[1], zq + h - .06), (p[0], p[1], zp + h - .06), color=MESH_COL)


def _fence_line(m, pts, h, lod, seed, gates=(), bpolys=()):
    """Fence along a closed ring of 2D points; skips lanes, gates and buildings."""
    r = rng(seed, "fence")
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
        if L < .4: continue
        steps = max(1, int(round(L / POST_STEP)))
        for k in range(steps):
            a = (p[0] + dx * k / steps, p[1] + dy * k / steps)
            b = (p[0] + dx * (k + 1) / steps, p[1] + dy * (k + 1) / steps)
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if R.in_lane(*mid, .45): continue
            if any(bp.buffer(.25).contains(Point(*pt)) for bp in bpolys for pt in (a, mid, b)): continue
            if any(math.dist(mid, g) < GATE_W / 2 + .3 for g in gates): continue
            _fence_span(m, a, b, h, lod, r)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if cell != CELL: return
    box = cell_box(cell)
    kind = _kindergarten()
    if kind is None or kind.is_empty: return
    g = kind.intersection(box)

    # ---- gate openings: where footways cross the fence line
    gates = []
    foot = [R.line(r) for r in D.roads if r["kind"] in ("footway", "path", "steps")
            and R.line(r).intersects(g.buffer(4))]
    if lod == 0:
        bpolys = [Polygon(b["ring"]) for b in _buildings(cell)]
        ring = shapely.Polygon(g.buffer(-.6)).exterior.coords
        pts = [(x, y) for x, y in ring][:-1]
        for f in foot:
            for t in np.arange(0, f.length, .8):
                p = f.interpolate(t)
                if g.buffer(2.5).contains(p): gates.append((p.x, p.y))
        _fence_line(m, pts, FENCE_H, lod, CELL, gates, bpolys)

    # ---- entrance aprons
    for b in _buildings(cell):
        a = _apron(b)
        if a is None or a.is_empty or a.area < 2: continue
        m.drape("paving_slab", a.intersection(box), .15, 2.0)

    if lod >= 1: return

    # ---- a few paved spots and kerb-free gravel in the yard (wear patches)
    r = rng(CELL, "yard")
    open_yard = g.difference(shapely.union_all([Polygon(b["ring"]) for b in _buildings(cell)]).buffer(1.5))
    open_yard = shapely.union_all([p for p in getattr(open_yard, "geoms", [open_yard])
                                   if p.geom_type == "Polygon" and p.area > 30])
    for piece in getattr(open_yard, "geoms", [open_yard]):
        if piece.is_empty or piece.area < 60: continue
        if r.random() < .5:
            c = piece.representative_point()
            patch = c.buffer(r.uniform(2.5, 4.5), resolution=8)
            m.drape("gravel", patch.intersection(piece), .09, 2.0, color="#cfc4ae")


# ---------------------------------------------------------------- place
def _yard_open(min_area=25.0):
    """Kindergarten yard away from buildings, lanes and fences."""
    box = cell_box(CELL)
    kind = _kindergarten()
    if kind is None: return Polygon()
    g = kind.intersection(box).buffer(-1.2)
    g = g.difference(shapely.union_all([Polygon(b["ring"]) for b in _buildings(CELL)]).buffer(2.5))
    g = g.difference(R._lane_area(.6))
    return shapely.union_all([p for p in getattr(g, "geoms", [g])
                              if p.geom_type == "Polygon" and p.area > min_area])


def place(cell):
    if cell != CELL: return
    yard = _yard_open()
    if yard.is_empty: return
    pieces = list(getattr(yard, "geoms", [yard]))
    pieces.sort(key=lambda p: -p.area)
    big = pieces[0]
    r = rng(CELL, "play")

    # ---- playground equipment on the biggest open piece, spread out
    spots = []
    x0, y0, x1, y1 = big.bounds
    for _ in range(220):
        p = Point(r.uniform(x0, x1), r.uniform(y0, y1))
        if not big.contains(p): continue
        if any(p.distance(q) < 5.0 for q in spots): continue
        spots.append(p)
        if len(spots) >= 6: break
    kinds = ["swing", "slide", "climbing_frame", "seesaw", "spring_rider", "fitness"]
    for p, k in zip(spots, kinds):
        yield "furniture/" + k, p.x, p.y, ground(p.x, p.y) + .06, r.uniform(0, 360), r.uniform(.92, 1.05)

    # ---- benches and bins by the kindergarten doors
    for b in _buildings(CELL):
        if (b.get("kind") or "") != "kindergarten": continue
        e = _main_edge(b); (mx, my), (tx, ty), (nx, ny), L = _edge_mid(b, e["i"])
        rr = rng(b["id"], "door")
        for side in (-1, 1):
            bx, by = mx + tx * side * min(3.2, L * .3) + nx * 1.6, my + ty * side * min(3.2, L * .3) + ny * 1.6
            if R.in_lane(bx, by, .5): continue
            if any(Polygon(bb["ring"]).buffer(.2).contains(Point(bx, by)) for bb in _buildings(CELL)): continue
            face = math.degrees(math.atan2(-nx, -ny))       # towards the wall/door
            yield "furniture/bench_iron", bx, by, ground(bx, by) + .06, face + rr.uniform(-6, 6), 1.0
        tx2, ty2 = mx + nx * 2.6, my + ny * 2.6            # bin next to the door
        if not R.in_lane(tx2, ty2, .5):
            yield "furniture/bin_steel", tx2, ty2, ground(tx2, ty2) + .06, rr.uniform(0, 360), 1.0

    # ---- street lamps along the roads through the cell (none are mapped)
    box = cell_box(CELL)
    sf = surfaces(cell)
    seen = set()
    for rd in R.drivable():
        if rd["kind"] not in ("residential", "service"): continue
        ln = R.line(rd)
        if not ln.intersects(box): continue
        seg = ln.intersection(box.buffer(.5))
        segs = list(getattr(seg, "geoms", [seg]))
        segs = [s for s in segs if s.geom_type == "LineString" and s.length > 8]
        if not segs: continue
        for s in segs:
            n = max(1, int(s.length // LAMP_STEP))
            for k in range(n):
                t = s.length * (k + .5) / n
                p = s.interpolate(t)
                p2 = s.interpolate(min(s.length, t + .5))
                dx, dy = p2.x - p.x, p2.y - p.y; L2 = math.hypot(dx, dy) or 1
                nx, ny = -dy / L2, dx / L2
                off = rd["width"] / 2 + 1.3
                best = None
                for sgn in (1, -1):
                    x2, y2 = p.x + nx * sgn * off, p.y + ny * sgn * off
                    if not box.buffer(-1).contains(Point(x2, y2)): continue
                    if R.in_lane(x2, y2, .4): continue
                    c = _cls(sf, x2, y2)
                    if c in ("carriageway", "building", "parking", "water"): continue
                    if any(Polygon(b["ring"]).buffer(.8).contains(Point(x2, y2)) for b in _buildings(CELL)): continue
                    key = (round(x2 / 6), round(y2 / 6))
                    if key in seen: continue
                    best = (x2, y2, c); break
                if best is None: continue
                seen.add((round(best[0] / 6), round(best[1] / 6)))
                x2, y2, c = best
                rot = math.degrees(math.atan2(p.y - y2, p.x - x2))
                nm = "lamp_conc" if rng(round(x2), round(y2), "lamp").random() < .6 else "lamp_steel"
                yield "lights/" + nm, x2, y2, ground(x2, y2) + _DZ.get(c, 0), rot, 1.0


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if not g.is_empty and g.contains(p): return k
    return None