"""Deeper into the village edge (cell c-19_12).

Three fenced yards with drives on the Ravnishche road side, a worn path to a
house down in the trees, a dirt spur to a little utility shed; beds, hedges,
firewood piles, bins by the gates and a picnic spot in the wood.
"""
import functools
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, kit
from ks import roads as RO

try:
    from ks import build as _B
    _arch_of = _B.arch_of
except Exception:                                    # never fail on import
    _arch_of = lambda b: "house"

# ---- sizes (metres)
MARGIN = 2.2          # yard width outside the footprint
FARM_MARGIN = 2.0     # yard width outside a farm building
FENCE_H = 1.45        # fence height
GATE_W = 3.6          # gate opening in the fence
DRIVE_W = 2.4         # house drive width
FARM_W = 3.0          # farm drive width
PATH_W = 1.3          # worn footpath width
Z_SOIL = 0.08         # yard soil over the grass drape (+0.06)
Z_DRIVE = 0.10        # drive over the yard soil
Z_RUT = 0.125         # wheel ruts over the drive
Z_RAMP = 0.16         # concrete crossing over the pavement (+0.13)
Z_PATH = 0.09         # worn footpath over grass
Z_BED = 0.11          # vegetable bed soil
KINDS = ("residential", "unclassified", "service", "living_street", "track", "road")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02}
_PAVE = ("pavement", "path_paved", "cycleway", "steps")


def _unit(x, y):
    n = math.hypot(x, y)
    return (x / n, y / n) if n > 1e-9 else (0.0, 0.0)


def _bezier(a, b, ctrl, n):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        out.append((u * u * a[0] + 2 * u * t * ctrl[0] + t * t * b[0],
                    u * u * a[1] + 2 * u * t * ctrl[1] + t * t * b[1]))
    return out


@functools.lru_cache(None)
def _roads(cell):
    """Road centrelines near the cell: (LineString, record)."""
    cb = sbox(*D.cells[cell]["bounds"]).buffer(70)
    out = []
    for w in D.roads:
        if w["kind"] not in KINDS or w.get("bridge") or w.get("tunnel") or len(w.get("pts") or []) < 2:
            continue
        g = LineString([p[:2] for p in w["pts"]])
        if g.intersects(cb):
            out.append((g, w))
    return tuple(out)


@functools.lru_cache(None)
def _lane_cut():
    """Areas a fence must keep out of: every drivable lane + 1.2 m."""
    gs = [RO.line(r).buffer((r["width"] or 5) / 2 + 1.2, cap_style=2)
          for r in RO.drivable() if not r["bridge"] and not r["tunnel"]]
    return shapely.union_all(gs) if gs else None


def _nearest(rl, x, y):
    p = Point(x, y)
    best = None
    for g, w in rl:
        q = nearest_points(p, g)[1]
        d = p.distance(q)
        if best is None or d < best[0]:
            best = (d, w, q)
    return best


