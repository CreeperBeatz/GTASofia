"""Cell c-14_-4 (Knyazhevo Northeast / Княжево-североизток): a garden-suburb on the
hillside. No mapped footways except one 37 m2 paved patch, so the walking network
here is worn gravel ribbons from the roads to the house gates, concrete aprons in
front of the three garage blocks, a paved link from the boulevard pavement to the
4-flats on Цар Борис III, clothes lines in four gardens and benches under the
mapped trees along Войводина могила. Nothing tall near a carriageway."""
import math
import shapely
from shapely.geometry import LineString, box as sbox
from ks import ground, rng, roads as R

CELL = sbox(-4600, -2400, -4400, -2200)

GRAVEL_Z = 0.115     # worn dirt / gravel: above the 0.06 grass, below everything paved
PAVE_Z = 0.155       # paving over the mapped pavement (0.13) without fighting it
APRON_Z = 0.155      # concrete apron, same clearance rule

# worn paths: polyline, width, material, base tint.  Endpoints near a road get
# pushed out of the traffic lane at build time.
PATHS = [
    # Войводина могила -> the gable house at №(-4536,-2270)
    ([(-4536.5, -2287.0), (-4535.5, -2282.0), (-4535.0, -2278.0)], 1.3, "gravel", "#a3987f"),
    # Войводина могила -> 3-flats (-4549,-2325)
    ([(-4549.0, -2299.5), (-4549.0, -2306.0), (-4548.5, -2316.0)], 1.2, "gravel", "#a89d84"),
    # walking strip along the west side of the 711-та stub
    ([(-4455.3, -2219.5), (-4449.0, -2233.0), (-4443.5, -2244.0)], 1.8, "gravel", "#9d9278"),
    # Полк. Стойно Бачийски pavement -> gate of the 2-flats (-4484,-2215)
    ([(-4483.5, -2202.3), (-4484.3, -2206.5)], 1.2, "gravel", "#a69b82"),
    # mapped pavement by the boulevard -> yard of the 4-flats Цар Борис III 421
    ([(-4508.0, -2393.0), (-4498.0, -2392.0), (-4488.0, -2392.5)], 1.8, "paving_slab", "#c7c3b9"),
    # the 37 m2 path_paved at 711-та -> across to the sheds by (-4486,-2204)
    ([(-4456.0, -2211.0), (-4464.0, -2207.5), (-4472.0, -2206.0), (-4479.5, -2205.3)], 1.4, "gravel", "#a1967d"),
]

# the 18 m garage row at the cell's north edge shows only its blank long side
# from inside this cell (the arch puts the shutters on the gable end, outside):
# steel doors go on the visible side, on the apron.  Wall edge + bay count.
GARAGE_DOORS = [
    (((-4410.7, -2196.5), (-4403.4, -2213.2)), 6),   # w444664452, bays skipped past y=-2200
]
WOODPILES = [
    # w444664419, woodstack against the blank WNW wall
    ((-4522.2, -2273.35), -68.4, 1.5),
]
STEEL = ("#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a", "#7d5a40")

# concrete aprons: a 2-point wall edge and the outward offset for the slab.
# (w444664419 gets none: its door wall stands right on the road edge.)
APRONS = [
    # w411830975, south side, 24 m from the boulevard
    ([(-4599.7, -2390.5), (-4594.6, -2388.7)], (0.87, -2.45)),
    # w444664452 garage row, long side seen from the yard (clipped at y=-2200)
    ([(-4410.7, -2196.5), (-4403.4, -2213.2)], (-2.93, -1.28)),
]

CLOTHESLINES = [
    ((-4439.0, -2387.5), (-4435.5, -2386.0)),   # garden of the small 2-flats (-4446,-2385)
    ((-4506.0, -2319.5), (-4502.5, -2318.0)),   # garden of w444664464 (-4516,-2316)
    ((-4431.0, -2214.0), (-4427.5, -2212.5)),   # garden of w177091677 (-4441,-2214)
    ((-4501.0, -2251.0), (-4497.5, -2249.5)),   # garden of w177091663 (-4511,-2252)
]

FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")
DIRT_DARK = ("#8b8069", "#7d7360")
DIRT_LIGHT = ("#a99d83", "#b5a98f")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    n = max(2, int(line.length / 14))
    for _ in range(n):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(0.9, 2.2)
        a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        col = r.choice(patch_cols)
        m.drape(mat, poly, dz + 0.02, 2, col)


def _apron(m, edge, off, r):
    """Concrete slab `off` metres out from a 2-point wall edge; dropped if any
    corner would stand in a traffic lane.  Clipped to the cell box."""
    (ax, ay), (bx, by) = edge
    pts = [(ax, ay), (bx, by), (bx + off[0], by + off[1]), (ax + off[0], ay + off[1])]
    if any(R.in_lane(x, y) for x, y in pts[2:]):
        return
    g = shapely.Polygon(pts).intersection(CELL)
    if g.is_empty or g.area < 1:
        return
    m.drape("concrete", g, APRON_Z, 4, "#a9a59d")
    for _ in range(2):                        # oil stains and patched pours
        c = g.representative_point()
        s = r.uniform(0.3, 0.8)
        stain = sbox(c.x - s, c.y - s * 0.7, c.x + s, c.y + s * 0.7).intersection(g)
        if not stain.is_empty and stain.area > 0.3:
            m.drape("concrete", stain, APRON_Z + 0.02, 2, r.choice(("#8f8b83", "#b6b2aa")))


def _doors(m, edge, n_bays, r):
    """Steel shutter doors on the visible side of a garage row: pvc panels 4 cm
    in front of the solid wall (no opening cut), each with a concrete hood."""
    (px, py), (qx, qy) = edge
    L = math.hypot(qx - px, qy - py)
    ux, uy = (qx - px) / L, (qy - py) / L
    nx, ny = uy, -ux                              # outward: toward the apron side
    s = L / n_bays
    zg = ground((px + qx) / 2, (py + qy) / 2)
    for k in range(n_bays):
        cu = s * (k + 0.5)
        cx, cy = px + ux * cu, py + uy * cu
        if cy > -2200.6 or R.in_lane(cx, cy):     # outside this cell's box / a lane
            continue
        wd, ht = min(2.45, s - 0.5), 2.15
        col = r.choice(STEEL)
        ox, oy = nx * 0.04, ny * 0.04
        z0, z1 = zg + 0.05, zg + 0.05 + ht
        hu = wd / 2
        # dark frame: jambs + lintel, 2 cm proud of the shutter plane
        fx, fy = nx * 0.02, ny * 0.02
        for su in (-1, 1):
            ax, ay = cx + ux * su * hu + fx, cy + uy * su * hu + fy
            bx, by = cx + ux * su * (hu + 0.07) + fx, cy + uy * su * (hu + 0.07) + fy
            m.quad("pvc", (ax, ay, z0 - 0.03), (bx, by, z0 - 0.03),
                   (bx, by, z1 + 0.07), (ax, ay, z1 + 0.07), "#43413c")
        m.quad("pvc",
               (cx - ux * (hu + 0.07) + fx, cy - uy * (hu + 0.07) + fy, z1 + 0.01),
               (cx + ux * (hu + 0.07) + fx, cy + uy * (hu + 0.07) + fy, z1 + 0.01),
               (cx + ux * (hu + 0.07) + fx, cy + uy * (hu + 0.07) + fy, z1 + 0.07),
               (cx - ux * (hu + 0.07) + fx, cy - uy * (hu + 0.07) + fy, z1 + 0.07), "#43413c")
        # PVC section door
        m.quad("pvc",
               (cx - ux * hu + ox, cy - uy * hu + oy, z0),
               (cx + ux * hu + ox, cy + uy * hu + oy, z0),
               (cx + ux * hu + ox, cy + uy * hu + oy, z1),
               (cx - ux * hu + ox, cy - uy * hu + oy, z1), col)
        m.quad("metal_dark",                          # shadow gap under the shutter
               (cx - ux * hu + ox, cy - uy * hu + oy, z0),
               (cx + ux * hu + ox, cy + uy * hu + oy, z0),
               (cx + ux * hu + ox, cy + uy * hu + oy, z0 + 0.06),
               (cx - ux * hu + ox, cy - uy * hu + oy, z0 + 0.06), "#4c463d")
        # horizontal section joints and a vent slot, 1.5 cm in front of the panel
        sx, sy = nx * 0.055, ny * 0.055
        for fz in (0.34, 0.62):                       # fractions of the panel height
            zz = z0 + ht * fz
            m.quad("pvc",
                   (cx - ux * (hu - 0.03) + sx, cy - uy * (hu - 0.03) + sy, zz),
                   (cx + ux * (hu - 0.03) + sx, cy + uy * (hu - 0.03) + sy, zz),
                   (cx + ux * (hu - 0.03) + sx, cy + uy * (hu - 0.03) + sy, zz + 0.03),
                   (cx - ux * (hu - 0.03) + sx, cy - uy * (hu - 0.03) + sy, zz + 0.03),
                   "#7d7870")
        m.quad("pvc",
               (cx - ux * 0.3 + sx, cy - uy * 0.3 + sy, z1 - 0.16),
               (cx + ux * 0.3 + sx, cy + uy * 0.3 + sy, z1 - 0.16),
               (cx + ux * 0.3 + sx, cy + uy * 0.3 + sy, z1 - 0.06),
               (cx - ux * 0.3 + sx, cy - uy * 0.3 + sy, z1 - 0.06), "#55524b")
        # handle bar at chest height
        m.box("metal_dark", (cx + nx * 0.09, cy + ny * 0.09, zg + 1.05),
              (0.34, 0.05, 0.05), math.degrees(math.atan2(uy, ux)), "#5c574f")
        m.box("concrete", (cx + nx * 0.10, cy + ny * 0.10, z1 + 0.16),
              (wd + 0.30, 0.24, 0.14), math.degrees(math.atan2(uy, ux)), "#b0aca3")


