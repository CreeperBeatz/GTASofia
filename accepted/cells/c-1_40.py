"""c-1_40 — Obelya south, depot side: the railway yard tracks that cross this cell.

The depot spurs/sidings (kind rail_rail) are NOT drawn by any shared ground
module (tram.py only takes rail_tram, structures.py only bridges).  This cell
draws the clipped parts of the rail_rail records that cross it: ballast bed,
concrete sleepers, rail heads.  Where a spur crosses the service road near
(-1995, 6555) the track is split: full bed off the carriageway, flat rails
only across it (a flush level crossing, nothing standing in a traffic lane).

Standalone file: the rail helpers are copied here on purpose (no cross-imports
between gen/cells).
"""
import math

import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng
from ks import roads as RO

# ---- constants (standard gauge 1435, Sofia depot spurs) ----------------------
GAUGE = 1.435
RAIL_W = 0.07
RAIL_OFF = GAUGE / 2 + RAIL_W / 2        # 0.7525 m, rail centre from track centre
BALLAST_W = 3.3                          # bed width incl. shoulders
BALLAST_DZ = 0.08                        # ballast top above terrain (grass sits at 0.06)
SLEEP_L, SLEEP_W = 2.5, 0.22             # concrete sleeper
SLEEP_DZ = 0.28                          # sleeper head above terrain
RAIL_DZ = 0.44                           # rail head above terrain
SLEEP_PITCH = 1.0                        # sleeper spacing, m (lod 0)
Z_STEP = 0.012                           # per-record z step: overlapping ballast at
                                         # the switches must not be coplanar


WIRE_DZ = 5.94                           # contact wire above rd z (5.5 over rail)
MAST_EVERY = 55.0                        # catenary mast spacing, m
MAST_OFF = 3.4                           # mast distance from track centre
POLE_H = 8.2
WIRE_SAG = 0.28


def _clip_seg(ax, ay, bx, by, x0, y0, x1, y1):
    """Liang-Barsky: clip one segment to the rectangle. (t0, t1) or None."""
    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if p == 0:
            if q < 0: return None
        else:
            r = q / p
            if p < 0:
                if r > t1: return None
                if r > t0: t0 = r
            else:
                if r < t0: return None
                if r < t1: t1 = r
    return t0, t1


def _clip_run(pts, zs, x0, y0, x1, y1):
    """Clip a polyline to the rectangle -> list of ([(x, y), ...], [z, ...]) runs."""
    runs, cur, curz = [], [], []
    for i in range(len(pts) - 1):
        ab = _clip_seg(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], x0, y0, x1, y1)
        if ab is None:
            if len(cur) > 1: runs.append((cur, curz))
            cur, curz = [], []
            continue
        t0, t1 = ab
        za, zb = zs[i], zs[i + 1] if i + 1 < len(zs) else zs[i]
        pa = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t0, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t0)
        pb = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t1, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t1)
        if not cur or math.hypot(cur[-1][0] - pa[0], cur[-1][1] - pa[1]) > 1e-6:
            cur.append(pa); curz.append(za + (zb - za) * t0)
        cur.append(pb); curz.append(za + (zb - za) * t1)
    if len(cur) > 1: runs.append((cur, curz))
    return runs


def _rail_runs(box, kinds=("rail_rail",)):
    """Every rail record of the region clipped to the cell box.  Boxes do not
    overlap, so each cell draws exactly its own share, once."""
    x0, y0, x1, y1 = box
    out = []
    for rd in D.roads:
        if rd["kind"] not in kinds or rd.get("tunnel") or rd.get("bridge"): continue
        pts = rd.get("pts") or []
        if len(pts) < 2: continue
        pts = [(float(p[0]), float(p[1])) for p in pts]
        if max(p[0] for p in pts) < x0 or min(p[0] for p in pts) > x1: continue
        if max(p[1] for p in pts) < y0 or min(p[1] for p in pts) > y1: continue
        zs = rd["z"]
        zs = [float(z) for z in zs] if isinstance(zs, list) else [float(zs)] * len(pts)
        runs = _clip_run(pts, zs, x0, y0, x1, y1)
        if runs:
            # lift runs whose rail data sits below the terrain (yard patches,
            # grass) so the ballast bed stands on the ground instead of buried
            runs = [(p, [z + max(0.0, ground(x, y) + .09 - BALLAST_DZ - z)
                         for (x, y), z in zip(p, z)]) for p, z in runs]
            tags = rd.get("tags") or {}
            out.append(dict(id=rd["id"], runs=runs,
                            elec=tags.get("electrified") == "contact_line"))
    return out


