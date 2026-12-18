"""Cell c14_14 (Lagera East, x 1000..1200, y 1200..1400): the Kaufland block on Тотлебен,
the abandoned depot hall, the parcel-locker canopy and the SDI kiosk at the crossing.

What is added (the shared modules leave these empty):
  - the service points the map puts on the Kaufland facade: an ATM box on the wall,
    a bottle-return cabinet and a recycling container, set on the open facade stretch
    between the locker canopy corner and the kiosk, facing the parking apron.
The cars in the lot, the lift gates and the crossing signals are placed by the shared modules.
"""
import math
import numpy as np
from ks import D, ground

# the open Kaufland facade stretch, east of the locker-canopy corner
WALL_P = np.array([1139.9, 1359.5])
WALL_Q = np.array([1152.5, 1369.7])
WALL_D = (WALL_Q - WALL_P) / np.linalg.norm(WALL_Q - WALL_P)   # along the wall, northeast
WALL_N = np.array([WALL_D[1], -WALL_D[0]])                    # outward normal, over the apron
ROT = math.degrees(math.atan2(WALL_D[1], WALL_D[0]))           # box rotation, deg


def _at(s, off):
    """A point s metres along the facade, off metres out from the wall."""
    p = WALL_P + WALL_D * s + WALL_N * off
    return float(p[0]), float(p[1])


def _atm(m, s, off):
    """Wall-mounted ATM: dark grey cabinet, screen and keypad shelf on the front."""
    x, y = _at(s, off)
    zg = float(ground(x, y))
    m.box("metal", (x, y, zg + 0.72), (0.78, 0.34, 1.44), rot=ROT, color="#565b60")
    fx, fy = x + WALL_N[0] * 0.19, y + WALL_N[1] * 0.19      # front face, 2 cm clear
    q = lambda u, v: (fx + WALL_D[0] * u, fy + WALL_D[1] * u, zg + v)
    m.quad("flat", q(-0.24, 0.86), q(0.24, 0.86), q(0.24, 1.24), q(-0.24, 1.24),
           color="#22262a")                                   # screen, dark
    m.quad("flat", q(-0.24, 0.78), q(0.24, 0.78), q(0.24, 0.84), q(-0.24, 0.84),
           color="#3a3f44")                                   # keypad shelf
    m.box("metal_dark", (x - WALL_N[0] * 0.26, y - WALL_N[1] * 0.26, zg + 0.30),
          (0.10, 0.34, 0.60), rot=ROT, color="#43474b")       # pillar down to the ground


def _bottle_return(m, s, off):
    """Bottle-return cabinet: metal body, dark recessed front, return mouth."""
    x, y = _at(s, off)
    zg = float(ground(x, y))
    m.box("metal", (x, y, zg + 0.86), (0.82, 0.64, 1.72), rot=ROT, color="#777d82")
    fx, fy = x + WALL_N[0] * 0.34, y + WALL_N[1] * 0.34
    q = lambda u, v: (fx + WALL_D[0] * u, fy + WALL_D[1] * u, zg + v)
    m.quad("flat", q(-0.30, 0.62), q(0.30, 0.62), q(0.30, 1.34), q(-0.30, 1.34),
           color="#33383c")                                   # recessed front panel
    m.quad("flat", q(-0.20, 1.06), q(0.20, 1.06), q(0.20, 1.22), q(-0.20, 1.22),
           color="#1c1f22")                                   # the return mouth
    m.box("metal_dark", (x, y, zg + 1.74), (0.86, 0.68, 0.06), rot=ROT, color="#3f4347")


def _recycling(m, s, off):
    """Open-top recycling container: muted green-grey box with a dark rim."""
    x, y = _at(s, off)
    zg = float(ground(x, y))
    m.box("metal", (x, y, zg + 0.62), (1.95, 1.05, 1.24), rot=ROT, color="#5d675c")
    m.box("metal_dark", (x, y, zg + 1.27), (2.03, 1.13, 0.06), rot=ROT, color="#383c40")
    m.box("plastic", (x, y, zg + 0.10), (2.0, 1.1, 0.20), rot=ROT, color="#4a4f52")


def build(cell, m, lod):
    if lod:
        return                             # lod 1: the canopy and the big box carry the view
    _atm(m, 4.5, 0.42)                     # by the canopy corner
    _bottle_return(m, 7.2, 0.55)
    _recycling(m, 10.2, 0.75)