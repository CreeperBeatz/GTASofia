"""c17_23 — Vazrazhdane Centre: the small human traces the photos show.

The cell is mostly garages and courtyard houses between Slivnitsa and the
river.  What the neighbourhood photos have that the archetypes miss: worn
gravel paths through the yards, an asphalt apron where the garage rows leave
their courtyard bare, clotheslines strung across the garden gaps, benches,
bins and a few parked cars.  Everything sits on ground(x, y); the yard
surface is at +0.06, so paths ride 3 cm above it and never flicker.
"""

from ks import ground

# --- sizes (metres) -------------------------------------------------------
POST_H = 1.7          # clothesline posts
WIRE_R = 0.018        # wire radius
POST_R = 0.06         # concrete post radius
SAG = 0.12            # wire sag in the middle
PATH_Z = 0.09         # worn paths: 3 cm above the yard drape (0.06)
APRON_Z = 0.085       # asphalt apron in the garage courtyard
PAVEMENT_Z = 0.13     # pavement surface height
YARD_Z = 0.06         # yard / grass surface height

# laundry on the lines: (position along the wire 0..1, half width, hang length,
# colour) — clustered and uneven like real lines, muted sun-bleached colours
SHEETS_A = [(0.20, 0.42, 0.95, (0.52, 0.58, 0.66)),
            (0.46, 0.60, 1.15, (0.86, 0.85, 0.80)),
            (0.74, 0.38, 0.80, (0.72, 0.55, 0.52))]
SHEETS_B = [(0.30, 0.50, 1.05, (0.60, 0.65, 0.58)),
            (0.62, 0.44, 1.20, (0.80, 0.75, 0.64))]


def _clothesline(m, cx, cy, dx, dy, sheets):
    """Two concrete posts, a sagging wire and a few faded sheets between them.
    (dx, dy) is the unit direction of the line; posts stand 2.4 m each side."""
    gz = ground(cx, cy) + YARD_Z
    ax, ay = cx - dx * 2.4, cy - dy * 2.4
    bx, by = cx + dx * 2.4, cy + dy * 2.4
    for px, py in ((ax, ay), (bx, by)):
        m.tube("concrete", [(px, py, gz), (px, py, gz + POST_H)], POST_R, sides=6,
               color=(0.70, 0.69, 0.66))
    # wire through the two tops and a sagging middle point
    mx, my = (ax + bx) / 2, (ay + by) / 2
    m.tube("metal_dark", [(ax, ay, gz + POST_H), (mx, my, gz + POST_H - SAG),
                          (bx, by, gz + POST_H)], WIRE_R, sides=4,
           color=(0.26, 0.26, 0.28))
    # sheets hang from the wire (quadratic Bezier through the three wire points)
    for t, w, ln, col in sheets:
        u = (1 - t) ** 2
        sx = u * ax + 2 * t * (1 - t) * mx + t * t * bx
        sy = u * ay + 2 * t * (1 - t) * my + t * t * by
        sz = u * (gz + POST_H) + 2 * t * (1 - t) * (gz + POST_H - SAG) + t * t * (gz + POST_H)
        wx, wy = -dy * w, dx * w     # half width along the wire
        ox, oy = dx * 0.07, dy * 0.07  # slight wind push across the wire
        m.quad("fabric", (sx - wx, sy - wy, sz), (sx + wx, sy + wy, sz),
               (sx + wx + ox, sy + wy + oy, sz - ln), (sx - wx + ox, sy - wy + oy, sz - ln),
               color=col)


def build(cell, m, lod):
    # ---- worn surfaces ---------------------------------------------------
    # asphalt apron down the garage-row courtyard (where cars park)
    m.ribbon("asphalt_old", [(1670.0, 3042.5), (1670.4, 3047.0), (1670.8, 3053.5)],
             3.2, lambda xs, ys: ground(xs, ys) + APRON_Z)
    # small parking apron in the south garage cluster (driveway along the wall)
    m.ribbon("asphalt_old", [(1602.6, 3008.0), (1605.2, 3010.2), (1608.0, 3012.8)],
             3.4, lambda xs, ys: ground(xs, ys) + APRON_Z)
    # gravel footpath through the big courtyard between the house rows
    m.ribbon("gravel", [(1699.5, 3102.2), (1705.0, 3101.2), (1711.0, 3100.2),
                        (1716.5, 3099.4)],
             1.7, lambda xs, ys: ground(xs, ys) + PATH_Z)
    # branch north into the clothesline gardens
    m.ribbon("gravel", [(1705.0, 3101.2), (1706.8, 3105.5), (1706.4, 3110.5)],
             1.3, lambda xs, ys: ground(xs, ys) + PATH_Z)
    # footpath along the east side of the courtyard
    m.ribbon("gravel", [(1715.5, 3103.0), (1716.8, 3107.0), (1716.2, 3111.5)],
             1.2, lambda xs, ys: ground(xs, ys) + PATH_Z)

    # ---- clotheslines in the garden gaps ---------------------------------
    _clothesline(m, 1712.5, 3107.5, 1.0, 0.0, SHEETS_A)
    _clothesline(m, 1703.5, 3108.5, 0.0, 1.0, SHEETS_B)


def place(cell):
    # benches: one on the Osogovo pavement facing the courtyard, one in the
    # small yard behind the Brebnitsa houses
    yield "furniture/bench", 1740.0, 3098.5, ground(1740.0, 3098.5) + PAVEMENT_Z, 180, 1.0
    yield "furniture/bench", 1613.5, 3088.0, ground(1613.5, 3088.0) + YARD_Z, 90, 1.0
    # bins: at the garage apron and by the Osogovo bench
    yield "furniture/bin_steel", 1668.4, 3043.2, ground(1668.4, 3043.2) + APRON_Z, 0, 1.0
    yield "furniture/bin_steel", 1740.6, 3096.8, ground(1740.6, 3096.8) + YARD_Z, 90, 1.0
    # a bag or two by the bins — real yards always have one
    yield "furniture/trashbag", 1667.8, 3042.9, ground(1667.8, 3042.9) + YARD_Z, 0, 1.0
    # cars parked where residents park: garage corridor and south cluster
    yield "vehicles/logan", 1670.2, 3049.0, ground(1670.2, 3049.0) + APRON_Z, 8, 1.0
    yield "vehicles/hatch5", 1672.0, 3051.0, ground(1672.0, 3051.0) + APRON_Z, -14, 1.0
    yield "vehicles/vaz", 1605.2, 3010.2, ground(1605.2, 3010.2) + APRON_Z, 42, 1.0