"""Cell c-1_-9 (Boyana northwest, hills of Sevastokrator Kaloyan / Orescharska / Baikal / 788-ma).

A self-built villa quarter on a steep slope: 1-3 floor houses with tile and metal roofs,
narrow 1960s row houses, small apartment blocks, garage co-ops and sheds at the bottom of
the plots, a fenced construction plot by Baikal. The generic modules draw the buildings and
the streets; this file fills what they leave empty:

  - worn gravel drives from the street to the garages and sheds, worn dirt footpaths to the
    front doors, kept off the pavement, the lanes and the walls;
  - low wire garden fences along the road side of the plots, with a gate gap where the
    drive or the footpath comes through;
  - clothes lines in the backyards (posts, sagging wires, a few cloths);
  - the construction plot gets a sheet-metal site fence with a gate, and two gravel heaps;
  - a bench at each of the two bus stops on Baikal, and one at the Kaloyan bend.

Nothing stands in a traffic lane (roads.in_lane / push_out), nothing crosses a wall or the
cell border, all heights come from ground().
"""
import math
import re
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-1_-9"
CLOTH = ["#d8d4c6", "#93a7b8", "#b0564a", "#c9c2b2", "#7d8a99", "#cfc0a2"]
SHEET = ["#85898b", "#7b8085", "#8a8e90", "#6d7a86", "#85898b", "#767b7d"]
UT = ("garage", "garages", "shed", "industrial", "warehouse", "carport")


def _cell_xy(cell):
    m = re.fullmatch(r"c(-?\d+)_(-?\d+)", cell)
    return int(m[1]), int(m[2])


def _neighbours(cell):
    c, r = _cell_xy(cell)
    return [f"c{c + dx}_{r + dy}" for dx in (-1, 0, 1) for dy in (-1, 0, 1)]


def _roadlines(cell):
    """(LineString, width, road id) of every drivable way that touches this cell, incl. neighbours."""
    out, seen = [], set()
    box = cell_box(cell).buffer(40)
    for cc in _neighbours(cell):
        for r in D.in_cell("roads", cc):
            if r["id"] in seen: continue
            seen.add(r["id"])
            if r["kind"] in ("footway", "steps", "cycleway", "rail_tram", "rail_subway", "construction"): continue
            pts = [tuple(p[:2]) for p in r["pts"]]
            if len(pts) < 2: continue
            ln = LineString(pts)
            if not ln.intersects(box): continue
            out.append((ln, float(r.get("width") or 5.0), r["id"]))
    return out


def _build_drives(m, cell, sf, lines, bpolys, r):
    """Worn gravel drives to the garages and worn dirt footpaths to the front doors."""
    box = cell_box(cell).buffer(-.5)
    lane = unary_union([ln.buffer(w / 2 + .4, cap_style=2) for ln, w, _ in lines])
    bu = unary_union(list(bpolys.values()))
    drives = {}
    for b in D.in_cell("buildings", cell):
        poly = bpolys[b.id]
        if b.kind in UT: wide, mat, want = 2.6, "gravel", 1.0
        else:            wide, mat, want = 1.4, "soil", .55
        cen = Point(b.centre[0], b.centre[1])
        best = None
        for ln, w, rid in lines:
            d = ln.distance(cen)
            if d < 55 and (best is None or d < best[0]): best = (d, ln, w)
        if best is None or r.random() > want: continue
        d, ln, w = best
        q0 = ln.interpolate(ln.project(cen))
        tgt = None
        for e in (b.entrances or []):                                   # aim at a mapped door
            R0, R1 = b.ring[e["edge"]], b.ring[(e["edge"] + 1) % len(b.ring)]
            dd = math.hypot(R1[0] - R0[0], R1[1] - R0[1]) or 1
            u = min(max(e["at"], .3), dd - .3) / dd
            tgt = (R0[0] + (R1[0] - R0[0]) * u, R0[1] + (R1[1] - R0[1]) * u)
        if tgt is None:
            e = min(b.edges or [], key=lambda e: e.get("road_dist") or 99)
            R0, R1 = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            tgt = ((R0[0] + R1[0]) / 2, (R0[1] + R1[1]) / 2)
        v = np.array([tgt[0] - q0.x, tgt[1] - q0.y]); L = float(np.hypot(*v))
        if L < 1.0 or L > 42: continue
        v = v / L
        # start just outside the traffic lane, off the pavement too
        pav = sf.get("pavement")
        start = None
        for t in np.arange(w / 2, w / 2 + 9, .25):
            p = (q0.x + v[0] * t, q0.y + v[1] * t)
            if lane.contains(Point(p)) or (pav is not None and pav.contains(Point(p))): continue
            start = p; break
        if start is None: continue
        start = Point(*start)
        end = poly.exterior.interpolate(poly.exterior.project(start))
        mid = ((start.x + end.x) / 2 - v[1] * r.uniform(-.9, .9), (start.y + end.y) / 2 + v[0] * r.uniform(-.9, .9))
        g = LineString([(start.x, start.y), mid, (end.x, end.y)]).buffer(wide / 2, cap_style=2, join_style=2)
        g = g.difference(bu.buffer(.2)).difference(lane.buffer(.2)).intersection(box)
        if g.is_empty or g.area < .6: continue
        m.drape(mat, g, .09, 2.0)                                        # above the 6 cm yard surface
        drives[b.id] = start
    return drives


