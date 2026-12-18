"""c-20_17 — Suhodol centre: village streets and courtyards.

What is here: 1-3 floor houses of the 1930s-1990s along three lanes
(Дъб, Кирил Христов, Прохладен кът) around a four-way junction at (-5725, 1921),
garage and shed co-ops on the west side, two big shared front yards (1062 m2
north of Кирил Христов, 435 m2 in the north cluster) and an open grass meadow
south of Прохладен кът with the culverted Суходолска река at the NW corner.

This file fills what the generic modules leave empty:
  - worn earth paths from every front door to the lane it faces,
  - paths woven through the two big shared yards (door to door),
  - gravel aprons in front of the garages and sheds that face a lane,
  - two clothes lines and a small sandbox in the north yard,
  - faint worn shortcuts across the meadow (and one joining them),
  - benches under trees, waste bins and a container group as props.
Nothing is placed in a traffic lane; heights always come from ground(x, y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces
from ks.classify import arch as _arch

CELL = "c-20_17"
DZ = 0.085                  # worn earth above the terrain (grass lies at .06, kerb pavement .13)
PATH_W = (0.95, 1.35)       # width of a worn path, m
STEP = 1.3                  # resample step of a path polyline, m
JITTER = 1.1                # sideways wander of a path midpoint, m
APRON_D = 3.4               # depth of a garage / shed apron, m

# meadow shortcuts, worn by feet: [roadside, ...wandering points..., cell edge]
MEADOW = [
    [(-5746, 1856), (-5745.5, 1838), (-5744, 1822), (-5746, 1808), (-5748, 1800)],
    [(-5716, 1882), (-5708, 1862), (-5701, 1840), (-5698, 1818), (-5696, 1800)],
    [(-5744, 1822), (-5732, 1816), (-5718, 1815), (-5706, 1818), (-5698, 1818)],
]
# clothes lines [pole a, pole b] in the north yard and the big front yard
LINES = [[(-5715.0, 1984.0), (-5709.5, 1982.5)], [(-5671.5, 1941.5), (-5665.5, 1943.5)]]
SANDBOX = (-5710.5, 1979.0)


def _door(b):
    """(point, outward unit normal, road_dist, edge direction) of the front door / main edge."""
    ring = b.ring
    ed = b.get("entrances") or []
    e = None
    if ed:
        cand = [q for q in b["edges"] if q["i"] == ed[0]["edge"]]
        e = cand[0] if cand else b.main_edge()
    else:
        e = b.main_edge()
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    L = e["len"] or 1e-9
    t = min(1.0, (ed[0]["at"] if ed else L / 2) / L)
    pt = np.array([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t])
    d = np.array([q[0] - p[0], q[1] - p[1]]) / L
    n = np.array(e.get("normal") or (0.0, 0.0), float)
    if np.hypot(*n) < 1e-6:
        n = np.array([d[1], -d[0]])
    return pt, n / np.hypot(*n), e.get("road_dist"), d


def _resample(pts, step=STEP):
    out = [tuple(np.asarray(pts[0], float)[:2])]
    for a, b in zip([np.asarray(p, float) for p in pts[:-1]], [np.asarray(p, float) for p in pts[1:]]):
        k = max(1, int(math.ceil(math.hypot(*(b - a)) / step)))
        for j in range(1, k + 1):
            out.append(tuple((a + (b - a) * (j / k))[:2]))
    return out


def _runs(line, avoid):
    """Sub-polylines of `line` that stay outside the shapely geometry `avoid`."""
    if avoid is None or avoid.is_empty:
        return [line] if line.length > 0.8 else []
    n = max(2, int(line.length / 0.5))
    pts = [line.interpolate(t / n, normalized=True) for t in range(n + 1)]
    runs, cur = [], []
    for p in pts:
        if avoid.distance(Point(p.x, p.y)) < 0.15:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
        else:
            cur.append((p.x, p.y))
    if len(cur) > 1:
        runs.append(cur)
    return [LineString(r) for r in runs if LineString(r).length > 0.8]


def _path(m, pts, w):
    """One worn earth path: resampled, kept off the carriageway, draped 8 cm above ground."""
    for run in _runs(LineString(_resample(pts)), m._carriageway):
        m.ribbon("soil", [tuple(p) for p in run.coords], w, lambda x, y: ground(x, y) + DZ)


def _clothesline(m, a, b):
    za, zb = ground(*a), ground(*b)
    for p in (a, b):
        m.box("wood", (p[0], p[1], ground(*p) + 0.85), (0.09, 0.09, 1.7), 0, "#8b765e")
    for h, sag in ((1.62, 0.22), (1.34, 0.26)):
        pts = []
        for t in np.linspace(0, 1, 7):
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                        za + (zb - za) * t + h - sag * math.sin(math.pi * t)))
        m.tube("rail", pts, 0.006, 4, "#8f9294")


def _sandbox(m, c):
    z = ground(*c)
    s, t, h = 2.2, 0.12, 0.35
    for dx, dy, sx, sy in ((0, s / 2 - t / 2, s, t), (0, -s / 2 + t / 2, s, t),
                           (s / 2 - t / 2, 0, t, s - 2 * t), (-s / 2 + t / 2, 0, t, s - 2 * t)):
        m.box("wood", (c[0] + dx, c[1] + dy, z + h / 2), (sx, sy, h), 0, "#98826a")
    m.box("sand", (c[0], c[1], z + 0.09), (s - 2 * t, s - 2 * t, 0.18), 0)


def build(cell, m, lod):
    if lod:
        return                                              # lod 1: the cell adds nothing at distance
    bs = D.in_cell("buildings", cell)
    sf = surfaces(cell)
    m._carriageway = sf.get("carriageway")
    bpoly = unary_union([Polygon(b.ring, b.holes or ()) for b in bs])
    open_land = unary_union([sf[k] for k in ("grass", "yard", "bare", "path_unpaved", "path_paved") if k in sf and sf[k] is not None])

    # ---- worn path from every front door to the lane it faces
    for b in bs:
        if _arch(b) != "house":
            continue
        pt, n, rd, d = _door(b)
        if rd is None or rd > 17:
            continue
        rr = rng(b["id"], "path")
        p0 = pt + n * 0.35
        p1 = pt + n * max(2.0, rd + 0.5)
        mid = (p0 + p1) / 2 + np.array([-n[1], n[0]]) * rr.uniform(-JITTER, JITTER)
        line = LineString(_resample([p0, mid, p1]))
        if line.intersection(bpoly).length > 0.4:
            continue
        _path(m, [p0, mid, p1], rr.uniform(*PATH_W))

    # ---- paths woven through the big shared yards, door to door
    for yard in [p for p in shapely.get_parts(sf.get("yard")) if p.area > 150]:
        c = yard.centroid
        doors = []
        for b in bs:
            pt, n, rd, d = _door(b)
            if math.hypot(pt[0] - c.x, pt[1] - c.y) < 30 and not (b.get("roof") or {}).get("shape") == "flat":
                doors.append((math.atan2(pt[1] - c.y, pt[0] - c.x), pt, b))
        doors.sort(key=lambda t: t[0])
        for (a0, pa, ba), (a1, pb, bb) in zip(doors[:-1], doors[1:]):
            if math.hypot(*(pb - pa)) > 26:
                continue
            rr = rng("yard", cell, ba["id"], bb["id"])
            mid = (pa + pb) / 2 + np.array([-(pb - pa)[1], (pb - pa)[0]]) / max(1e-6, math.hypot(*(pb - pa))) * rr.uniform(-1.4, 1.4)
            line = LineString(_resample([pa + (pb - pa) * 0.06, mid, pb - (pb - pa) * 0.06]))
            if line.intersection(bpoly).length > 0.6:
                continue
            _path(m, [pa + (pb - pa) * 0.06, mid, pb - (pb - pa) * 0.06], rr.uniform(*PATH_W))

    # ---- gravel aprons in front of the garages and sheds that face a lane
    for b in bs:
        if _arch(b) != "utility":
            continue
        pt, n, rd, d = _door(b)
        if rd is None or rd > 12:
            continue
        L = (b.box[0] + b.box[1]) / 2 * 0.5 + 0.6
        a, bq = pt - d * L / 2, pt + d * L / 2
        rect = Polygon([a, bq, bq + n * APRON_D, a + n * APRON_D])
        g = rect.intersection(open_land)
        if g.is_empty or g.area < 3:
            continue
        m.drape("gravel", g, DZ - 0.005, 1.0)

    # ---- yard life: clothes lines, sandbox, meadow shortcuts
    for a, b in LINES:
        _clothesline(m, a, b)
    _sandbox(m, SANDBOX)
    for i, pts in enumerate(MEADOW):
        _path(m, pts, 1.0 + 0.15 * i)


def place(cell):
    """Benches, bins, containers, one table. z from the ground, +0.13 where the pavement lies."""
    sf = surfaces(cell)
    pav = unary_union([sf[k] for k in ("pavement", "path_paved") if k in sf and sf[k] is not None])
    spots = [
        ("furniture/bench", -5669.5, 1946.5, -75),          # under the tree in the big front yard
        ("furniture/bench", -5743.6, 1824.2, -100),         # meadow path, looking down the slope
        ("furniture/bin_steel", -5665.2, 1945.6, 0),
        ("furniture/bin_steel", -5729.4, 1928.6, 0),        # junction corner
        ("furniture/bin_steel", -5652.8, 1952.4, 0),
        ("furniture/container_green", -5650.6, 1950.2, 25), # waste-container group by the sheds
        ("furniture/container_green", -5651.9, 1951.6, 25),
        ("furniture/container", -5649.4, 1951.4, 25),
        ("furniture/picnic_table", -5763.8, 1951.5, 15),
    ]
    for name, x, y, rot in spots:
        z = ground(x, y) + (0.13 if pav.distance(Point(x, y)) < 0.05 else 0.04)
        yield name, x, y, z, rot, 1.0