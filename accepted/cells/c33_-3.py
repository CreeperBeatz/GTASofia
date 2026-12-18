"""c33_-3 — north edge of Diyanabad: ten-storey slabs on Стоян Камбарев, the Vega
hotel on бул. Д-р Г. М. Димитров, the mall and dorm бл. 4 on the east.
Details of this file: the kindergarten yard (playground, sandbox, low fence with
a gate gap), the parking booth beside the service-road gate, clotheslines and
worn dirt paths in the dorm yard east of the diagonal lane."""
import math
import shapely
from shapely.geometry import LineString, Point, box as sbox
from ks.data import D, ground, rng, surfaces

# ---------------------------------------------------------------- helpers
# This file stands alone: the small helpers are copied into every cell file.

_DZF = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
        "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
        "pitch": 0.06, "flowerbed": 0.06}
_SURF = {}


def _surf_z(cell, x, y):
    """ground + the dz of the topmost mapped surface here (same stack as gen/props)"""
    sf = _SURF.get(cell)
    if sf is None:
        sf = _SURF[cell] = surfaces(cell)
    pt = Point(x, y)
    dz = 0.0
    for k, g in sf.items():
        if g is not None and k in _DZF and shapely.covers(g, pt):
            dz = max(dz, _DZF[k])
    return float(ground(x, y)) + dz


def _post(m, x, y, h, r=0.035, mat="metal_dark", sink=0.05, color=None):
    z = ground(x, y)
    m.tube(mat, [(x, y, z - sink), (x, y, z + h)], r, 5, color)


def _clothesline(m, x0, y0, x1, y1, h=1.7, sag=0.10, n_cloth=2, seed="cl", colour=None):
    """A clothes line: two steel posts, one sagging wire, a few cloths."""
    r = rng(x0, y0, seed)
    za, zb = ground(x0, y0), ground(x1, y1)
    _post(m, x0, y0, h)
    _post(m, x1, y1, h)
    n = 7
    pts = [(x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * i / (n - 1),
            za + (zb - za) * i / (n - 1) + h - sag * math.sin(math.pi * i / (n - 1))) for i in range(n)]
    m.tube("metal", pts, 0.008, 4)
    ux, uy = x1 - x0, y1 - y0
    L = math.hypot(ux, uy) or 1.0
    ux, uy = ux / L, uy / L
    cols = ["#e9e5db", "#ccd5da", "#d9cfbc", "#b7c2ca", "#e0d6c4", "#c9b8a8", "#d4c9d2"]
    for i in range(n_cloth):
        t = min(max((i + 1) / (n_cloth + 1) + r.uniform(-0.07, 0.07), 0.1), 0.9)
        wx, wy = x0 + ux * L * t, y0 + uy * L * t
        wz = za + (zb - za) * t + h - sag * math.sin(math.pi * t)
        w, hl = r.uniform(0.45, 0.85), r.uniform(0.55, 0.95)   # a shirt / a towel, not a blanket
        col = colour or cols[r.randrange(len(cols))]
        # laundry draped over the wire: two panels a little either side of the
        # line, each cut into three strips with different hem heights so the
        # silhouette waves like fabric instead of reading as a flat board
        nx, ny = -uy, ux
        for sgn in (0.035, -0.035):
            ax0 = wx - ux * w / 2 + nx * sgn
            ay0 = wy - uy * w / 2 + ny * sgn
            for k, hk in enumerate((1.0, 0.86, 1.07)):
                t0, t1 = k / 3.0, (k + 1) / 3.0
                ax, ay = ax0 + ux * w * t0, ay0 + uy * w * t0
                bx, by = ax0 + ux * w * t1, ay0 + uy * w * t1
                h1 = hl * hk * r.uniform(0.92, 1.08)
                h2 = hl * hk * r.uniform(0.92, 1.08)
                p = [(ax, ay, wz), (bx, by, wz), (bx, by, wz - h2), (ax, ay, wz - h1)]
                m.quad("fabric", p[0], p[1], p[2], p[3], color=col)
                m.quad("fabric", p[3], p[2], p[1], p[0], color=col)


def _wire_fence(m, pts, h=1.05, step=2.6, wire_h=(0.4, 0.72, 1.0)):
    """Low yard fence: concrete posts + three thin wires along a polyline."""
    seen = set()
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n + 1):
            t = k / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            key = (round(x, 1), round(y, 1))
            if key in seen:
                continue
            seen.add(key)
            z = ground(x, y)
            m.box("concrete", (x, y, z + h / 2 - 0.03), (0.09, 0.09, h), color="#b3afa2")
    for f in wire_h:
        m.tube("metal_dark", [(x, y, ground(x, y) + h * f) for x, y in pts], 0.006, 4)


def _sandbox(m, cx, cy, w, d):
    """Sand pit with a low wooden edge, in a kindergarten yard."""
    z = ground(cx, cy)
    m.drape("sand", sbox(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2), dz=0.09, step=2)
    t, eh = 0.09, 0.26
    for (ex, ey, sw, sd) in ((cx, cy - d / 2 - t / 2, w + 2 * t, t), (cx, cy + d / 2 + t / 2, w + 2 * t, t),
                             (cx - w / 2 - t / 2, cy, t, d), (cx + w / 2 + t / 2, cy, t, d)):
        m.box("wood", (ex, ey, z + eh / 2), (sw, sd, eh), color="#9a8a72")