def _garden_fences(m, cell, drives, guard, r):
    """Low wire fence along the road side of a few plots; gate gap where the drive arrives."""
    for b in D.in_cell("buildings", cell):
        if b.kind in UT or r.random() < .55: continue
        E = [e for e in (b.edges or []) if e.get("road") and (e.get("road_dist") or 99) < 22 and e["len"] > 5.5]
        if not E: continue
        e = min(E, key=lambda e: e.get("road_dist") or 99)
        R0, R1 = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        dd = math.hypot(R1[0] - R0[0], R1[1] - R0[1])
        n = ((R1[1] - R0[1]) / dd, -(R1[0] - R0[0]) / dd)               # outward, ring is ccw
        off = min(max((e.get("road_dist") or 8) * .55, 1.6), 4.5)
        fl = LineString([(R0[0] + n[0] * off, R0[1] + n[1] * off), (R1[0] + n[0] * off, R1[1] + n[1] * off)])
        Ln = fl.length
        npost = max(3, int(round(Ln / 2.0)))
        st = drives.get(b.id)
        gu = fl.project(Point(st.x, st.y)) / Ln if st is not None else None
        pts = []
        for i in range(npost):
            u = i / (npost - 1)
            if gu is not None and abs(u - gu) * Ln < 1.5: continue      # gate gap
            p = fl.interpolate(u * Ln)
            if not guard(p.x, p.y): continue
            pts.append((p.x, p.y, ground(p.x, p.y)))
        if len(pts) < 2: continue
        for (x, y, z) in pts:
            m.tube("metal", [[x, y, z], [x, y, z + 1.1]], .032, 5, color="#63666a")
        for i in range(len(pts) - 1):
            for h in (.35, .7, 1.05):
                m.tube("metal", [[pts[i][0], pts[i][1], pts[i][2] + h], [pts[i + 1][0], pts[i + 1][1], pts[i + 1][2] + h]], .018, 4, color="#84878a")


