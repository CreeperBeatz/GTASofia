"""c57_13: the Lufthansa Technik yard. Person and crew doors on the hall faces that meet the
yard, a security gate with guard hut and boom barrier on the fence line, shipping containers
and a transformer hut on the open yard. The big hangar doors face the apron to the north and
belong to c57_14.py - that wall is inside that cell."""
import math
from ks import D, ground, Wall

FRAME = "#a5a199"
HUT = (2.6, 2.0, 2.6)              # guard hut length, width, height


def _person_door(m, w, u, zs, dw=1.2, dh=2.2):
    """A single person door with concrete jambs and a small canopy, on wall w at u."""
    m.panel("door", w, u, zs, dw, dh, n=.05, color="#4e5d68")
    m.block("concrete", w, u - .12, zs - .02, .12, dh + .14, .0, .1, FRAME)
    m.block("concrete", w, u + dw, zs - .02, .12, dh + .14, .0, .1, FRAME)
    m.block("concrete", w, u - .12, zs + dh + .12, dw + .24, .12, .0, .1, FRAME)
    m.block("metal", w, u - .4, zs + dh + .26, dw + .8, .07, .0, .6, "#9b978d")


def _guard(m, hx, hy, hr, px, py, arm_ang, arm_len):
    """Guard hut beside the gate + boom barrier: post at (px,py), arm across the driveway."""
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
    # boom: dark post, white arm, red tip at the end
    bz = ground(px, py)
    m.box("metal_dark", (px, py, bz + .5), (.24, .24, 1.0), 0, "#3a3d40")
    ar = math.radians(arm_ang)
    ca, sa = math.cos(ar), math.sin(ar)
    m.box("flat", (px + ca * arm_len / 2, py + sa * arm_len / 2, bz + .95),
          (arm_len, .12, .12), arm_ang, "#e6e0d0")
    m.box("light_red", (px + ca * (arm_len - .3), py + sa * (arm_len - .3), bz + .95),
          (.6, .16, .16), arm_ang, "#b3352b")


def build(cell, m, lod):
    # crew and person doors on the two hall faces that meet the yard (land side)
    b = D.by_id.get("w89172834")
    if b is not None and lod == 0:
        R = b.ring
        w3 = Wall(R[3], R[0], b.z0, b.z1)
        for u in (14.0, 40.0):
            _person_door(m, w3, u, b.zg - b.z0)
    b = D.by_id.get("w89114682")
    if b is not None and lod == 0:
        R = b.ring
        w3 = Wall(R[3], R[0], b.z0, b.z1)
        for u in (26.0, 52.0):
            _person_door(m, w3, u, b.zg - b.z0)
    if lod <= 1:
        _guard(m, 9663.6, 1142.6, 75, 9662.6, 1140.6, -116.0, 5.6)
    if lod == 0:
        # transformer hut on the open yard
        x, y = 9681.0, 1151.0
        z = ground(x, y)
        m.box("concrete", (x, y, z + 1.0), (2.2, 1.6, 2.0), 12, "#b3aea2")
        m.box("flat", (x, y, z + 2.06), (2.3, 1.7, .12), 12, "#8d9393")
        for j in range(4):
            m.box("metal_dark", (x - .55 + j * .37, y - .81, z + 1.1), (.3, .06, 1.2), 12, "#6e7478")


def place(cell):
    yield "furniture/container", 9648.0, 1150.0, ground(9648.0, 1150.0), 12, 1.0
    yield "furniture/container", 9650.6, 1151.2, ground(9650.6, 1151.2), 12, 1.0
    yield "furniture/container_green", 9647.6, 1152.6, ground(9647.6, 1152.6), 10, 1.0
    yield "furniture/bin_steel", 9661.5, 1143.5, ground(9661.5, 1143.5), 200, 1.0
