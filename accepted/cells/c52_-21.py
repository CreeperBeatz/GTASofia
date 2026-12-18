"""Cell c52_-21 (Gorublyane garage cooperative): the office slab, four narrow
garage rows and a shed around a service yard.  The cell lays the concrete
aprons in front of the shutter doors, a worn gravel yard between the rows,
the paved walk from the service road to the office door, footpaths to the
shed and to the house on the east lane, and a small plastered ТП substation
kiosk with a louvred steel door.  Cars back against the rows; two containers
and a bench stand by the shed and the office walk."""
import math
import shapely
from shapely.geometry import LineString
from ks import ground, rng

PAVE_Z = 0.13        # concrete / paving above terrain
UNPAVE_Z = 0.02      # worn gravel above terrain

# service road this cell hangs on (kept clear of the aprons)
SERVICE = [(8768.0, -5707.7), (8749.3, -5778.1)]

# concrete aprons in front of the shutter doors: (x0, y0, x1, y1)
APRONS = [
    (8751.3, -5717.6, 8754.7, -5708.8),    # m2875014287, doors face E
    (8759.0, -5715.5, 8763.2, -5703.6),    # m2875714290, doors face E
    (8738.6, -5709.0, 8742.4, -5695.4),    # m2874414298, door faces W
    (8774.2, -5712.9, 8778.6, -5708.6),    # m2878414289, door faces W
]
YARD = (8758.9, -5718.5, 8778.6, -5700.6)  # trampled ground between the rows

# worn footpaths
WALK = [(8767.6, -5707.2), (8767.0, -5703.6), (8766.6, -5700.7)]        # road -> office door
SHED_PATH = [(8740.5, -5680.6), (8742.2, -5684.0), (8741.6, -5687.2)]   # shed -> kiosk
HOUSE_PATH = [(8789.0, -5699.0), (8785.0, -5700.6), (8780.0, -5702.6), (8776.2, -5704.2)]

KIOSK = (8739.5, -5687.5)                  # ТП substation centre

OIL = ("#8f8b83", "#b6b2aa", "#848078")
DIRT = ("#b0a48e", "#a89c86", "#cfc4ac")


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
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
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _apron(m, box, r, fine):
    x0, y0, x1, y1 = box
    g = shapely.box(x0, y0, x1, y1)
    m.drape("concrete", g, PAVE_Z, 8, "#a9a59d")
    if not fine:
        return
    for _ in range(2):                                    # oil stains and patched pours
        cx = r.uniform(x0 + 0.4, x1 - 0.4)
        cy = r.uniform(y0 + 0.4, y1 - 0.4)
        s = r.uniform(0.3, 0.8)
        m.drape("concrete", shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7),
                PAVE_Z + 0.02, 2, r.choice(OIL))


def _kiosk(m, r):
    """Small plastered substation: louvred steel door, weathered warn plate."""
    cx, cy = KIOSK
    gz = ground(cx, cy)
    ring = [(cx - 1.15, cy - 0.85), (cx + 1.15, cy - 0.85), (cx + 1.15, cy + 0.85), (cx - 1.15, cy + 0.85)]
    m.prism("plaster", ring, gz - 0.15, gz + 2.3, color="#c9c4b4")
    m.prism("concrete_panel", [(cx - 1.3, cy - 1.0), (cx + 1.3, cy - 1.0), (cx + 1.3, cy + 1.0), (cx - 1.3, cy + 1.0)],
            gz + 2.3, gz + 2.44, color="#a5a196")
    # louvred door on the west face, 2 cm out from the wall
    x = cx - 1.17
    m.quad("metal_dark", (x, cy - 0.45, gz + 0.06), (x, cy - 0.45, gz + 1.78),
           (x, cy + 0.45, gz + 1.78), (x, cy + 0.45, gz + 0.06), "#55504a")
    for k in range(4):                                    # louvre slits
        m.box("metal", (x - 0.015, cy, gz + 1.15 + 0.16 * k), (0.05, 0.7, 0.05), 0, "#3f3b36")
    # faded yellow warn plate by the door
    m.quad("sign", (x, cy - 0.78, gz + 1.5), (x, cy - 0.78, gz + 1.78),
           (x, cy - 0.5, gz + 1.78), (x, cy - 0.5, gz + 1.5), "#c8b23e")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    for box in APRONS:
        _apron(m, box, r, fine)
    # trampled yard between the rows, kept off the service road
    road = LineString(SERVICE).buffer(2.3, cap_style=2)
    g = shapely.box(*YARD).difference(road)
    m.drape("gravel", g, UNPAVE_Z, step, "#c2b8a2")
    if fine:
        for _ in range(5):                                # darker worn patches in the yard
            cx = r.uniform(YARD[0] + 1, YARD[2] - 1)
            cy = r.uniform(YARD[1] + 1, YARD[3] - 1)
            s = r.uniform(1.0, 2.6)
            poly = shapely.box(cx - s, cy - s * 0.6, cx + s, cy + s * 0.6).difference(road)
            if not poly.is_empty and poly.area > 0.5:
                m.drape("gravel", poly, UNPAVE_Z + 0.02, 2, r.choice(DIRT))
    _ribbon(m, WALK, 1.8, "paving_slab", "#c6c2b8", PAVE_Z, step, r, fine, ("#b2aea4", "#d6d2c8"))
    _ribbon(m, SHED_PATH, 1.5, "gravel", "#c3b9a3", UNPAVE_Z, step, r, fine, DIRT)
    _ribbon(m, HOUSE_PATH, 1.5, "gravel", "#c6bca6", UNPAVE_Z, step, r, fine, DIRT)
    if fine:
        _kiosk(m, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    for n, x, y, rot in (
        # cars backed against the rows and the office walk
        ("vehicles/vaz", 8752.9, -5713.2, 0),
        ("vehicles/compact", 8761.6, -5706.0, 180),
        ("vehicles/hatch", 8762.0, -5710.5, 0),
        ("vehicles/logan", 8761.4, -5715.0, 180),
        ("vehicles/saloon", 8740.5, -5702.3, 0),
        ("vehicles/punto", 8776.4, -5710.4, 0),
        ("vehicles/wagon", 8766.0, -5703.8, 90),
        ("vehicles/suzuki", 8771.5, -5703.4, 100),
        ("vehicles/hatch5", 8787.4, -5697.6, 90),
        # shed yard and office walk
        ("furniture/container", 8734.8, -5672.5, 90),
        ("furniture/container_green", 8747.5, -5673.0, 180),
        ("furniture/bench", 8764.3, -5701.9, 90),
        ("furniture/bin_steel", 8768.9, -5701.6, 0),
        ("furniture/bin_steel", 8750.2, -5706.0, 0),
        ("lights/lamp_steel", 8731.0, -5692.0, 90),
        ("lights/lamp_steel", 8730.5, -5722.0, 90),
    ):
        yield n, x, y, ground(x, y), rot + r.uniform(-5, 5), 0.97 + 0.06 * r.random()