def _clothes_lines(m, cell, guard, r):
    """Backyard clothes line: three posts, two sagging wires, a few cloths."""
    for b in D.in_cell("buildings", cell):
        if b.kind in UT or r.random() < .8: continue
        E = [e for e in (b.edges or []) if e["len"] > 7]
        if not E: continue
        e = max(E, key=lambda e: e.get("road_dist") or 0)               # side turned away from the street
        R0, R1 = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        dd = math.hypot(R1[0] - R0[0], R1[1] - R0[1]); u = ((R1[0] - R0[0]) / dd, (R1[1] - R0[1]) / dd)
        n = (u[1], -u[0])
        a = (R0[0] + u[0] * 1.2 + n[0] * 2.6, R0[1] + u[1] * 1.2 + n[1] * 2.6)
        bb = (R1[0] - u[0] * 1.2 + n[0] * 2.6, R1[1] - u[1] * 1.2 + n[1] * 2.6)
        if math.hypot(bb[0] - a[0], bb[1] - a[1]) < 6: continue
        if not (guard(*a) and guard(*bb)): continue
        pm = ((a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2)
        za, zm, zb = ground(*a), ground(*pm), ground(*bb)
        for (x, y, z) in ((a[0], a[1], za), (pm[0], pm[1], zm), (bb[0], bb[1], zb)):
            m.tube("wood", [[x, y, z], [x, y, z + 2.0]], .035, 5, color="#8a7a68")
        for h, sag in ((1.85, .16), (1.5, .12)):
            for (p0, z0, p1, z1) in ((a, za, pm, zm), (pm, zm, bb, zb)):
                mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                m.tube("metal", [[p0[0], p0[1], z0 + h], [mx, my, (z0 + z1) / 2 - sag + h], [p1[0], p1[1], z1 + h]], .006, 3, color="#9a9c9e")
            if h > 1.6: continue
            for k in range(r.randrange(3)):                             # cloths on the lower wire
                t = r.uniform(.15, .85)
                cx, cy = a[0] + (bb[0] - a[0]) * t, a[1] + (bb[1] - a[1]) * t
                if not guard(cx, cy): continue
                top = ground(cx, cy) + h - sag * math.sin(math.pi * t)
                ww, hh = r.uniform(.6, 1.0), r.uniform(.8, 1.15)
                m.quad("fabric", [cx - u[0] * ww / 2, cy - u[1] * ww / 2, top], [cx + u[0] * ww / 2, cy + u[1] * ww / 2, top],
                       [cx + u[0] * ww / 2, cy + u[1] * ww / 2, top - hh], [cx - u[0] * ww / 2, cy - u[1] * ww / 2, top - hh],
                       color=r.choice(CLOTH))


def _site_fence(m, cell, lines, guard, r):
    """Sheet-metal fence around the construction plot, gate on the street side, gravel heaps inside."""
    for a in D.in_cell("areas", cell):
        if "construction" not in (a.get("kind") or ""): continue
        ring = a["ring"]
        s = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
        if s < 0: ring = ring[::-1]
        poly = Polygon(ring)
        ln = LineString([tuple(p) for p in ring] + [tuple(ring[0])])
        L = ln.length
        cen = Point(poly.centroid)
        gate_u, best = .5, None
        for ln2, w, rid in lines:                                        # gate facing the nearest street
            q = ln2.interpolate(ln2.project(cen))
            d = poly.boundary.distance(q)
            if best is None or d < best[0]: best = (d, ln.project(q))
        if best: gate_u = min(max(best[1] / L, .08), .92)
        gate_w = 3.2
        posts = []
        n = max(6, int(round(L / 3.0)))
        for i in range(n + 1):
            u = i / n
            if abs(u - gate_u) < gate_w / L / 2: continue
            p = ln.interpolate(u * L)
            if guard(p.x, p.y): posts.append((p.x, p.y, ground(p.x, p.y)))
        if len(posts) < 2: continue
        m.tube("metal_dark", [[posts[0][0], posts[0][1], posts[0][2]], [posts[0][0], posts[0][1], posts[0][2] + 2.05]], .045, 5, color="#5d6165")
        for i in range(len(posts) - 1):
            (x0, y0, z0), (x1, y1, z1) = posts[i], posts[i + 1]
            if math.hypot(x1 - x0, y1 - y0) > 4.2: continue              # the gate gap
            m.tube("metal_dark", [[x0, y0, z0], [x0, y0, z0 + 2.05]], .045, 5, color="#5d6165")
            m.quad("metal", [x0, y0, z0 + .12], [x1, y1, z1 + .12], [x1, y1, z1 + 2.0], [x0, y0, z0 + 2.0], color=r.choice(SHEET))
            m.tube("metal_dark", [[x0, y0, z0 + 2.05], [x1, y1, z1 + 2.05]], .03, 4, color="#5d6165")
        c0 = poly.representative_point()
        for dx, dy, rr, hh in ((6, -6, 2.4, 1.1), (-8, 4, 1.8, .8)):
            x, y = c0.x + dx, c0.y + dy
            if not poly.contains(Point(x, y)) or not guard(x, y): continue
            m.revolve("gravel", [(0, 0), (rr, 0), (rr * .35, hh), (0, hh * 1.05)], (x, y, ground(x, y)), 10, color="#a89a83")


def build(cell, m, lod):
    if lod > 0: return                                                  # far away: the streets say enough
    sf = surfaces(cell)
    lines = _roadlines(cell)
    r = rng(cell, "details")
    bpolys = {b.id: Polygon(b.ring) for b in D.in_cell("buildings", cell)}
    box = cell_box(cell).buffer(-.5)
    bu = unary_union(list(bpolys.values()))

    def guard(x, y):
        p = Point(x, y)
        return box.contains(p) and not R.in_lane(x, y, .3) and not bu.buffer(.25).contains(p)

    drives = _build_drives(m, cell, sf, lines, bpolys, r)
    _garden_fences(m, cell, drives, guard, r)
    _clothes_lines(m, cell, guard, r)
    _site_fence(m, cell, lines, guard, r)


def _z(cell, x, y):
    sf = surfaces(cell)
    for cls in ("pavement", "path_paved"):
        g = sf.get(cls)
        if g is not None and g.contains(Point(x, y)): return ground(x, y) + .13
    return ground(x, y) + .06


def place(cell):
    """Benches at the two bus stops on Baikal and under the chestnut at the Kaloyan bend.

    A bench stands only on pavement, clear of lanes, walls and the cell border, and its +x
    (the seat front) points at the road, like the shared furniture module does.
    """
    r = rng(cell, "place")
    box = cell_box(cell)
    sf = surfaces(cell)
    pave = None
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None: pave = g if pave is None else pave.union(g)
    lines = _roadlines(cell)

    def spot(x, y):
        """A pavement spot clear of the lanes, the walls and the cell border, or None."""
        q = R.push_out(x, y, .5)
        if q is not None: x, y = q
        if not box.contains(Point(x, y)) or R.in_lane(x, y, .4): return None
        if pave is None or not pave.contains(Point(x, y)): return None
        return x, y

    def face_road(x, y):
        best, bd = None, 1e18
        for ln, w, rid in lines:
            q = ln.interpolate(ln.project(Point(x, y)))
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd: bd, best = d, q
        return math.degrees(math.atan2(best.y - y, best.x - x)) if best is not None else 0.0

    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        t = math.radians(p.get("road_dir") or 0)
        n = (-math.sin(t), math.cos(t))                                # across the street
        for d in (2.2, 2.9, 3.6):
            hit = None
            for s in (1, -1):
                got = spot(x + n[0] * s * d, y + n[1] * s * d)
                if got is not None: hit = got; break
            if hit is not None:
                bx, by = hit
                yield "furniture/bench_iron", bx, by, _z(cell, bx, by), face_road(bx, by) + r.uniform(-6, 6), 1.0
                break
    for p in D.points.get("tree", []):
        if p.get("cell") != cell: continue
        x, y = p["x"], p["y"]
        if not (-1860 < x < -1840 and -3310 < y < -3295): continue      # the chestnut at the Kaloyan bend
        for dx, dy in ((2.0, -1.2), (-2.0, 1.2), (1.2, 2.0), (-1.2, -2.0), (2.6, .4), (-2.6, -.4)):
            got = spot(x + dx, y + dy)
            if got is not None:
                bx, by = got
                yield "furniture/bench_iron", bx, by, _z(cell, bx, by), face_road(bx, by) + r.uniform(-8, 8), 1.0
                break