def _sleepers(m, pts, zs, zc):
    """Flat concrete-sleeper heads along the run (one quad each, lod 0 only)."""
    segs, total = [], 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append(L); total += L
    if total < SLEEP_PITCH or not segs: return
    n = int(total / SLEEP_PITCH)
    si, along = 0, 0.0
    for k in range(n):
        s = (k + .5) * SLEEP_PITCH
        while si < len(segs) - 1 and s > along + segs[si]:
            along += segs[si]; si += 1
        if si >= len(segs) or segs[si] <= 0: continue
        t = (s - along) / segs[si]
        a, b = pts[si], pts[si + 1]
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        tx, ty = (b[0] - a[0]) / segs[si], (b[1] - a[1]) / segs[si]
        nx, ny = -ty, tx
        z = zs[si] + (zs[si + 1] - zs[si]) * t + SLEEP_DZ + zc
        h, l = SLEEP_W / 2, SLEEP_L / 2
        e1x, e1y = tx * h, ty * h           # along the track
        e2x, e2y = nx * l, ny * l           # across the track
        m.quad("concrete",
               (px - e1x - e2x, py - e1y - e2y, z),
               (px + e1x - e2x, py + e1y - e2y, z),
               (px + e1x + e2x, py + e1y + e2y, z),
               (px - e1x + e2x, py - e1y + e2y, z),
               color="#6e6a61")


def _ballast(m, run, zc, across=False):
    """The gravel bed.  Across a carriageway it is dropped to a flat low mound
    (ground + 0.12) so nothing stands above the checker's 0.2 m lane threshold,
    whatever the record's z stagger is."""
    pts, zs = run
    if across: zs = [ground(x, y) + .12 for (x, y) in pts]
    m.ribbon("ballast", pts, BALLAST_W, zs, color="#8f887b")


def _track(m, run, zc, lod):
    """Sleepers and rail heads — only off the carriageway."""
    pts, zs = run
    if lod == 0: _sleepers(m, pts, zs, zc)
    for s in (-RAIL_OFF, RAIL_OFF):        # rail heads: two narrow bright ribbons
        m.ribbon("rail", pts, RAIL_W * 1.4, [z + RAIL_DZ + zc for z in zs], offset=s,
                 color="#7d7469")


def _mast_side(run, others):
    """Masts go to the side away from the parallel electrified track."""
    pts, zs = run
    L = _run_len(pts)
    (qx, qy), tx, ty = _run_at(pts, L * .5)
    best, bd = None, 15.0
    for opts in others:
        for k in range(0, 12):
            (ox, oy), _, _ = _run_at(opts, _run_len(opts) * k / 11)
            d = math.hypot(ox - qx, oy - qy)
            if d < bd: bd, best = d, (ox, oy)
    if best is None: return -1
    cross = tx * (best[1] - qy) - ty * (best[0] - qx)
    return -1 if cross > 0 else 1


