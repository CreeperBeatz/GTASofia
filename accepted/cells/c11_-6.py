"""c11_-6: village fringe on Vasil Stefanov and Borislav Ibrishimov — front gardens with low
fences and hedges, worn gravel paths gate-to-door, clothes lines, two villa-estate
construction plots with profiblock fences, and the bus stop on Vasil Stefanov."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, box as SBox
from ks import D, ground, rng, surfaces
from ks import kit
from ks import roads as R

# ---------------------------------------------------------------- palette (muted, village)
WOOD = ["#7b6b52", "#6d5e49", "#7f7260", "#756755"]     # weathered grey-brown boards, not playground orange
WIRE = "#7e8286"
CONC_PANEL = ["#a9a69c", "#9d9a90", "#b2aea2"]
CONC = "#aaa69c"
CLOTH = ["#d8d5cc", "#b8c4d0", "#c9a2a2", "#a8b8a0", "#d0c4a8", "#8fa3b8"]
PATH_TINT = "#c6bfae"

ROAD_KINDS = ("residential", "service", "unclassified", "living_street", "tertiary")


def _cell_box(cell, pad=1.2):
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    return SBox(x0 + pad, y0 + pad, x1 - pad, y1 - pad)


def _near_roads(cell):
    bx = SBox(*D.cells[cell]["bounds"]).buffer(60)
    out = []
    for r in D.roads:
        if r.get("tunnel") or r.get("kind") not in ROAD_KINDS or len(r.get("pts", [])) < 2:
            continue
        l = LineString(np.asarray(r["pts"])[:, :2])
        if l.intersects(bx):
            out.append((l, float(r.get("width") or 6.0)))
    return out


def _buildings_near(cell):
    bx = SBox(*D.cells[cell]["bounds"]).buffer(25)
    out = []
    for b in D.buildings:
        try:
            p = b.poly()
        except Exception:
            continue
        if p.intersects(bx):
            out.append(p)
    return shapely.union_all(out) if out else shapely.Polygon()


def _strip(m, mat, pts, w, dz, color=None):
    """Worn path: a quad strip laid on the terrain."""
    P = np.asarray(pts, float)
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        d = b - a
        L = float(np.hypot(*d))
        if L < .05:
            continue
        n = np.array([-d[1], d[0]]) / L * (w / 2)
        a, b = a - d * .06, b + d * .06
        m.quad(mat, (*(a - n), ground(*(a - n)) + dz), (*(b - n), ground(*(b - n)) + dz),
               (*(b + n), ground(*(b + n)) + dz), (*(a + n), ground(*(a + n)) + dz), color)


def _fence(m, runs, kind, r):
    """runs: list of polylines (Nx2). kind: wood | wire."""
    for P in runs:
        P = np.asarray(P, float)
        step = np.r_[0, np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))]
        total = step[-1]
        if total < 1.5:
            continue
        us = np.arange(0, total, 2.2)
        if total - us[-1] > 1.0:
            us = np.r_[us, total]
        px = np.stack([np.interp(us, step, P[:, 0]), np.interp(us, step, P[:, 1])], 1)
        ang = math.degrees(math.atan2(P[-1, 1] - P[0, 1], P[-1, 0] - P[0, 0]))
        if kind == "wood":
            col = r.choice(WOOD)
            h = 1.15
            for x, y in px:
                gz = ground(x, y)
                m.box("wood", (x, y, gz + h / 2), (.07, .07, h), ang, col)
            for i in range(len(px) - 1):
                (x0, y0), (x1, y1) = px[i], px[i + 1]
                L = math.hypot(x1 - x0, y1 - y0)
                a = math.degrees(math.atan2(y1 - y0, x1 - x0))
                for zz in (.48, .92):
                    m.box("wood", ((x0 + x1) / 2, (y0 + y1) / 2, ground(x0, y0) + zz), (L, .03, .09), a, col)
        else:
            h = 1.2
            for x, y in px:
                m.box("metal", (x, y, ground(x, y) + h / 2), (.05, .05, h), 0, WIRE)
            for i in range(len(px) - 1):
                (x0, y0), (x1, y1) = px[i], px[i + 1]
                L = math.hypot(x1 - x0, y1 - y0)
                a = math.degrees(math.atan2(y1 - y0, x1 - x0))
                for zz in (.45, .8, 1.12):
                    m.box("metal", ((x0 + x1) / 2, (y0 + y1) / 2, ground(x0, y0) + zz), (L, .012, .012), a, WIRE)


def _hedge(m, runs, r):
    for P in runs:
        z = [ground(x, y) for x, y in P]
        kit.hedge(m, P, z, 1.2, 0, r, half=.35)


def _runs(line_samples, cb, hs, gate=None):
    """split sampled polyline into valid runs (out of lanes, out of buildings, in cell);
    gate=(point, radius) cuts a gap."""
    ok = []
    for x, y in line_samples:
        if not cb.contains(Point(x, y)):
            ok.append(False); continue
        if R.in_lane(x, y, .4):
            ok.append(False); continue
        if hs.contains(Point(x, y)):
            ok.append(False); continue
        if gate and math.hypot(x - gate[0][0], y - gate[0][1]) < gate[1]:
            ok.append(False); continue
        ok.append(True)
    P = np.asarray(line_samples, float)
    out, cur = [], []
    for p, o in zip(P, ok):
        if o:
            cur.append(p)
        else:
            if len(cur) > 4:
                out.append(np.array(cur))
            cur = []
    if len(cur) > 4:
        out.append(np.array(cur))
    return out


def _clothesline(m, p1, p2, r):
    h = 1.7
    z1, z2 = ground(*p1), ground(*p2)
    for (x, y), z in ((p1, z1), (p2, z2)):
        m.box("wood", (x, y, z + h / 2), (.07, .07, h), 0, r.choice(WOOD))
    a = np.array([p1[0], p1[1], z1 + h]); b = np.array([p2[0], p2[1], z2 + h])
    mid = (a + b) / 2; mid[2] -= .12
    for seg in ((a, mid), (mid, b)):
        u, v = seg
        d = v - u; L = float(np.hypot(d[0], d[1]))
        ang = math.degrees(math.atan2(d[1], d[0]))
        m.box("metal", ((u[0] + v[0]) / 2, (u[1] + v[1]) / 2, (u[2] + v[2]) / 2), (L, .012, .012), ang, "#8a8a86")
    for i in range(r.randint(2, 4)):
        t = .2 + .6 * r.random()
        p = a + (b - a) * t
        w = r.uniform(.5, .8); hgt = r.uniform(.6, .9)
        m.quad("fabric", (p[0] - w / 2, p[1], p[2]), (p[0] + w / 2, p[1], p[2]),
               (p[0] + w / 2, p[1], p[2] - hgt), (p[0] - w / 2, p[1], p[2] - hgt),
               color=r.choice(CLOTH))


def _front_yards(cell, m, roads, hs, cb):
    """front garden per house near a road: fence/hedge + gate + worn path + clothes line."""
    made = []
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("house", "detached", "semidetached_house", "yes") or (b.get("levels") or 1) > 3:
            continue
        c = Point(b["centre"])
        r = rng(b["id"], "yard")
        l, w = min(roads, key=lambda t: t[0].distance(c))
        if l.distance(c) > 42:
            continue
        p0 = l.interpolate(l.project(c))
        nrm = np.array(c.coords[0]) - np.array(p0.coords[0])
        dn = float(np.hypot(*nrm))
        if dn < 1:
            continue
        nrm = nrm / dn
        t = np.array([-nrm[1], nrm[0]])
        off = w / 2 + 2.0 + r.uniform(0, 1.5)
        pf = np.array(p0.coords[0]) + nrm * off
        ring = np.asarray(b["ring"])[:, :2]
        u = (ring - pf) @ t
        half = max(abs(u.min()), abs(u.max())) + r.uniform(1.0, 2.5)
        kind = r.choice(["wood", "wood", "wire", "hedge", "none"]) if r.random() < .85 else "none"
        ug = float((np.array(c.coords[0]) - pf) @ t)
        a = pf + t * (ug - half); bq = pf + t * (ug + half)
        smp = [a + (bq - a) * s for s in np.linspace(0, 1, max(8, int(2 * half / .5)))]
        runs = _runs(smp, cb, hs, gate=(pf + t * ug, 1.5))
        if kind in ("wood", "wire"):
            _fence(m, runs, kind, r)
        elif kind == "hedge":
            _hedge(m, runs, r)
        made.append((b, pf, t, ug, kind))
        # worn path gate -> door
        if r.random() < .85 and runs:
            g = pf + t * ug
            door = np.array(c.coords[0])
            line = LineString([g, door])
            hit = line.intersection(shapely.Polygon(b["ring"]).buffer(.7))
            end = np.array(hit.coords[0]) if hit is not None and not hit.is_empty else door
            n = max(2, int(line.length / .8))
            pts = [np.array(g) + (end - np.array(g)) * s for s in np.linspace(0, 1, n)]
            _strip(m, "gravel", pts, 1.15, .11, PATH_TINT)
        # clothes line in the front yard
        if kind != "none" and r.random() < .35:
            side = r.choice((-1, 1))
            p1 = pf + t * (ug + side * r.uniform(2.5, 4.5)) - nrm * r.uniform(.5, 2.0)
            p2 = pf + t * (ug + side * r.uniform(2.5, 4.5)) + nrm * r.uniform(2.5, 4.5)
            if not (R.in_lane(*p1, .5) or R.in_lane(*p2, .5) or hs.contains(Point(*p1)) or hs.contains(Point(*p2))) \
                    and cb.contains(Point(*p1)) and cb.contains(Point(*p2)):
                _clothesline(m, p1, p2, r)
    return made


def _construction(cell, m, roads, hs, cb, r):
    """villa-estate site: profiblock fence with a gate, foundation slab, gravel heap."""
    zones = []
    for a in D.in_cell("areas", cell):
        if a.get("kind") == "landuse=construction":
            zones.append(np.asarray(a["ring"])[:, :2])
    for ring in zones:
        ring = shapely.Polygon(ring).intersection(cb).exterior.coords
        R2 = np.asarray(ring)[:, :2]
        if len(R2) < 4:
            continue
        smp = []
        for i in range(len(R2) - 1):
            a, b = R2[i], R2[i + 1]
            n = max(2, int(np.hypot(*(b - a)) / .5))
            smp += [a + (b - a) * s for s in np.linspace(0, 1, n, endpoint=False)]
        # gate: nearest point of the zone to a road
        c = Point(R2.mean(0))
        l, w = min(roads, key=lambda t: t[0].distance(c))
        gp = l.interpolate(l.project(c))
        gate = (np.array(gp.coords[0]), 3.0)
        runs = _runs(smp, cb, hs, gate=gate)
        for P in runs:
            step = np.r_[0, np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))]
            n = max(1, int(step[-1] / 1.3))
            us = np.linspace(0, step[-1], n + 1)
            for i in range(n):
                u0, u1 = us[i], us[i + 1]
                x0, y0 = np.interp(u0, step, P[:, 0]), np.interp(u0, step, P[:, 1])
                x1, y1 = np.interp(u1, step, P[:, 0]), np.interp(u1, step, P[:, 1])
                L = math.hypot(x1 - x0, y1 - y0)
                if L < .3:
                    continue
                ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
                # short overlapping panels, sunk a bit: follows the hill without floating gaps
                m.box("concrete", ((x0 + x1) / 2, (y0 + y1) / 2, ground(x0, y0) + 1.0), (L * 1.12, .09, 2.3), ang, r.choice(CONC_PANEL))
        # a foundation slab and a gravel heap inside
        cx, cy = R2.mean(0)
        if hs.contains(Point(cx, cy)):
            continue
        ang = r.uniform(0, 180)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        sx, sy = r.uniform(9, 14), r.uniform(6, 10)
        slab = [(cx + u * ca - v * sa, cy + u * sa + v * ca) for u, v in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
        if all(cb.contains(Point(*p)) and not hs.contains(Point(*p)) for p in slab):
            m.polygon("concrete", slab, z=lambda xs, ys: ground(xs, ys) + .25, color="#b3aea4")
            gx, gy = cx + r.uniform(-12, 12), cy + r.uniform(-12, 12)
            if cb.contains(Point(gx, gy)) and not hs.contains(Point(gx, gy)) and not R.in_lane(gx, gy, 1):
                rad = r.uniform(2.5, 4.0)
                cir = [(gx + rad * math.cos(a), gy + rad * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
                m.polygon("gravel", cir, z=lambda xs, ys, gx=gx, gy=gy, rad=rad: ground(xs, ys) + .05 + .8 * np.clip(1 - np.hypot(xs - gx, ys - gy) / rad, 0, 1), color="#b7b1a2")


def build(cell, m, lod):
    if lod > 0:
        return
    roads = _near_roads(cell)
    hs = _buildings_near(cell)
    cb = _cell_box(cell)
    r = rng(cell, "details")
    _front_yards(cell, m, roads, hs, cb)
    _construction(cell, m, roads, hs, cb, r)


def place(cell):
    """a few garden trees and the bus-stop bench on Vasil Stefanov."""
    roads = _near_roads(cell)
    cb = _cell_box(cell, .5)
    hs = _buildings_near(cell)
    for b in D.in_cell("buildings", cell):
        if b.get("levels", 1) > 2 or b.get("kind") not in ("house", "detached", "semidetached_house"):
            continue
        c = Point(b["centre"])
        r = rng(b["id"], "garden")
        l, w = min(roads, key=lambda t: t[0].distance(c))
        if l.distance(c) > 42 or r.random() >= .65:
            continue
        p0 = np.array(l.interpolate(l.project(c)).coords[0])
        nrm = np.array(c.coords[0]) - p0
        dn = float(np.hypot(*nrm))
        if dn < 1:
            continue
        nrm /= dn
        t = np.array([-nrm[1], nrm[0]])
        ring = np.asarray(b["ring"])[:, :2]
        half = float(np.abs((ring - c.coords[0]) @ t).max())
        side = r.choice((-1, 1))
        x, y = np.array(c.coords[0]) + t * side * (half + r.uniform(2.5, 5.5)) - nrm * r.uniform(0, 4)
        if cb.contains(Point(x, y)) and not hs.contains(Point(x, y)) and not R.in_lane(x, y, 1.2):
            yield "trees/fruit", x, y, ground(x, y) + .06, r.uniform(0, 360), r.uniform(.75, 1.05)
    stop = next((p for p in D.points.get("bus_stop", []) if p["cell"] == cell), None)
    if stop:
        x, y = stop["x"], stop["y"]
        l, w = min(roads, key=lambda t: t[0].distance(Point(x, y)))
        rp = np.array(l.interpolate(l.project(Point(x, y))).coords[0])
        d = np.array([x, y]) - rp
        dn = float(np.hypot(*d)) or 1
        d /= dn
        bx, by = np.array([x, y]) + d * 3.5 + np.array([-d[1], d[0]]) * 1.2     # along the stop, towards the houses
        if cb.contains(Point(bx, by)) and not R.in_lane(bx, by, .5) and not hs.contains(Point(bx, by)):
            rot = math.degrees(math.atan2(rp[1] - by, rp[0] - bx)) + 90
            yield "furniture/bench", bx, by, ground(bx, by) + .13, rot, 1.0
            yield "furniture/bin_steel", bx + 1.2, by - .4, ground(bx + 1.2, by - .4) + .13, 0, 1.0