"""c56_-5 (Druzhba fringe, west of бл. 171): the long garage row gets washing lines
strung between poles on its street side, a green transformer cabinet stands by the
pylon, the small house gets a low wooden garden fence, and the panel block entrance
gets a bench and a bin."""
import math
from ks import ground, rng, roads

# garage row w468559605: ring (9438.1,-2396.1) (9435.1,-2402.3) (9586.6,-2474.5) (9589.6,-2468.2)
# street-side long edge = p0->p3; cars are auto-parked at ~3.2 m out, so the lines
# go between the garage wall and the cars, in the gaps between parked cars.
_ROW = ((9438.1, -2396.1), (9589.6, -2468.2))       # street-side long edge
_DIR = (0.9028, -0.4297)                            # along the row
_NRM = (0.4297, 0.9028)                             # out toward the residential road
_LINES = (49.0, 91.0, 118.0, 152.0)                 # positions along the row, metres
_OFF = 1.5                                          # how far out from the garages
HOUSE = [(9431.0, -2564.8), (9435.1, -2554.4), (9412.9, -2545.6), (9408.8, -2556.0)]
TRANSF = (9548.0, -2432.0)

def _z(x, y):
    return float(ground(x, y))

def _clothesline(m, tx, ty, rot):
    """two steel poles with three wires and a few pieces of washing"""
    z0 = _z(tx, ty) - .1
    ux, uy = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for s in (-2.4, 2.4):
        px, py = tx + ux * s, ty + uy * s
        m.tube("metal", [(px, py, z0), (px, py, z0 + 2.3)], .05, 6, "#8f9498")
    for h in (1.5, 1.85, 2.2):
        m.tube("metal_dark", [(tx - ux * 2.4, ty - uy * 2.4, z0 + h),
                              (tx + ux * 2.4, ty + uy * 2.4, z0 + h)], .022, 4, "#5f666b")
    # washing: muted sheets and shirts hanging from the top wire
    r = rng(tx, "wash")
    for i in range(3):
        s = r.uniform(-1.8, 1.8)
        cx, cy = tx + ux * s, ty + uy * s
        w = r.uniform(.65, .95); h = r.uniform(.75, 1.05)
        col = r.choice(["#cdd3d6", "#d8d2c2", "#a9bccb", "#c9c2b4", "#b4c0ae"])
        top = z0 + 2.18
        m.quad("fabric", (cx - ux * w / 2, cy - uy * w / 2, top - h),
               (cx + ux * w / 2, cy + uy * w / 2, top - h),
               (cx + ux * w / 2, cy + uy * w / 2, top),
               (cx - ux * w / 2, cy - uy * w / 2, top), color=col)
        m.quad("fabric", (cx + ux * w / 2, cy + uy * w / 2, top - h),
               (cx - ux * w / 2, cy - uy * w / 2, top - h),
               (cx - ux * w / 2, cy - uy * w / 2, top),
               (cx + ux * w / 2, cy + uy * w / 2, top), color=col)

def _garden_fence(m, ring, h=1.15):
    """low wooden picket fence 2.5 m outside the house, gate gap on the street side"""
    cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
    out = []
    for px, py in ring:
        vx, vy = px - cx, py - cy
        L = math.hypot(vx, vy) or 1.0
        out.append((px + vx / L * 2.5, py + vy / L * 2.5))
    n = len(out)
    for i in range(n):
        x1, y1 = out[i]; x2, y2 = out[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        if L < .01: continue
        ns = max(1, int(round(L / 1.6)))
        for k in range(ns):
            t0, t1 = k / ns, (k + 1) / ns
            ax, ay = x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0
            bx, by = x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1
            if k % 2 == 0:
                m.box("wood", (ax, ay, _z(ax, ay) + .55), (.08, .08, 1.3), color="#6f6046")
            if roads.in_lane((ax + bx) / 2, (ay + by) / 2, .5): continue
            z0 = _z(ax, ay) - .1
            z1 = _z(bx, by) - .1 + h
            m.quad("wood", (ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1), color="#8a7a5c")
            m.quad("wood", (bx, by, z0), (ax, ay, z0), (ax, ay, z1), (bx, by, z1), color="#8a7a5c")

def build(cell, m, lod):
    rot = math.degrees(math.atan2(_DIR[1], _DIR[0]))
    for t in _LINES:
        tx = _ROW[0][0] + _DIR[0] * t + _NRM[0] * _OFF
        ty = _ROW[0][1] + _DIR[1] * t + _NRM[1] * _OFF
        if roads.in_lane(tx, ty, .5): continue
        _clothesline(m, tx, ty, rot)
    # transformer cabinet (МКТП) by the pylon: green box on a plinth
    tx, ty = TRANSF
    z0 = _z(tx, ty)
    m.box("concrete", (tx, ty, z0 + .1), (1.7, .9, .2))
    m.box("metal", (tx, ty, z0 + .9), (1.5, .75, 1.4), color="#7d8b74")
    m.box("metal_dark", (tx, ty, z0 + 1.63), (1.6, .85, .08), color="#5f666b")
    _garden_fence(m, HOUSE)

def place(cell):
    z = lambda x, y: float(ground(x, y))
    # bench and bin at the бл. 171 entrance by the service road
    yield "furniture/bench", 9572.0, -2427.0, z(9572.0, -2427.0), 305.0, 1.0
    yield "furniture/bin_steel", 9573.0, -2423.5, z(9573.0, -2423.5), 125.0, 1.0