def _catenary(m, run, zc, others, lane_exp):
    """Poles + arms + contact wire with sag between supports (lod 0 only)."""
    pts, zs = run
    L = _run_len(pts)
    if L < 20: return
    side = _mast_side(run, others)
    (px0, py0), tx, ty = _run_at(pts, 0.0)
    nx, ny = -ty, tx
    stations = []
    s = 12.0
    while s < L - 6:
        (x, y), _, _ = _run_at(pts, s)
        mx, my = x + nx * side * MAST_OFF, y + ny * side * MAST_OFF
        if not (lane_exp is not None and lane_exp.contains(Point(mx, my))):
            stations.append((s, mx, my))
        s += MAST_EVERY
    if not stations: return
    wire = []
    bounds = [0.0] + [st[0] for st in stations] + [L]
    for s0, s1 in zip(bounds[:-1], bounds[1:]):
        n = 5 if s1 - s0 > 20 else 2
        for k in range(n + 1):
            u = k / n
            s = s0 + (s1 - s0) * u
            (x, y), _, _ = _run_at(pts, s)
            sag = WIRE_SAG * 4 * u * (1 - u) if 0 < u < 1 else 0.0
            wire.append((x, y, _run_z(zs, pts, s) + WIRE_DZ - sag + zc))
    m.tube("metal_dark", wire, 0.02, sides=3, caps=False, color="#565a5e")
    for s, mx, my in stations:
        (x, y), _, _ = _run_at(pts, s)
        z = _run_z(zs, pts, s) + zc
        m.tube("concrete", [(mx, my, z), (mx, my, z + POLE_H)], 0.11, sides=3, color="#9b9994")
        m.tube("metal_dark", [(mx, my, z + POLE_H - .15), (x, y, z + POLE_H - .15)], .03, sides=3,
               caps=False, color="#565a5e")
        m.tube("metal_dark", [(x, y, z + POLE_H - .15), (x, y, z + WIRE_DZ + .05)], .014, sides=3,
               caps=False, color="#565a5e")


def _lane(box):
    """Drivable carriageways near this cell, a little wider than the checker's
    lane, so track pieces never stand in a traffic lane."""
    near = shapely.box(*box).buffer(30)
    gs = [RO.line(r).buffer(r.get("width", 6) / 2 + .4, cap_style=2)
          for r in RO.drivable() if not r["tunnel"] and not r["bridge"]
          and RO.line(r).intersects(near)]
    return shapely.union_all(gs) if gs else None


def _split(run, lane):
    """(off-carriageway pieces, across-carriageway pieces) of one clipped run.
    The lane is grown by the ballast half width plus a margin, so even the
    corners of the wide ribbons stay clear of the carriageway."""
    pts, zs = run
    if lane is None: return [run], []
    lane = lane.buffer(BALLAST_W / 2 + .2)
    g = LineString(pts)
    def pieces(geom):
        res = []
        for q in getattr(geom, "geoms", [geom]):
            if q.geom_type != "LineString" or q.length < .5: continue
            cs = [(float(c[0]), float(c[1])) for c in q.coords]
            zz = [_run_z(zs, pts, g.project(Point(c))) for c in cs]
            res.append((cs, zz))
        return res
    return pieces(g.difference(lane)), pieces(g.intersection(lane))


def _run_len(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:]))


def _run_at(pts, s):
    """Point and unit tangent at arc length s along a run."""
    acc = 0.0
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= acc + L or i == len(pts) - 2:
            t = (s - acc) / L if L > 0 else 0.0
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), \
                   ((b[0] - a[0]) / L if L else 1.0), ((b[1] - a[1]) / L if L else 0.0)
        acc += L
    return pts[-1], 1.0, 0.0


def _run_z(zs, pts, s):
    """z at arc length s along the run (zs is per clipped vertex)."""
    if len(zs) != len(pts) or not pts: return zs[0] if zs else 0.0
    acc = 0.0
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= acc + L or i == len(pts) - 2:
            u = (s - acc) / L if L else 0.0
            return zs[i] + (zs[i + 1] - zs[i]) * u
        acc += L
    return zs[-1]


def build(cell, m, lod):
    box = D.cells[cell]["bounds"]
    lane = _lane(box)
    lane_exp = lane.buffer(BALLAST_W / 2 + .2) if lane is not None else None
    recs = _rail_runs(box)
    elec_runs = [run[0] for rec in recs if rec["elec"] for run in rec["runs"]]
    for i, rec in enumerate(recs):
        zc = i * Z_STEP
        for run in rec["runs"]:
            outs, ins = _split(run, lane)
            for piece in outs: _ballast(m, piece, zc)
            for piece in ins: _ballast(m, piece, zc, across=True)
            for piece in outs: _track(m, piece, zc, lod)
            for piece in ins:                       # flat crossing: rails only
                pts, zs = piece
                for s in (-RAIL_OFF, RAIL_OFF):
                    m.ribbon("rail", pts, RAIL_W * 1.4,
                             [ground(x, y) + .16 for (x, y) in pts],
                             offset=s, color="#8d867b")
            if rec["elec"] and lod == 0:
                _catenary(m, run, zc, [p for p in elec_runs if p is not run[0]], lane_exp)


def place(cell):
    return []