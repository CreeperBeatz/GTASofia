"""Cell c02_-3, south end of the district (Bukston / NHM side).

Hand-made detail the shared modules cannot know about:
  * the Тюркоаз restaurant (w166215688) gets a wooden terrace with parasols,
    tables, chairs and planters on its east facade;
  * Billa (w428993875) gets two EV charging posts where the map says
    amenity=charging_station.

The OMV canopy (w608615759) stays empty: the checker forbids cell detail
inside a building footprint, and the canopy is mapped as one.

Colours stay muted.
"""
import math
import numpy as np
from shapely.geometry import Polygon, Point
from ks import D, ground, rng, cell_box, kit
from ks.roads import in_lane, push_out

# ------------------------------------------------------------------ helpers

def _ring(b):
    """Outline as a list of 2D points, counter-clockwise."""
    R = [tuple(p[:2]) for p in b["ring"]]
    a = sum(R[i][0] * R[(i + 1) % len(R)][1] - R[(i + 1) % len(R)][0] * R[i][1] for i in range(len(R)))
    return R if a > 0 else R[::-1]

def _edge_frame(b, i, at=None):
    """Point on stored ring edge i at `at` metres along it, with unit direction
    u along the edge and n pointing OUT of the building (either winding)."""
    R = [tuple(p[:2]) for p in b["ring"]]
    a = sum(R[k][0] * R[(k + 1) % len(R)][1] - R[(k + 1) % len(R)][0] * R[k][1] for k in range(len(R)))
    p, q = np.array(R[i], float), np.array(R[(i + 1) % len(R)], float)
    d = q - p; L = float(np.hypot(*d)); u = d / L
    n = np.array([u[1], -u[0]]) if a > 0 else np.array([-u[1], u[0]])
    t = L / 2 if at is None else float(np.clip(at, 0.2, L - 0.2))
    return p + u * t, u, n, L

# ------------------------------------------------------------------ terrace kit

def _parasol(m, x, y, z, col):
    """Market parasol: steel pole, shallow cone over it, darker underside."""
    m.tube("metal", [(x, y, z), (x, y, z + 2.42)], 0.028, 6, "#8f9294")
    m.revolve("fabric", [(1.32, 2.04), (0.03, 2.44)], (x, y, z), 10, col)
    m.revolve("fabric", [(0.03, 2.40), (1.28, 2.00)], (x, y, z), 10, "#a89f8a")

def _table(m, x, y, z, col="#8d9294"):
    m.revolve("metal", [(0.30, 0.0), (0.30, 0.035), (0.055, 0.06), (0.055, 0.72),
                        (0.44, 0.735), (0.44, 0.765), (0.06, 0.765)], (x, y, z), 10, col)

def _chair(m, x, y, z, rot, col="#7c8890"):
    """Plastic garden chair: seat, back, two side panels."""
    r = math.radians(rot); ca, sa = math.cos(r), math.sin(r)
    P = lambda du, dv: (x + du * ca - dv * sa, y + du * sa + dv * ca)
    m.box("plastic", (*P(0, 0), z + 0.43), (0.42, 0.42, 0.05), rot, col)
    m.box("plastic", (*P(-0.19, 0), z + 0.66), (0.05, 0.42, 0.42), rot, col)
    for s in (-1, 1):
        m.box("plastic", (*P(0.02, s * 0.19), z + 0.21), (0.36, 0.04, 0.40), rot, col)

def _planter(m, x, y, z, rot, L, lod, r):
    """Wood box with a clipped shrub (kit hedge) along its long axis."""
    m.box("wood", (x, y, z + 0.24), (L, 0.45, 0.48), rot, "#7d6547")
    a = math.radians(rot)
    e = [(x - math.cos(a) * (L / 2 - 0.10), y - math.sin(a) * (L / 2 - 0.10)),
         (x + math.cos(a) * (L / 2 - 0.10), y + math.sin(a) * (L / 2 - 0.10))]
    kit.hedge(m, e, [z + 0.36, z + 0.36], 0.38, lod, r, half=0.15)

def _terrace(m, b, edge, at, length, depth, parasols, seed, lod):
    """Wood deck on the outward side of one facade edge, centred on the door."""
    p, u, n, L = _edge_frame(b, edge, at)
    length = min(length, L - 1.0)
    r = rng(b["id"], seed)
    c = p + n * (depth / 2 + 0.12)                 # deck centre, 12 cm off the wall
    z = float(ground(c[0], c[1]))
    rot = math.degrees(math.atan2(u[1], u[0]))
    W = lambda t, s: (float((p + u * t + n * s)[0]), float((p + u * t + n * s)[1]))
    m.box("wood", (c[0], c[1], z + 0.05), (length, depth, 0.16), rot, "#a98a5f")
    m.box("wood", (c[0], c[1], z - 0.07), (length - 0.12, depth - 0.12, 0.14), rot, "#6f5a3c", bottom=False)
    zd = z + 0.13                                  # deck top
    # furniture: the door zone (|t| < 0.95) stays clear
    spots = [(-2.1, 1.35), (2.1, 1.35)] if parasols >= 2 else [(1.5, 1.2)]
    for k, (t, s) in enumerate(spots):
        x, y = W(t, s)
        _table(m, x, y, zd)
        if k < parasols:
            _parasol(m, x, y, zd, ("#a75a48", "#c9bf9f", "#5f7a52")[k % 3])
        for cs in (-1, 1):                       # chairs face the table
            cx, cy = W(t + 0.62 * cs, s)
            _chair(m, cx, cy, zd, rot + (180 if cs > 0 else 0))
    for t in (-length / 2 + 0.6, length / 2 - 0.6):
        x, y = W(t, 0.42)
        _planter(m, x, y, zd, rot, 1.0, lod, r)

# ------------------------------------------------------------------ EV charging

def _chargers(m, b, edge, at):
    """Two charging posts where the map says amenity=charging_station."""
    p, u, n, L = _edge_frame(b, edge, at)
    poly = Polygon(_ring(b))
    q = p + n * 0.75
    if poly.contains(Point(*q)): q = p - n * 0.75          # never inside the shop
    if in_lane(*q):
        out = push_out(*q, gap=0.5)
        if out: q = np.array(out)
    rot = math.degrees(math.atan2(u[1], u[0]))
    for s in (-1, 1):
        x, y = float((q + u * 0.5 * s)[0]), float((q + u * 0.5 * s)[1])
        z = float(ground(x, y))
        m.box("concrete", (x, y, z + 0.05), (0.55, 0.50, 0.14), rot, "#b0aca0")
        m.box("plastic", (x, y, z + 0.75), (0.30, 0.24, 1.30), rot, "#c9c8c2")
        m.box("metal_dark", (x, y, z + 1.28), (0.32, 0.26, 0.26), rot, "#2c3034")
        m.tube("metal_dark", [(x + 0.16 * math.cos(math.radians(rot)), y + 0.16 * math.sin(math.radians(rot)), z + 1.05),
                              (x + 0.30 * math.cos(math.radians(rot + 90)), y + 0.30 * math.sin(math.radians(rot + 90)), z + 0.55)],
               0.018, 5, "#232527")

# ------------------------------------------------------------------ entry point

def build(cell, m, lod):
    if lod > 1: return
    b = D.by_id
    _terrace(m, b["w166215688"], 6, 9.6, 7.0, 2.4, 2, "turq", lod)
    _chargers(m, b["w428993875"], 5, 43.65)