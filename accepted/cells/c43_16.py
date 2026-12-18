"""c43_16: the depot's north half - warehouse sheds behind the yard tracks.
The mapped yard tracks get ballast, rails and sleepers (no shared ground module
builds rail_rail); a wagon stands on one siding and containers / cabinets / bins
line up against the warehouse walls.

Nothing stands in a traffic lane, nothing inside a building, props stand on ground.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R
from ks.mesh import _offset

GAUGE = 1.435                       # m, standard gauge (the main line is tagged 1435)
RAIL_W = 0.07
RAIL_OFF = GAUGE / 2 + RAIL_W / 2   # rail centre from track centre: 0.7525
RAIL_H = 0.12
SLEEP_L, SLEEP_W = 2.5, 0.24
SLEEP_P = 0.8                       # sleeper pitch at lod 0
BALLAST_HALF = 1.9                  # ballast shoulder outside the rails
BALLAST_DZ = 0.12                   # above the industrial / apron pads (0.02-0.08)
SLEEP_TOP = 0.28                    # sleeper head = rail base above ground
DUP = 1.4                           # centre lines closer than this are one track
RAIL_COL = "#7d7469"                # rusty web, toned head
_PROF = [(-RAIL_W / 2, 0.), (-RAIL_W / 2, RAIL_H), (RAIL_W / 2, RAIL_H), (RAIL_W / 2, 0.)]
_CUT = ("carriageway", "pavement", "path_paved", "path_unpaved", "water", "steps")
_Z = {"pavement": .13, "path_paved": .13, "path_unpaved": .02, "parking": .0,
      "industrial": .02, "yard": .06, "grass": .06}


def _lines(cell, kinds):
    """Track centre lines inside the cell, de-duplicated like a real yard: a line
    survives only where it is more than DUP from everything accepted before it
    (long ways first), so parallel roads and switch tails are not drawn twice."""
    bx = cell_box(cell)
    cands = []
    for r in D.roads:
        if r["kind"] not in kinds or r.get("tunnel") or len(r["pts"]) < 2: continue
        g = LineString(r["pts"])
        if g.intersects(bx): cands.append((g, r["id"]))
    cands.sort(key=lambda c: -c[0].length)
    acc, out = [], []
    for g, lid in cands:
        n = max(8, int(g.length / 6))
        pts = [g.interpolate(g.length * i / (n - 1)) for i in range(n)]
        runs, cur = [], []
        for p in pts:
            if all(shapely.distance(a, p) > DUP for a in acc):
                if cur and p.distance(cur[-1]) > 18: runs.append(cur); cur = []
                cur.append(p)
            elif len(cur) > 1: runs.append(cur); cur = []
        if len(cur) > 1: runs.append(cur)
        runs = [r for r in runs if len(r) > 1 and LineString(r).length >= 8]
        if not runs: continue
        geom = LineString(runs[0]) if len(runs) == 1 else shapely.unary_union([LineString(r) for r in runs])
        shapely.prepare(geom); acc.append(geom)
        for part in shapely.get_parts(geom.intersection(bx)):
            if part.geom_type == "LineString" and part.length > 4: out.append((lid, part))
    return out


def _cutout(cell):
    """Surfaces the bed must not lie on: roads, paths, water and building footprints."""
    S = surfaces(cell)
    gs = [S[k] for k in _CUT if S.get(k) is not None and not S[k].is_empty]
    b = S.get("building")
    if b is not None and not b.is_empty: gs.append(b)
    if not gs: return None
    g = shapely.union_all(gs); shapely.prepare(g)
    return g


def _rails(m, part, lod, cut, beds):
    """Ballast bed + two rails (and sleepers at lod 0) along one clipped track."""
    buf = part.buffer(BALLAST_HALF, join_style="round")
    if cut is not None: buf = buf.difference(cut)
    if not buf.is_empty: beds.append(buf)
    coords = [(c[0], c[1]) for c in part.simplify(0.05).coords]
    pts = [coords[0]]
    for a, b in zip(coords, coords[1:]):
        la = math.dist(a, b)
        if la > 30:
            k = int(la // 25)
            pts += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(1, k)]
        pts.append((b[0], b[1]))
    r2 = np.asarray(pts)[:, :2]
    z = (lambda xs, ys: ground(xs, ys) + SLEEP_TOP) if not lod else (lambda xs, ys: ground(xs, ys) + 0.13)
    if not lod and cut is not None:
        L = LineString(pts)
        for k in range(int(L.length / SLEEP_P) + 1):
            s = k * SLEEP_P; p = L.interpolate(s)
            if shapely.contains(cut, p): continue
            a, b = L.interpolate(max(0, s - .6)), L.interpolate(min(L.length, s + .6))
            d = np.array([b.x - a.x, b.y - a.y]); d /= max(1e-9, math.hypot(*d)); nrm = np.array([-d[1], d[0]])
            zt = ground(p.x, p.y) + SLEEP_TOP
            w, l = SLEEP_W / 2, SLEEP_L / 2
            Q = lambda u, v: (p.x + d[0] * u + nrm[0] * v, p.y + d[1] * u + nrm[1] * v)
            f = rng("slp", k, round(p.x), round(p.y)).uniform(.84, 1.06)
            col = "#%02x%02x%02x" % (min(255, int(0xa2 * f)), min(255, int(0x9d * f)), min(255, int(0x92 * f)))
            m.quad("concrete", (*Q(-l, -w), zt), (*Q(l, -w), zt), (*Q(l, w), zt), (*Q(-l, w), zt), color=col)
    for sgn in (1, -1):
        if lod:
            m.ribbon("rail", r2, RAIL_W, z, offset=sgn * RAIL_OFF, color=RAIL_COL)
        else:
            m.sweep("rail", _PROF, _offset(r2, sgn * RAIL_OFF), z=z, color=RAIL_COL)


def build(cell, m, lod):
    beds = []
    cut = _cutout(cell)
    for lid, part in _lines(cell, ("rail_rail",)):
        _rails(m, part, lod, cut, beds)
    if beds:
        bed = shapely.union_all(beds).intersection(cell_box(cell))
        m.drape("ballast", bed, BALLAST_DZ, 16 if lod else 4)


def _spot(cell, x, y, ok):
    """A standing point on one of the surfaces in ok, out of the lanes."""
    if R.in_lane(x, y, .3): return None
    S = surfaces(cell)
    for k in ok:
        g = S.get(k)
        if g is not None and not g.is_empty and shapely.contains(g, Point(x, y)):
            return x, y, ground(x, y) + _Z.get(k, 0.), k
    return None


def place(cell):
    """Depot props: a wagon on a long siding, containers and cabinets by the warehouses."""
    bx = cell_box(cell)
    S = surfaces(cell)
    bld = S.get("building")
    lines = _lines(cell, ("rail_rail",))
    for lid, part in lines:                       # one wagon on a long straight siding
        if part.length < 90: continue
        s = part.length * 0.45
        p = part.interpolate(s)
        a, b = part.interpolate(max(0, s - 8)), part.interpolate(min(part.length, s + 8))
        ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        if bld is not None and not bld.is_empty and p.buffer(9).intersects(bld): continue
        if R.in_lane(p.x, p.y, .5): continue
        yield "vehicles/wagon", p.x, p.y, ground(p.x, p.y) + SLEEP_TOP + RAIL_H, ang, 1.0
        break
    for bid in ("w106413851", "m2684121760"):     # containers and cabinets by the walls
        b = D.by_id.get(bid)
        if b is None: continue
        ring = [tuple(p) for p in b["ring"]]
        rr = rng(bid, "props")
        k = 0
        for i in range(len(ring)):
            if k >= 3: break
            a, b2 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            L = math.hypot(*(b2 - a))
            if L < 12: continue
            n = np.array([-(b2 - a)[1], (b2 - a)[0]]) / L
            for sgn in (1, -1):
                q = a + (b2 - a) * rr.uniform(.3, .7) + n * sgn * 2.6
                if not bx.contains(Point(q[0], q[1])): continue
                sp = _spot(cell, q[0], q[1], ("industrial", "yard", "parking"))
                if sp is None: continue
                rot = math.degrees(math.atan2(*(b2 - a)[::-1])) + (0 if sgn > 0 else 180)
                k += 1
                if k % 2: yield "furniture/container", sp[0], sp[1], sp[2], rot, 1.0
                else: yield "furniture/cabinet", sp[0], sp[1], sp[2], rot, 1.0
        q = np.array(ring[0]) + np.array([rr.uniform(-3, 3), rr.uniform(-3, 3)])
        sp = _spot(cell, q[0], q[1], ("industrial", "yard"))
        if sp: yield "furniture/bin_steel", sp[0], sp[1], sp[2], rr.uniform(0, 360), 1.0