def _woodpile(m, spot, rot_deg, length):
    (x, y) = spot
    zg = ground(x, y)
    m.box("wood", (x, y, zg + 0.40), (length, 0.72, 0.80), rot_deg, "#8a7a5e")
    m.box("wood", (x, y, zg + 0.86), (length * 0.9, 0.66, 0.14), rot_deg + 3, "#77684f")


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L          # line normal, for the cloth
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        z = g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15)
        sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):                  # two faces 3 cm apart, no flicker
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for pts, w, mat, tint in PATHS:
        # endpoints that ended up in a traffic lane: slide them out, or drop the path
        q = []
        for (x, y) in pts:
            if R.in_lane(x, y):
                p = R.push_out(x, y)
                if p is None:
                    q = None
                    break
                q.append(p)
            else:
                q.append((x, y))
        if not q:
            continue
        _ribbon(m, q, w, mat, tint, PAVE_Z if mat.startswith("paving") else GRAVEL_Z,
                step, r, fine,
                PATCH_DARK + PATCH_LIGHT if mat.startswith("paving") else DIRT_DARK + DIRT_LIGHT)
    if fine:
        for edge, off in APRONS:
            _apron(m, edge, off, r)
        for edge, n_bays in GARAGE_DOORS:
            _doors(m, edge, n_bays, r)
        for spot, rot_deg, length in WOODPILES:
            _woodpile(m, spot, rot_deg, length)
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        ("furniture/bench_iron", -4534.2, -2280.8, 205),   # under the tree by path 1
        ("furniture/bench", -4522.5, -2264.2, 160),        # tree (-4521,-2263)
        ("furniture/bench_iron", -4485.5, -2230.5, 90),    # tree (-4487,-2229), 711-та side
        ("furniture/bench", -4527.5, -2254.5, 120),        # tree (-4526,-2253)
        ("furniture/bin_steel", -4480.5, -2205.0, 30),     # foot of the Бачийски path, by the shed
        ("furniture/bin_steel", -4476.0, -2208.0, 0),      # along the 711-та strip
        ("furniture/bin_steel", -4486.0, -2346.0, 0),      # behind the shop, by the shed
        ("furniture/container", -4474.0, -2328.0, 25),     # yard of the industrial hall
    ):
        if R.in_lane(x, y):
            continue
        yield n, x, y, ground(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()