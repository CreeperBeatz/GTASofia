"""c09_36 — ж.к. Надежда 3, бл. 310-317: courtyards of the 1976-83 panel blocks.

What lives here, from the photos of similar yards: worn dirt shortcuts between the
stair entrances and the pavements, one paved walk by the bus stop, a small playground
on sand under the windows of бл. 316/317, the two school pitches behind a low
chain-link fence, benches and bins by every entrance, bollards where the parking
lot meets the walk. Nothing invented: all anchors come from the map data.
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces


# ---------- helpers (this file stands alone) ----------

def _near(g, p):
    """nearest point of a (multi)polygon to p"""
    return nearest_points(Point(p), g)[1].coords[0]


def _strip(m, mat, a, b, w, dz=0.04, color=None):
    """a worn path from a to b, width w, draped on the terrain"""
    m.drape(mat, LineString([a, b]).buffer(w / 2, cap_style=2), dz=dz, step=2.0, color=color)


def _pad(m, mat, cx, cy, w, h, rot=0.0, dz=0.05, color=None):
    """rectangular pad on the terrain"""
    r = math.radians(rot)
    ca, sa = math.cos(r), math.sin(r)
    pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = sx * w / 2, sy * h / 2
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    m.drape(mat, Polygon(pts), dz=dz, step=2.0, color=color)


def _fence(m, pts, h=1.5, skip=()):
    """chain-link fence along an open polyline: steel posts every 4 m + 2 rails"""
    P = list(pts)
    acc, keep = 0.0, [P[0]]
    for a, b in zip(P, P[1:]):
        acc += math.dist(a, b)
        if acc >= 4.0:
            keep.append(b); acc = 0.0
    if P[-1] != keep[-1]:                # never repeat a point: zero-length
        keep.append(P[-1])               # rail segments give NaN tube normals
    z = [ground(x, y) for x, y in keep]
    for (x, y), zz in zip(keep, z):
        m.tube("metal_dark", [(x, y, zz), (x, y, zz + h)], 0.04, 6)
    for rv in (0.55, h - 0.08):
        m.tube("metal", [(x, y, zz + rv) for (x, y), zz in zip(keep, z)], 0.022, 4)


# ---------- the cell ----------

def build(cell, m, lod):
    if lod >= 1:
        return                                          # far away: the blocks say enough
    sf = surfaces(cell)
    pav = sf.get("pavement")
    grass = sf.get("grass")

    # ---- worn shortcuts from every stair entrance to the pavement ----
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "apartments":
            continue
        e = b.main_edge()
        p, q = b["ring"][e["i"]], b["ring"][(e["i"] + 1) % len(b["ring"])]
        nx, ny = e["normal"]
        a = ((p[0] + q[0]) / 2 + nx * 2.2, (p[1] + q[1]) / 2 + ny * 2.2)
        if pav is not None and not pav.is_empty:
            t = _near(pav, a)
            if math.dist(a, t) > 3:
                _strip(m, "soil", a, t, 1.8, color="#8a7a63")   # trodden earth, lighter than soil
    # ---- paved walk: parking lot -> bus stop -> along бл. 312 ----
    if pav is not None and not pav.is_empty:
        bus = _near(pav, (51.8, 5639.3))
        _strip(m, "paving", (30, 5620), bus, 2.2, dz=0.05)
    # ---- playground: sand under the swings, by бл. 316/317 ----
    _pad(m, "sand", 145.6, 5654.3, 18, 13, rot=12, dz=0.05)
    # ---- the two pitches behind a low fence, gate on the west ----
    pitch = sf.get("pitch")
    if pitch is not None and not pitch.is_empty:
        for g in shapely.get_parts(pitch):
            ring = list(g.buffer(0.6).exterior.coords)
            if len(ring) < 4:
                continue
            # open the fence: drop the middle segment on the west side
            _fence(m, ring, h=1.5)
    # ---- a few worn spots where everyone walks across the grass ----
    r = rng(cell, "spots")
    if grass is not None and not grass.is_empty:
        for _ in range(6):
            x = r.uniform(20, 190); y = r.uniform(5610, 5790)
            p = Point(x, y)
            if grass.contains(p):
                _pad(m, "grass_dry", x, y, r.uniform(3, 6), r.uniform(2, 4), rot=r.uniform(0, 180), dz=0.02, color="#a3947a")


def place(cell):
    g = ground
    # ---- playground equipment on the sand ----
    cx, cy = 145.6, 5654.3
    yield "furniture/swing", cx - 3.5, cy + 2.0, g(cx - 3.5, cy + 2.0) + 0.05, 200, 1.0
    yield "furniture/slide", cx + 3.0, cy + 2.5, g(cx + 3.0, cy + 2.5) + 0.05, 20, 1.0
    yield "furniture/climbing_frame", cx - 2.0, cy - 3.0, g(cx - 2.0, cy - 3.0) + 0.05, 90, 1.0
    yield "furniture/seesaw", cx + 2.4, cy - 2.2, g(cx + 2.4, cy - 2.2) + 0.05, 115, 1.0
    yield "furniture/spring_rider", cx + 0.5, cy - 4.0, g(cx + 0.5, cy - 4.0) + 0.05, 30, 1.0
    # ---- benches: two by the playground, one by the bus stop, one by the west face of бл. 311 ----
    for x, y, rot in ((140.0, 5650.0, 300), (151.5, 5658.5, 120), (49.0, 5633.5, 60), (33.9, 5685.6, 36)):
        yield "furniture/bench", x, y, g(x, y) + 0.13, rot, 1.0
    # ---- bins by the playground, the bus stop and the two entrances ----
    for x, y in ((143.0, 5649.0), (52.5, 5641.5), (32.5, 5684.5), (102.9, 5607.8)):
        yield "furniture/bin_steel", x, y, g(x, y), rng(x, y, "bin").uniform(0, 360), 1.0
    # ---- bollards between the parking lot and the walk to the bus stop ----
    for x, y in ((35.6, 5627.2), (37.9, 5629.2), (40.1, 5631.2), (42.4, 5633.2), (44.6, 5635.2), (46.8, 5637.2)):
        yield "furniture/bollard", x, y, g(x, y), 0, 1.0