"""c56_13: cargo warehouses and aviation-company offices. Loading docks on the courts of the
warehouses, a guarded gate at the fence bend, a worn path through the tree grove."""
import math
from ks import D, ground, Wall

FRAME = "#a5a199"
DOOR = "#7c8286"
RIB = "#6e7478"
HUT = (2.6, 2.0, 2.6)              # guard hut length, width, height

# building id -> [(edge index, number of docks)] on the faces that meet a truck court
DOCKS = {
    "w265781433": [(1, 4), (3, 4)],
    "w264561704": [(4, 3), (2, 3)],
    "w265781434": [(1, 3), (3, 3)],
    "w265781437": [(5, 3)],
    "w89163950": [(3, 7)],
}


def _dock_ok(w, u, dw, bnd):
    """True when the whole dock furniture, canopy overhang included, stays inside the cell."""
    for uu in (u - .45, u + dw + .45):
        for off in (.0, .8):
            x, y, _ = w.at(uu, 0, off)
            if not (bnd[0] - 2 <= x <= bnd[2] + 2 and bnd[1] - 2 <= y <= bnd[3] + 2):
                return False
    return True


def _dock_row(m, w, zs, n, bnd, full, dw=3.2, dh=4.0):
    """A row of n loading docks along wall w; at lod 1 only the door panel and lintel remain."""
    L = w.L
    s = L / n
    for k in range(n):
        u = k * s + (s - dw) / 2
        if u < .6 or u + dw > L - .6: continue
        if not _dock_ok(w, u, dw, bnd): continue
        m.panel("metal_dark", w, u, zs, dw, dh, n=.05, color=DOOR)
        m.block("concrete", w, u - .2, zs + dh + .06, dw + .4, .2, .0, .14, FRAME)
        if not full: continue
        for j in range(1, 5):
            m.block("metal", w, u + .08, zs + j * dh / 5.5, dw - .16, .06, .05, .08, RIB)
        m.block("concrete", w, u - .2, zs - .05, .2, dh + .25, .0, .12, FRAME)     # frame posts
        m.block("concrete", w, u + dw, zs - .05, .2, dh + .25, .0, .12, FRAME)
        m.block("metal", w, u - .45, zs + dh + .3, dw + .9, .08, .0, .8, "#9b978d")  # dock canopy
        m.block("concrete", w, u - .3, zs - .3, .5, .5, .0, .5, "#a9a59b")           # bump blocks


def _guard(m, hx, hy, hr, px, py, arm_ang, arm_len):
    """Guard hut beside the gate + boom barrier: post at (px,py), arm across the yard road."""
    z = ground(hx, hy)
    m.box("concrete_panel", (hx, hy, z + HUT[2] / 2), (HUT[0], HUT[1], HUT[2]), hr, "#c9c4b6")
    m.box("flat", (hx, hy, z + HUT[2] + .09), (HUT[0] + .3, HUT[1] + .3, .18), hr, "#8d9393")
    # window on the face that looks at the gate post
    dx, dy = px - hx, py - hy
    ln = math.hypot(dx, dy) or 1.0
    dx, dy = dx / ln, dy / ln
    sx, sy = -dy, dx
    fx, fy = hx + dx * (HUT[1] / 2 + .02), hy + dy * (HUT[1] / 2 + .02)
    wg = Wall((fx - sx * .8, fy - sy * .8), (fx + sx * .8, fy + sy * .8), z + .2, z + HUT[2])
    m.panel("glass", wg, .1, 1.05, 1.4, 1.0, n=.03, color="#3c464e")
    # boom: dark post, white arm, red counterweight behind the post
    bz = ground(px, py)
    m.box("metal_dark", (px, py, bz + .5), (.24, .24, 1.0), 0, "#3a3d40")
    ar = math.radians(arm_ang)
    ca, sa = math.cos(ar), math.sin(ar)
    m.box("flat", (px + ca * arm_len / 2, py + sa * arm_len / 2, bz + .95),
          (arm_len, .12, .12), arm_ang, "#e6e0d0")
    m.box("light_red", (px - ca * .35, py - sa * .35, bz + .95),
          (.7, .16, .16), arm_ang, "#b3352b")


def build(cell, m, lod):
    bnd = D.cells[cell]["bounds"]
    for bid, rows in DOCKS.items():
        b = D.by_id.get(bid)
        if b is None: continue
        R = b.ring
        ws = [Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1) for i in range(len(R))]
        zs = b.zg - b.z0
        for ei, n in rows:
            _dock_row(m, ws[ei], zs, n, bnd, lod == 0)
    if lod <= 1:
        _guard(m, 9568.2, 1126.0, 75, 9566.34, 1124.20, -110.8, 5.4)
    if lod == 0:
        # worn gravel path through the grove, where the workers cut across
        pts = [(9522, 1098), (9492, 1096.5), (9466, 1095.5), (9449, 1100)]
        m.ribbon("gravel", pts, 1.3, lambda xs, ys: ground(xs, ys) + .09)
        # a bench and a bin at the grove, for the break between shifts
        bx, by = 9468.0, 1093.6
        m.box("wood", (bx, by, ground(bx, by) + .45), (1.8, .5, .08), 8, "#8a6a48")
        m.box("wood", (bx, by + .22, ground(bx, by) + .75), (1.8, .07, .5), 8, "#8a6a48")
        for o in (-.7, .7):
            m.box("metal_dark", (bx + o, by, ground(bx, by) + .22), (.08, .4, .44), 8, "#3a3d40")


def place(cell):
    yield "furniture/container", 9583.0, 1085.0, ground(9583.0, 1085.0), -16, 1.0
    yield "furniture/container", 9585.6, 1086.2, ground(9585.6, 1086.2), -16, 1.0
    yield "furniture/bin_steel", 9528.0, 1094.0, ground(9528.0, 1094.0), 160, 1.0