def _largest(g):
    if g is None or g.is_empty:
        return None
    if g.geom_type == "Polygon":
        return g
    ps = [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon" and not p.is_empty]
    return max(ps, key=lambda p: p.area) if ps else None


def _door_front(b, rp):
    """Point 1.6 m in front of the footprint edge nearest the road."""
    ring = b["ring"]
    best = None
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        d = math.hypot(mx - rp.x, my - rp.y)
        if best is None or d < best[0]:
            best = (d, mx, my, p, q)
    _, mx, my, p, q = best
    nx, ny = _unit(q[1] - p[1], -(q[0] - p[0]))
    if (rp.x - mx) * nx + (rp.y - my) * ny < 0:
        nx, ny = -nx, -ny
    return (mx + nx * 1.6, my + ny * 1.6)


def _yard_poly(b, cb, margin):
    x0, y0, x1, y1 = b.poly().bounds
    r = sbox(x0 - margin, y0 - margin, x1 + margin, y1 + margin).intersection(cb)
    lane = _lane_cut()
    if lane is not None:
        r = r.difference(lane)
    r = _largest(r)
    return r if r is not None and r.area > 14 else None


def _gate_on(poly, a, b):
    """Where the line a->b first leaves/enters the yard: the boundary point nearest a."""
    line = LineString([a, b])
    hit = line.intersection(poly.boundary)
    if hit.is_empty:
        return None
    pts = [hit] if hit.geom_type == "Point" else [g for g in hit.geoms if g.geom_type == "Point"]
    if not pts:
        return None
    q = min(pts, key=lambda p: math.hypot(p.x - a[0], p.y - a[1]))
    return (q.x, q.y)


def _gate_dir(poly, g):
    """Unit vector along the fence edge the gate sits in."""
    pts = list(poly.exterior.coords)[:-1]
    best, bd = (1.0, 0.0), 1e9
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 1e-6:
            continue
        t = ((g[0] - a[0]) * dx + (g[1] - a[1]) * dy) / (L * L)
        d = abs(t - 0.5) * L + math.hypot(g[0] - (a[0] + dx * t), g[1] - (a[1] + dy * t)) * 3
        if d < bd:
            bd, best = d, (dx / L, dy / L)
    return best


@functools.lru_cache(None)
def _cls(cell):
    sf = surfaces(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, pt):
                return k
        return None
    return cls


@functools.lru_cache(None)
def _others(cell, self_id, pad=0.4):
    """Union of neighbouring building footprints (buffered), excluding `self_id`."""
    cb = sbox(*D.cells[cell]["bounds"]).buffer(30)
    gs = [b.poly().buffer(pad) for b in D.buildings if b["id"] != self_id
          and b.poly().intersects(cb)]
    return shapely.union_all(gs) if gs else None


def _fence_run(m, a, b, style, r, lod):
    """One straight fence run; concrete posts, then wire / planks / sheet."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 0.35:
        return
    step = 2.4 if lod == 0 else 5.0
    n = max(1, int(round(L / step)))
    posts = [(a[0] + dx * i / n, a[1] + dy * i / n) for i in range(n + 1)]
    h = FENCE_H
    pcol = r.choice(("#b3aea2", "#a9a498", "#bcb8ac", "#9d998d"))
    for px, py in posts:
        gz = float(ground(px, py))
        m.box("concrete", (px, py, gz + h / 2 - 0.08), (0.09, 0.09, h + 0.16), color=pcol)
    ang = math.degrees(math.atan2(dy, dx))
    if style == "wire":
        for k, off in enumerate((0.45, 0.9, 1.3)):
            if lod and k:
                continue
            m.tube("metal_dark", [(px, py, float(ground(px, py)) + off) for px, py in posts],
                   0.018, sides=3, caps=False)
    elif style == "plank":
        seg = L / n
        rh = (h - 0.3) / 3
        for i in range(n):
            (x0, y0), (x1, y1) = posts[i], posts[i + 1]
            zc = (float(ground(x0, y0)) + float(ground(x1, y1))) / 2
            for rr in range(3):
                vz = 0.16 + rr * rh + rh / 2
                col = r.choice(("#a29070", "#96856a", "#ab9a7c", "#8d7c62"))
                m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, zc + vz - 0.02),
                      (seg + 0.02, 0.05, rh - 0.035), rot=ang, color=col)
    else:                                                        # sheet metal
        n_seg = max(1, int(round(L / 1.9)))
        seg = L / n_seg
        for i in range(n_seg):
            t0 = (i + 0.5) / n_seg
            px, py = a[0] + dx * t0, a[1] + dy * t0
            gz = float(ground(px, py))
            col = r.choice(("#b9bcbe", "#94989a", "#c6c3b6", "#7f8488", "#aab4ad"))
            m.box("metal", (px, py, gz + (h - 0.1) / 2 + 0.03), (seg + 0.03, 0.045, h - 0.1),
                  rot=ang, color=col)


def _trim_seg(a, b, avoid):
    """Portion(s) of segment a-b that stay outside the avoid geometry."""
    if avoid is None:
        return [(a, b)]
    g = LineString([a, b]).difference(avoid)
    parts = [g] if g.geom_type == "LineString" else list(getattr(g, "geoms", []))
    out = []
    for p in parts:
        if p.geom_type != "LineString" or p.length < 0.35:
            continue
        cs = list(p.coords)
        out.append((cs[0], cs[-1]))
    return out


def _fence_ring(m, poly, gaps, style, r, lod, faces=None, rp=None, avoid=None):
    """Fence around a yard polygon; gaps: [(x, y)] gate positions cut GATE_W openings.
    avoid: geometry (e.g. a building footprint) the fence must not touch."""
    pts = list(poly.exterior.coords)[:-1]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 0.35:
            continue
        if faces is not None:
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            nx, ny = dy / L, -dx / L                      # outward for a CCW ring
            if (rp.x - mx) * nx + (rp.y - my) * ny <= 0:
                continue
        ux, uy = dx / L, dy / L
        cuts = []
        for g in gaps:
            t = (g[0] - a[0]) * ux + (g[1] - a[1]) * uy
            if -0.3 < t < L + 0.3:
                gx, gy = a[0] + ux * min(max(t, 0.0), L), a[1] + uy * min(max(t, 0.0), L)
                if math.hypot(g[0] - gx, g[1] - gy) < 1.0:
                    cuts.append((max(0.0, t - GATE_W / 2), min(L, t + GATE_W / 2)))
        cuts.sort()
        segs, s0 = [], 0.0
        for c0, c1 in cuts:
            if c0 > s0 + 1e-6:
                segs.append((s0, c0))
            s0 = max(s0, c1)
        if s0 < L - 1e-6:
            segs.append((s0, L))
        for s0, s1 in segs:
            if s1 - s0 >= 0.35:
                for p0, p1 in _trim_seg((a[0] + ux * s0, a[1] + uy * s0),
                                        (a[0] + ux * s1, a[1] + uy * s1), avoid):
                    _fence_run(m, p0, p1, style, r, lod)


def _gate_posts(m, poly, g, r, fp=None):
    u = _gate_dir(poly, g)
    posts = []
    for s in (-1, 1):
        px, py = g[0] + u[0] * s * (GATE_W / 2 + 0.12), g[1] + u[1] * s * (GATE_W / 2 + 0.12)
        if fp is not None and fp.buffer(0.3).covers(Point(px, py)):
            return                                        # gate too close to the wall
        posts.append((px, py))
    for px, py in posts:
        gz = float(ground(px, py))
        m.box("concrete", (px, py, gz + 0.87), (0.14, 0.14, 1.94), color="#b1aca0")
    gz = float(ground(g[0], g[1]))
    m.tube("metal_dark", [(g[0] - u[0] * GATE_W / 2, g[1] - u[1] * GATE_W / 2, gz + 1.72),
                          (g[0] + u[0] * GATE_W / 2, g[1] + u[1] * GATE_W / 2, gz + 1.72)],
           0.022, sides=4)


def _bins(m, poly, gate, away, r, lod):
    """Wheelie bins beside the gate post, inside the yard, clear of the lane."""
    if lod or r.random() > 0.75:
        return
    u = _gate_dir(poly, gate)
    cut = _lane_cut()
    for s in (1, -1):
        x = gate[0] + u[0] * 2.6 * s - away[0] * 0.3
        y = gate[1] + u[1] * 2.6 * s - away[1] * 0.3
        pt = Point(x, y)
        if not poly.contains(pt) or (cut is not None and cut.covers(pt)):
            continue
        n = r.choice((1, 2))
        for i in range(n):
            bx = x + u[0] * i * 0.72
            by = y + u[1] * i * 0.72
            gz = float(ground(bx, by))
            col = r.choice(("#4d5a49", "#565b60", "#5d5346"))
            m.box("plastic", (bx, by, gz + 0.5), (0.52, 0.72, 0.88),
                  rot=math.degrees(math.atan2(u[1], u[0])), color=col)
            m.box("plastic", (bx, by, gz + 0.97), (0.56, 0.76, 0.08),
                  rot=math.degrees(math.atan2(u[1], u[0])), color=col)
        return


def _drive(m, a, b, ctrl, wd, lod, cls):
    """Hard dirt drive: soil ribbon, wheel ruts, concrete where it crosses pavement."""
    pts = _bezier(a, b, ctrl, 10 if lod == 0 else 5)
    m.ribbon("soil", pts, wd, z=lambda xs, ys: ground(xs, ys) + Z_DRIVE)
    run = []
    for p in pts:
        if cls(p[0], p[1]) in _PAVE:
            run.append(p)
        else:
            if len(run) >= 2:
                m.ribbon("concrete", run, wd + 0.25, z=lambda xs, ys: ground(xs, ys) + Z_RAMP)
            run = []
    if len(run) >= 2:
        m.ribbon("concrete", run, wd + 0.25, z=lambda xs, ys: ground(xs, ys) + Z_RAMP)
    if lod == 0:
        for s in (-1, 1):
            off = []
            for i, (x, y) in enumerate(pts):
                j, k = min(i + 1, len(pts) - 1), max(i - 1, 0)
                ux, uy = _unit(pts[j][0] - pts[k][0], pts[j][1] - pts[k][1])
                off.append((x - uy * 0.62 * s, y + ux * 0.62 * s))
            m.ribbon("soil", off, 0.16, z=lambda xs, ys: ground(xs, ys) + Z_RUT)


def _yard_soil(m, poly, fp):
    """Compacted soil inside the fence, footprint left as a hole."""
    ring = [tuple(p)[:2] for p in poly.exterior.coords][:-1]
    holes = ()
    h = _largest(fp.intersection(poly)) if fp is not None else None
    if h is not None and h.area > 1:
        hr = [tuple(p)[:2] for p in h.exterior.coords][:-1]
        if shapely.Polygon(hr).exterior.is_ccw:
            hr = hr[::-1]
        holes = (hr,)
    m.polygon("soil", ring, z=lambda xs, ys: ground(xs, ys) + Z_SOIL, holes=holes)


def _plant(m, x, y, gz, s, r):
    for a in (r.uniform(0, 60), r.uniform(60, 120), r.uniform(120, 180)):
        rad = math.radians(a)
        dx, dy = math.cos(rad) * s, math.sin(rad) * s
        m.quad("leaf", (x - dx, y - dy, gz), (x + dx, y + dy, gz),
               (x + dx, y + dy, gz + 2.1 * s), (x - dx, y - dy, gz + 2.1 * s),
               uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def _bed(m, x0, y0, x1, y1, r, lod):
    """Vegetable bed: soil, ridges, a few leaf plants."""
    bx = sbox(x0, y0, x1, y1)
    if bx.area < 2:
        return
    m.polygon("soil", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
              z=lambda xs, ys: ground(xs, ys) + Z_BED)
    if lod:
        return
    along_x = (x1 - x0) >= (y1 - y0)
    L, W = (x1 - x0), (y1 - y0)
    n_rows = max(1, int(W / 0.8))
    for k in range(n_rows):
        if along_x:
            ry = y0 + (k + 0.5) * W / n_rows
            m.box("soil", ((x0 + x1) / 2, ry, float(ground((x0 + x1) / 2, ry)) + Z_BED + 0.03),
                  (L - 0.25, 0.3, 0.2), color="#6e5b45")
            for i in range(max(1, int(L / 0.75))):
                px = x0 + (i + 0.5) * L / max(1, int(L / 0.75))
                _plant(m, px, ry, float(ground(px, ry)) + Z_BED + 0.1, 0.22, r)
        else:
            rx = x0 + (k + 0.5) * L / n_rows
            m.box("soil", (rx, (y0 + y1) / 2, float(ground(rx, (y0 + y1) / 2)) + Z_BED + 0.03),
                  (0.3, W - 0.25, 0.2), color="#6e5b45")
            for i in range(max(1, int(W / 0.75))):
                py = y0 + (i + 0.5) * W / max(1, int(W / 0.75))
                _plant(m, rx, py, float(ground(rx, py)) + Z_BED + 0.1, 0.22, r)


def _clothesline(m, a, b, r, lod):
    if lod:
        return
    za, zb = float(ground(*a)), float(ground(*b))
    for (px, py), pz in ((a, za), (b, zb)):
        m.tube("metal_dark", [(px, py, pz - 0.05), (px, py, pz + 1.72)], 0.035, sides=5)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    m.tube("metal", [(a[0], a[1], za + 1.68), (mx, my, (za + zb) / 2 + 1.5),
                     (b[0], b[1], zb + 1.68)], 0.012, sides=3, caps=False)
    for t in sorted(r.sample((0.26, 0.5, 0.74), r.randint(2, 3))):
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        top = za + (zb - za) * t + 1.64 - 0.16 * math.sin(math.pi * t)
        col = r.choice(("#d8d2c6", "#c3ccd2", "#ddd6c2", "#b9c2b6"))
        m.quad("fabric", (px - 0.32, py, top), (px + 0.32, py, top),
               (px + 0.28, py + 0.06, top - 0.72), (px - 0.28, py + 0.06, top - 0.72), color=col)


def _pile(m, x, y, along_x, r):
    gz = float(ground(x, y))
    for row in range(2):
        n = 4 - row
        for i in range(n):
            off = (i - (n - 1) / 2) * 0.24
            z = gz + 0.11 + row * 0.21
            if along_x:
                a, b = (x - 0.55, y + off, z), (x + 0.55, y + off, z)
            else:
                a, b = (x + off, y - 0.55, z), (x + off, y + 0.55, z)
            m.tube("wood", [a, b], 0.105, sides=6,
                   color=r.choice(("#8a7358", "#9c8a6e", "#7d6a52", "#a5947a")))


def _hedge(m, poly, skip, r, lod, fp=None):
    """A clipped hedge inside the fence along the edge farthest from `skip`."""
    if lod or r.random() > 0.6:
        return
    pts = list(poly.exterior.coords)[:-1]
    best = None
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 5:
            continue
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        d = math.hypot(mid[0] - skip[0], mid[1] - skip[1])
        if best is None or d > best[0]:
            best = (d, a, b, L)
    if best is None:
        return
    _, a, b, L = best
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = -uy, ux                                       # inward for a CCW ring
    p0 = (a[0] + ux * L * 0.18 + nx * 0.75, a[1] + uy * L * 0.18 + ny * 0.75)
    p1 = (a[0] + ux * L * 0.82 + nx * 0.75, a[1] + uy * L * 0.82 + ny * 0.75)
    if fp is not None and LineString([p0, p1]).distance(fp) < 0.8:
        return
    P = np.array([p0, p1])
    kit.hedge(m, P, ground(P[:, 0], P[:, 1]), r.uniform(0.9, 1.2), lod, r, half=0.42)


def _plan(cell):
    """Deterministic per-building plan: what kind of plot treatment it gets."""
    cb = sbox(*D.cells[cell]["bounds"]).buffer(1.5)
    rl = _roads(cell)
    out = {}
    for b in D.in_cell("buildings", cell):
        o = {}
        try:
            o = _B.params(b)
        except Exception:
            pass
        arch = o.get("arch") or _arch_of(b)
        ring = b["ring"]
        cx = sum(p[0] for p in ring) / len(ring)
        cy = sum(p[1] for p in ring) / len(ring)
        area = b["area"]
        near = _nearest(rl, cx, cy)
        if near is None:
            continue
        d, w, rp = near
        n = _unit(cx - rp.x, cy - rp.y)
        hw = (w["width"] or 5) / 2
        shoulder = (rp.x + n[0] * (hw + 0.7), rp.y + n[1] * (hw + 0.7))
        door = _door_front(b, rp)
        farm = b["kind"] == "shed" or (arch == "utility" and area >= 60)
        tiny = b["kind"] == "yes" and area < 45
        p = dict(d=d, rp=rp, shoulder=shoulder, door=door, farm=farm, arch=arch)
        if farm and d <= 34:
            kind = "farm"
        elif tiny:
            kind = "spur"
        elif area >= 60 and d <= 30 and Point(shoulder).within(cb):
            kind = "house?"
        else:
            kind = "path"
        if kind in ("farm", "house?"):
            poly = _yard_poly(b, cb, FARM_MARGIN if farm else MARGIN)
            gate = _gate_on(poly, shoulder, door) if poly is not None else None
            if poly is None or gate is None or math.hypot(gate[0] - shoulder[0], gate[1] - shoulder[1]) < 0.4:
                kind = "path"
                poly = None
            else:
                p["poly"] = poly
                p["gate"] = gate
        p["kind"] = kind
        out[b["id"]] = p
    return out


def _house_yard(m, b, p, r, lod):
    poly, gate, door = p["poly"], p["gate"], p["door"]
    cls = _cls(m._cell)
    fp = b.poly()
    fpb = fp.buffer(0.5)
    oth = _others(m._cell, b["id"])
    obs = fpb if oth is None else fpb.union(oth)
    _yard_soil(m, poly, fp)
    style = r.choice(("wire", "wire", "plank", "sheet"))
    _fence_ring(m, poly, [gate], style, r, lod, avoid=fpb)
    _gate_posts(m, poly, gate, r, fp)
    away = _unit(gate[0] - door[0], gate[1] - door[1])
    ctrl_mid = ((p["shoulder"][0] + gate[0]) / 2, (p["shoulder"][1] + gate[1]) / 2)
    px, py = _unit(gate[0] - p["shoulder"][0], gate[1] - p["shoulder"][1])
    off = r.uniform(-1.2, 1.2)
    ctrl = (ctrl_mid[0] - py * off, ctrl_mid[1] + px * off)
    _drive(m, p["shoulder"], gate, ctrl, DRIVE_W, lod, cls)
    m.ribbon("soil", [gate, door], 1.7, z=lambda xs, ys: ground(xs, ys) + Z_DRIVE)
    _bins(m, poly, gate, away, r, lod)
    drive = LineString([p["shoulder"], gate, door])
    if lod == 0:
        # bed in the corner farthest from the gate
        pts = [tuple(q)[:2] for q in poly.exterior.coords][:-1]
        c = poly.centroid
        corner = max(pts, key=lambda q: math.hypot(q[0] - gate[0], q[1] - gate[1]))
        ctr = (corner[0] + (c.x - corner[0]) * 0.4, corner[1] + (c.y - corner[1]) * 0.4)
        bx = sbox(ctr[0] - 1.9, ctr[1] - 0.9, ctr[0] + 1.9, ctr[1] + 0.9)
        if (LineString([gate, door]).distance(Point(ctr)) > 3.0 and poly.covers(bx)
                and not bx.intersects(obs)):
            _bed(m, ctr[0] - 1.9, ctr[1] - 0.9, ctr[0] + 1.9, ctr[1] + 0.9, r, lod)
        # clothesline along the far edge
        best = None
        for i in range(len(pts)):
            a, bb = pts[i], pts[(i + 1) % len(pts)]
            L = math.hypot(bb[0] - a[0], bb[1] - a[1])
            if L < 4:
                continue
            mid = ((a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2)
            dd = math.hypot(mid[0] - gate[0], mid[1] - gate[1])
            if best is None or dd > best[0]:
                best = (dd, a, bb, L)
        if best is not None and r.random() < 0.55:
            _, a, bb, L = best
            ux, uy = (bb[0] - a[0]) / L, (bb[1] - a[1]) / L
            nx, ny = -uy, ux
            p0 = (a[0] + ux * L * 0.22 + nx * 1.5, a[1] + uy * L * 0.22 + ny * 1.5)
            p1 = (a[0] + ux * L * 0.78 + nx * 1.5, a[1] + uy * L * 0.78 + ny * 1.5)
            ln = LineString([p0, p1])
            if poly.covers(Point(p0)) and poly.covers(Point(p1)) and ln.distance(obs) > 0.6:
                _clothesline(m, p0, p1, r, lod)
        _hedge(m, poly, gate, r, lod, obs)
        # firewood just outside the wall, by a corner
        if r.random() < 0.5:
            ring = b["ring"]
            xs = [q[0] for q in ring]
            ys = [q[1] for q in ring]
            corner = r.choice(((min(xs), min(ys)), (max(xs), min(ys)),
                               (max(xs), max(ys)), (min(xs), max(ys))))
            cxx = sum(xs) / len(xs)
            cyy = sum(ys) / len(ys)
            dx, dy = _unit(corner[0] - cxx, corner[1] - cyy)
            px2, py2 = corner[0] + dx * 0.95, corner[1] + dy * 0.95
            pt = Point(px2, py2)
            if (poly.contains(pt) and math.hypot(px2 - door[0], py2 - door[1]) > 2.6
                    and drive.distance(pt) > 1.7 and not obs.covers(pt)):
                _pile(m, px2, py2, abs(dy) > abs(dx), r)


def _farm_yard(m, b, p, r, lod):
    poly, gate, door = p["poly"], p["gate"], p["door"]
    cls = _cls(m._cell)
    fp = b.poly()
    oth = _others(m._cell, b["id"])
    obs = fp.buffer(0.5) if oth is None else fp.buffer(0.5).union(oth)
    _yard_soil(m, poly, fp)
    style = r.choice(("sheet", "sheet", "wire", "plank"))
    rp = p["rp"]
    _fence_ring(m, poly, [gate], style, r, lod, faces=True, rp=rp, avoid=fp.buffer(0.5))
    _gate_posts(m, poly, gate, r, fp)
    away = _unit(gate[0] - door[0], gate[1] - door[1])
    px, py = _unit(gate[0] - p["shoulder"][0], gate[1] - p["shoulder"][1])
    off = r.uniform(-0.8, 0.8)
    ctrl = ((p["shoulder"][0] + gate[0]) / 2 - py * off, (p["shoulder"][1] + gate[1]) / 2 + px * off)
    _drive(m, p["shoulder"], gate, ctrl, FARM_W, lod, cls)
    m.ribbon("soil", [gate, door], 2.2, z=lambda xs, ys: ground(xs, ys) + Z_DRIVE)
    _bins(m, poly, gate, away, r, lod)
    if lod == 0 and r.random() < 0.6:
        ring = b["ring"]
        xs = [q[0] for q in ring]
        ys = [q[1] for q in ring]
        corner = r.choice(((min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys))))
        cxx, cyy = sum(xs) / len(xs), sum(ys) / len(ys)
        dx, dy = _unit(corner[0] - cxx, corner[1] - cyy)
        px2, py2 = corner[0] + dx * 0.95, corner[1] + dy * 0.95
        pt = Point(px2, py2)
        drive = LineString([p["shoulder"], gate, door])
        if poly.contains(pt) and drive.distance(pt) > 2.0 and not obs.covers(pt):
            _pile(m, px2, py2, abs(dy) > abs(dx), r)


def _deep(m, b, p, r, lod):
    """House deep in its plot: worn path towards the road (or into the wood),
    a bed, a clothesline, firewood."""
    door, rp = p["door"], p["rp"]
    cb = sbox(*D.cells[m._cell]["bounds"]).buffer(1.5)
    ring = b["ring"]
    cx = sum(q[0] for q in ring) / len(ring)
    cy = sum(q[1] for q in ring) / len(ring)
    if p["kind"] == "path" and p.get("shoulder") and Point(p["shoulder"]).within(cb) and p["d"] <= 46:
        end = p["shoulder"]
    else:
        dx, dy = _unit(cx - rp.x, cy - rp.y)
        side = r.uniform(-3, 3)
        end = (door[0] + dx * r.uniform(14, 20) - dy * side, door[1] + dy * r.uniform(14, 20) + dx * side)
    mx, my = (door[0] + end[0]) / 2, (door[1] + end[1]) / 2
    dx, dy = _unit(end[0] - door[0], end[1] - door[1])
    off = r.uniform(-4, 4)
    ctrl = (mx - dy * off, my + dx * off)
    pts = _bezier(door, end, ctrl, 8 if lod == 0 else 4)
    keep = []
    for q in pts:
        if Point(q).within(cb):
            keep.append(q)
        else:
            break
    if len(keep) >= 2:
        m.ribbon("soil", keep, PATH_W, z=lambda xs, ys: ground(xs, ys) + Z_PATH)
    if lod == 0:
        fp = b.poly()
        oth = _others(m._cell, b["id"])
        obs = fp.buffer(0.3) if oth is None else fp.buffer(0.3).union(oth)
        if r.random() < 0.7:
            ddx, ddy = _unit(door[0] - cx, door[1] - cy)       # away from the house
            lat = r.uniform(-2.5, 2.5)
            bx = (door[0] + ddx * 3.4 - ddy * lat, door[1] + ddy * 3.4 + ddx * lat)
            bed = sbox(bx[0] - 1.9, bx[1] - 0.9, bx[0] + 1.9, bx[1] + 0.9)
            if (cb.covers(bed) and not bed.intersects(obs)
                    and LineString([door, (bx[0], bx[1])]).distance(obs) > 0.6):
                _bed(m, bx[0] - 1.9, bx[1] - 0.9, bx[0] + 1.9, bx[1] + 0.9, r, lod)
        if r.random() < 0.6:
            a = (door[0] + r.uniform(-4, 4), door[1] + r.uniform(-4, 4))
            bb = (a[0] + r.uniform(3.5, 5.5), a[1] + r.uniform(-1.5, 1.5))
            if (Point(a).within(cb) and Point(bb).within(cb)
                    and Point(a).distance(obs) > 0.7 and Point(bb).distance(obs) > 0.7):
                _clothesline(m, a, bb, r, lod)
        if r.random() < 0.55:
            xs = [q[0] for q in ring]
            ys = [q[1] for q in ring]
            corner = r.choice(((min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys))))
            cxx, cyy = sum(xs) / len(xs), sum(ys) / len(ys)
            dx3, dy3 = _unit(corner[0] - cxx, corner[1] - cyy)
            px3, py3 = corner[0] + dx3 * 0.95, corner[1] + dy3 * 0.95
            pt3 = Point(px3, py3)
            if cb.covers(pt3) and not obs.covers(pt3):
                _pile(m, px3, py3, abs(dy3) > abs(dx3), r)


def build(cell, m, lod):
    m._cell = cell
    for bid, p in _plan(cell).items():
        b = D.by_id[bid]
        r = rng(bid, "yard")
        try:
            if p["kind"] == "house?":
                _house_yard(m, b, p, r, lod)
            elif p["kind"] == "farm":
                _farm_yard(m, b, p, r, lod)
            elif p["kind"] == "spur":
                cls = _cls(cell)
                m.ribbon("soil", _bezier(p["shoulder"], p["door"],
                                         ((p["shoulder"][0] + p["door"][0]) / 2,
                                          (p["shoulder"][1] + p["door"][1]) / 2), 6),
                         1.8, z=lambda xs, ys: ground(xs, ys) + Z_PATH)
            else:
                _deep(m, b, p, r, lod)
        except Exception as e:
            m.notes.append(f"{bid}: {type(e).__name__}: {e}")
def _place_ok(cell):
    """True where a prop may stand: clear of traffic lanes and building footprints."""
    cb = sbox(*D.cells[cell]["bounds"]).buffer(40)
    lanes = []
    for r in RO.drivable():
        if r["bridge"] or r["tunnel"]:
            continue
        g = RO.line(r)
        if g.intersects(cb):
            lanes.append((g, (r["width"] or 5) / 2 - 0.1))
    bl = [b.poly().buffer(-0.3) for b in D.buildings if b.poly().intersects(cb)]

    def ok(x, y, extra=0.5):
        pt = Point(x, y)
        for g, hw in lanes:
            if pt.distance(g) < hw + extra:
                return False
        for g in bl:
            if g.covers(pt):
                return False
        return True

    return ok


def _place_z(cell):
    cls = _cls(cell)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(cls(x, y), 0.0)

    return z
def place(cell):
    """Deeper into the village edge: bins by the two gates, a container by the
    little utility shed, a picnic spot by the house down in the trees."""
    plan = _plan(cell)
    ok = _place_ok(cell)
    z = _place_z(cell)
    for bid in sorted(plan):
        q = plan[bid]
        if q["kind"] not in ("farm", "house?"):
            continue
        r = rng(bid, "props")
        gate, door = q["gate"], q["door"]
        if r.random() < 0.7:
            away = _unit(gate[0] - door[0], gate[1] - door[1])
            u = _gate_dir(q["poly"], gate)
            for s in (1, -1):
                x = gate[0] + u[0] * 2.7 * s - away[0] * 0.3
                y = gate[1] + u[1] * 2.7 * s - away[1] * 0.3
                if ok(x, y):
                    yield "furniture/bin_steel", x, y, z(x, y), \
                        math.degrees(math.atan2(u[1], u[0])), 1.0
                    break
    q = plan.get("m1448920940")
    if q is not None:
        r = rng("m1448920940", "props")
        away = _unit(q["door"][0] - q["rp"].x, q["door"][1] - q["rp"].y)
        x = q["door"][0] + away[0] * 3.2
        y = q["door"][1] + away[1] * 3.2
        if ok(x, y, 0.8):
            yield "furniture/container", x, y, z(x, y), r.uniform(0, 180), 1.0
    q = plan.get("m1452720956")
    if q is not None:
        r = rng("m1452720956", "picnic")
        c = D.by_id["m1452720956"].poly().centroid
        door = q["door"]
        away = _unit(door[0] - c.x, door[1] - c.y)
        x = door[0] + away[0] * 3.4
        y = door[1] + away[1] * 3.4
        if ok(x, y):
            yield "furniture/picnic_table", x, y, z(x, y), r.uniform(0, 180), 1.0
            bx, by = x - away[1] * 1.9, y + away[0] * 1.9
            if ok(bx, by):
                yield "furniture/bench", bx, by, z(bx, by), r.uniform(0, 360), 1.0