def _worn_path(m, pts, w=1.5, mat="soil", dz=0.09, step=2):
    """A worn-down dirt path: a thin strip of soil laid above the terrain.
    dz 0.09 clears the yard/wood drapes (<= 0.06) by 3 cm and stays under any
    paved path (0.13), so it never flickers and never disappears."""
    m.drape(mat, LineString(pts).buffer(w / 2, cap_style=2), dz=dz, step=step)


def _booth(m, x, y, rot, z=None, wall="#cfc8b8"):
    """Parking booth: concrete base, plaster hut, glazing on the two road-side
    faces only (a band round all four reads as a glass lantern), a door on a
    third face, flat roof with an overhang.  rot in degrees about the centre."""
    if z is None:
        z = ground(x, y)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def P(dx, dy):
        return (x + dx * c - dy * s, y + dx * s + dy * c)

    m.box("concrete", (x, y, z + 0.08), (2.9, 2.5, 0.16), rot=rot, color="#b0aca0")
    m.box("plaster", (x, y, z + 1.31), (2.2, 1.8, 2.3), rot=rot, color=wall)
    # one glazing pane on the road side only (a band round more than one face
    # reads as a glass lantern from most angles), 2.5 cm clear of the wall
    for dx, dy, w, d in ((0.0, 0.95, 2.0, 0.05),):
        px, py = P(dx, dy)
        m.box("glass_shop", (px, py, z + 1.72), (w, d, 0.85), rot=rot, color="#5d6a70")
    # door on the west face
    px, py = P(-1.15, 0.35)
    m.box("wood", (px, py, z + 1.135), (0.05, 0.85, 1.95), rot=rot, color="#6b5a48")
    # corner pilasters: without them the blank side reads as a plaster monolith
    for sx in (1.10, -1.10):
        for sy in (0.90, -0.90):
            px, py = P(sx, sy)
            m.box("concrete", (px, py, z + 1.31), (0.09, 0.09, 2.3), rot=rot, color="#8f897b")
    m.box("metal_dark", (x, y, z + 2.53), (2.6, 2.2, 0.14), rot=rot, color="#4a4a48")


# ---------------------------------------------------------------- the cell

def build(cell, m, lod):
    if lod:                                   # far view: only the wide worn paths
        _paths(m)
        return

    # --- kindergarten yard (И Диен Юан, w89604123, face at y=-2111.8): low
    #     fence along the south edge with a 2 m gate gap at x 4892..4894,
    #     sandbox at the east end.  Everything is >= 0.7 m off the wall apron.
    _wire_fence(m, [(4884.0, -2117.0), (4892.0, -2117.0)])
    _wire_fence(m, [(4894.0, -2117.0), (4902.0, -2117.0)])
    _sandbox(m, 4897.5, -2114.3, 3.0, 2.2)

    # --- parking booth beside the service-road gate (driveway w876743686),
    #     13 m clear of the lift gate (4850.2,-2086.6) and its open leaf
    _booth(m, 4857.0, -2098.0, 113, z=_surf_z(cell, 4857.0, -2098.0))

    # --- clotheslines in the dorm yard east of the diagonal lane.  The mapped
    #     fence w1338383643 loops round the scrub to the east; its SW edge runs
    #     (4957.8,-2092.2)-(4932.6,-2109.0), so both lines stay west of it with
    #     >= 1.5 m clearance (an earlier third line stood inside that fence) and
    #     clear of the worn path P1, which crosses the yard at x ~4935.6 @ y -2104.
    _clothesline(m, 4926.0, -2104.0, 4933.0, -2103.5, seed="cl1", n_cloth=2)
    _clothesline(m, 4930.0, -2095.0, 4942.0, -2094.5, seed="cl2", n_cloth=2)

    # --- low garden fence along the west edge of that yard
    _wire_fence(m, [(4928.0, -2112.0), (4928.0, -2106.0)], h=0.95, wire_h=(0.45, 0.9))

    _paths(m)


def _paths(m):
    # bus stop (4916.1,-2124.2) -> through the kindergarten gate gap -> yard
    _worn_path(m, [(4916.1, -2124.2), (4907.0, -2121.0), (4898.0, -2119.0),
                   (4893.0, -2117.5), (4890.0, -2114.5)], w=1.3)
    # from the lane edge through the dorm yard towards the blocks
    _worn_path(m, [(4930.0, -2112.0), (4933.0, -2107.0), (4938.0, -2101.0),
                   (4944.0, -2096.5), (4948.0, -2092.5)], w=1.6)


def place(cell):
    out = []
    # kindergarten playground: the 5 m strip between the face and the fence
    out.append(("furniture/slide", 4887.5, -2113.5, _surf_z(cell, 4887.5, -2113.5), 0.0, 1.0))
    out.append(("furniture/climbing_frame", 4893.5, -2114.0, _surf_z(cell, 4893.5, -2114.0), 0.0, 1.0))
    out.append(("furniture/swing", 4888.0, -2115.6, _surf_z(cell, 4888.0, -2115.6), 90.0, 1.0))
    out.append(("furniture/bench", 4885.0, -2115.8, _surf_z(cell, 4885.0, -2115.8), 0.0, 1.0))
    # dorm-yard seating, west of the worn path and the mapped scrub fence; the
    # wedge between path P1 and fence w1338383643 only fits one table
    out.append(("furniture/picnic_table", 4930.0, -2105.5, _surf_z(cell, 4930.0, -2105.5), 30.0, 1.0))
    # bike racks by the bus stop
    out.append(("furniture/bike_rack", 4912.6, -2121.0, _surf_z(cell, 4912.6, -2121.0), 10.0, 1.0))
    out.append(("furniture/bike_rack", 4913.8, -2121.4, _surf_z(cell, 4913.8, -2121.4), 10.0, 1.0))
    return out