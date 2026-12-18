"""c23_-2 (SE of Сребърна / Атанас Дуков): the mapped petrol station (area w630578495,
name Петрол) gets its forecourt furniture - a pale canopy slab on four columns with two
pump islands under it, plain and unbranded like every fuel canopy in the district.
The shop on the NW corner of the forecourt is building w406679447, already drawn."""
import math
from shapely.geometry import Point
from ks import D, ground

# canopy over the SE half of the mapped forecourt (the shop w406679447 takes the NW end)
FUEL_C = (2812.0, -1980.0)     # canopy centre, inside area w630578495
FUEL_ROT = 56.4                # long axis of the site, read off the mapped ring
CAN_L, CAN_W, CAN_H = 15.0, 8.5, 4.6       # canopy slab length/width, column height
ISLE_L, ISLE_W, ISLE_OFF = 6.0, 1.0, 2.0   # pump island length/width, offset either side
POST = 0.4                     # canopy column, square


def _rot(cx, cy, su, sn, ang):
    """Local (along, across) metres rotated by ang degrees around (cx, cy)."""
    a = math.radians(ang)
    return cx + su * math.cos(a) - sn * math.sin(a), cy + su * math.sin(a) + sn * math.cos(a)


def _fuel(m, lod):
    cx, cy = FUEL_C
    gz = ground(cx, cy)
    # canopy: pale slab inside a slightly bigger dark fascia band (no shared plane)
    m.box("plaster", (cx, cy, gz + CAN_H + 0.25), (CAN_L, CAN_W, 0.5), rot=FUEL_ROT, color="#c9cbc8")
    m.box("metal", (cx, cy, gz + CAN_H + 0.25), (CAN_L + 0.3, CAN_W + 0.3, 0.62), rot=FUEL_ROT, color="#6d7072")
    for su in (-1, 1):
        for sn in (-1, 1):
            x, y = _rot(cx, cy, su * (CAN_L / 2 - 2.0), sn * (CAN_W / 2 - 1.6), FUEL_ROT)
            z0 = ground(x, y) - 0.25
            m.box("concrete", (x, y, (z0 + gz + CAN_H) / 2), (POST, POST, gz + CAN_H - z0), rot=FUEL_ROT, color="#a6a49e")
    if lod >= 1:
        return
    # two pump islands with two pumps each; pumps sunk a little into sloping ground
    for side in (-1, 1):
        ix, iy = _rot(cx, cy, 0.0, side * ISLE_OFF, FUEL_ROT)
        zg = ground(ix, iy)
        m.box("concrete", (ix, iy, zg + 0.02), (ISLE_L, ISLE_W, 0.34), rot=FUEL_ROT, color="#b0aca2")
        for su in (-1, 1):
            px, py = _rot(cx, cy, su * 1.7, side * ISLE_OFF, FUEL_ROT)
            zp = ground(px, py)
            col = "#8d4a3e" if side < 0 else "#77828a"      # dusty red / dusty grey pump bodies
            m.box("metal", (px, py, zp + 0.85), (0.56, 0.46, 1.9), rot=FUEL_ROT, color=col)
            m.box("plastic", (px, py, zp + 1.86), (0.64, 0.54, 0.22), rot=FUEL_ROT, color="#d8d6d0")


def build(cell, m, lod):
    _fuel(m, lod)