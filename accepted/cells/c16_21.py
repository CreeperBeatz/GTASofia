"""c16_21 Centre / Vazrazhdane — the old Krasno Polyana core crossed by Пиротска.

Cell-specific pieces the archetypes and ground modules cannot know about:
  * galvanised construction hoarding on the corner plot (landuse=construction) by the
    start of Овче поле, panels dropped where the carriageway would run through them;
  * clothes lines with a bit of laundry in two backyards of the 1920s-30s village
    houses (Българска морава 79-85 block, south-west of the cell);
  * place(): museum info board, a bench + bin at the Пиротска/Брегалница corner,
    and the kindergarten's backyard playground strip along the north cell edge.
"""
import math

import shapely
from ks import D, ground, rng, roads, surfaces

# ---------------------------------------------------------------- construction hoarding
FENCE_H = 2.1          # panel height, m
FENCE_W = 2.0          # panel width, m
GATE = (1416.0, 2600.4)   # opening in the south edge (towards бул. Тодор Александров side)
GATE_R = 1.7           # half width of the opening
PANEL_COLS = ("#6e757b", "#7a8187", "#646b71", "#737a80", "#7f7466")   # dusty galvanised, one rusty sheet


def _hoarding_panel(m, x0, y0, x1, y1, lod, col):
    """One sheet of hoarding from (x0,y0) to (x1,y1), sitting on the terrain."""
    z = ground((x0 + x1) / 2, (y0 + y1) / 2) - .05
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < .3: return
    t = .04
    if abs(dx) >= abs(dy):                      # runs east-west
        m.box("metal", ((x0 + x1) / 2, y0, z + FENCE_H / 2), (L, t, FENCE_H), color=col, bottom=False)
        if lod == 0:                            # posts at the joints
            for px in (x0, x1):
                m.box("metal_dark", (px, y0, z + (FENCE_H + .15) / 2), (.07, .07, FENCE_H + .15), color="#565c61", bottom=False)
    else:                                       # runs north-south
        m.box("metal", (x0, (y0 + y1) / 2, z + FENCE_H / 2), (t, L, FENCE_H), color=col, bottom=False)
        if lod == 0:
            for py in (y0, y1):
                m.box("metal_dark", (x0, py, z + (FENCE_H + .15) / 2), (.07, .07, FENCE_H + .15), color="#565c61", bottom=False)


def _hoarding(cell, m, lod):
    """Panels along the clipped construction plot; nothing inside a traffic lane."""
    a = [r for r in D.in_cell("areas", cell) if r.get("kind") == "landuse=construction" or r.get("tags", {}).get("landuse") == "construction"]
    if not a: return
    box = shapely.box(*[v for v in __import__("ks").cell_box(cell).bounds])
    poly = shapely.Polygon(a[0]["ring"]).intersection(box)
    if poly.is_empty: return
    r = rng(cell, "hoarding")
    ring = poly.exterior
    if poly.geom_type == "MultiPolygon":
        ring = max(poly.geoms, key=lambda g: g.area).exterior
    pts = list(ring.coords)
    for i in range(len(pts) - 1):
        p0, p1 = shapely.Point(*pts[i]), shapely.Point(*pts[i + 1])
        L = p0.distance(p1)
        if L < FENCE_W: continue
        n = max(1, round(L / FENCE_W))
        lerp = lambda u: (p0.x + (p1.x - p0.x) * u, p0.y + (p1.y - p0.y) * u)
        for k in range(n):
            ax, ay = lerp(k / n); bx, by = lerp((k + 1) / n)
            a0, a1 = shapely.Point(ax, ay), shapely.Point(bx, by)
            cx, cy = (ax + bx) / 2, (ay + by) / 2
            if roads.in_lane(cx, cy, .35): continue                       # the Овче pole carriageway crosses the corner
            if math.dist((cx, cy), GATE) < GATE_R: continue               # gate opening on the south edge
            _hoarding_panel(m, a0.x, a0.y, a1.x, a1.y, lod, r.choice(PANEL_COLS))


# ---------------------------------------------------------------- village clothes lines
LINES = (((1441.0, 2617.0), (1449.0, 2617.0)),      # backyards of Морава 79А / 81
         ((1451.0, 2654.0), (1458.0, 2654.0)))      # between Морава 83 (hospital) and the house to the south
LAUNDRY = ("#c9c5bc", "#a3b3bd", "#b5a89e", "#aab2a4", "#c2b8c0")


def _clothes_line(m, p, q, lod):
    x0, y0 = p; x1, y1 = q
    z0 = ground(x0, y0); z1 = ground(x1, y1)
    for (x, y, z) in ((x0, y0, z0), (x1, y1, z1)):
        m.tube("wood", [(x, y, z - .1), (x, y, z + 2.15)], .045, 5, "#8a7a62")
    n = 5 if lod == 0 else 2
    top = [(x0 + (x1 - x0) * i / (n - 1), y0 + (y1 - y0) * i / (n - 1), z0 + (z1 - z0) * i / (n - 1) + 2.1 - (.12 * math.sin(math.pi * i / (n - 1)) if n > 2 else 0)) for i in range(n)]
    m.tube("metal_dark", top, .013, 4, "#4c4e50")
    if lod == 0:                                   # a few sheets of laundry, muted colours
        r = rng(round(x0), round(y0), "laundry")
        for k in range(3):
            u = .18 + k * .3 + r.uniform(-.06, .06)
            lx = x0 + (x1 - x0) * u; ly = y0 + (y1 - y0) * u
            lz = z0 + (z1 - z0) * u + 2.08 - .12 * math.sin(math.pi * u)
            w = r.uniform(.7, .95); h = r.uniform(.9, 1.25)
            ang = math.atan2(y1 - y0, x1 - x0)
            ox, oy = math.cos(ang) * w / 2, math.sin(ang) * w / 2
            col = r.choice(LAUNDRY)
            p1, p2 = (lx - ox, ly - oy, lz), (lx + ox, ly + oy, lz)
            p3, p4 = (lx + ox * .9, ly + oy * .9, lz - h), (lx - ox * .9, ly - oy * .9, lz - h)
            m.quad("fabric", p1, p2, p3, p4, color=col)
            m.quad("fabric", p4, p3, p2, p1, color=col)      # seen from both sides of the line


# ---------------------------------------------------------------- the cell
def build(cell, m, lod):
    if lod > 1: return
    _hoarding(cell, m, lod)
    if lod == 0:
        for p, q in LINES: _clothes_line(m, p, q, lod)


def place(cell):
    z = lambda x, y, dz=0.0: ground(x, y) + dz
    # house-museum of Христо Смирненски (Овче поле 116): info board in the front strip by Овче поле
    yield "furniture/info_board", 1440.5, 2764.2, z(1440.5, 2764.2), 180.0, 1.0
    # corner of Пиротска and Брегалница: a bench for the tram/crossing crowd, + a bin
    yield "furniture/bench", 1578.0, 2698.0, z(1578.0, 2698.0, .13), 225.0, 1.0
    yield "furniture/bin_steel", 1579.6, 2698.6, z(1579.6, 2698.6, .13), 0.0, 1.0
    # kindergarten (Овче поле 123) backyard strip along the north cell edge
    yield "furniture/swing", 1408.0, 2796.8, z(1408.0, 2796.8), 180.0, 1.0
    yield "furniture/slide", 1414.0, 2796.8, z(1414.0, 2796.8), 0.0, 1.0
    yield "furniture/climbing_frame", 1419.5, 2796.6, z(1419.5, 2796.6), 90.0, 1.0