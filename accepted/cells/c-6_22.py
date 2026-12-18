"""c-6_22: houses along the old Стубела canal and a service lane on the west edge.
What the generic modules leave empty here: the canal swale itself (dry grass banks over a dark
soil bed), worn dirt footpaths from the doors to the lanes, gravel in front of the warehouse,
clothes lines and firewood in the yards, kitchen gardens by the south houses, one bench on the
pavement by the north street. All heights from ground(x, y); nothing in a traffic lane or inside
a building."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

SOIL, GRAVEL, WOODC = "soil", "gravel", "#6e5f4e"


def _clip(g, cell):
    return g.intersection(sbox(*D.cells[cell]["bounds"]))


def _hard(sf):
    return unary_union([sf[k] for k in ("carriageway", "pavement", "path_paved", "path_unpaved", "cycleway", "parking") if k in sf and not sf[k].is_empty])


def _door_point(b):
    """Point 1.2 m in front of the wall that most likely faces the street."""
    e = b.main_edge()
    i = e["i"]; p, q = b.ring[i], b.ring[(i + 1) % len(b.ring)]
    nx, ny = e["normal"]
    return ((p[0] + q[0]) / 2 + nx * 1.2, (p[1] + q[1]) / 2 + ny * 1.2)


def _worn_path(m, cell, P, T, r, w=None, cut=None, mat=SOIL):
    """One worn dirt footpath P -> T with a slight corner cut, laid on the terrain."""
    dx, dy = T[0] - P[0], T[1] - P[1]
    L = math.hypot(dx, dy)
    if L < 2 or L > 120: return
    k = r.uniform(-.14, .14)
    mid = ((P[0] + T[0]) / 2 - dy / L * k * L, (P[1] + T[1]) / 2 + dx / L * k * L)
    g = _clip(LineString([P, mid, T]).buffer((w or r.uniform(.8, 1.2)) / 2, cap_style=1, join_style=1), cell)
    if cut is not None: g = g.difference(cut)
    if g.is_empty: return
    m.drape(mat, g, .09, 2.0)


def _clothes(m, x, y, ang, L=5.5, h=1.8):
    """Two steel poles and a sagging line with two cloths, in the open, away from walls."""
    z = ground(x, y); ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    px, py = x + ca * L, y + sa * L; gz = ground(px, py)
    for a, b_, zz in ((x, y, z), (px, py, gz)):
        m.tube("metal", [(a, b_, zz - .05), (a, b_, zz + h)], .03, 5, "#8f9294")
    m.tube("rail", [(x, y, z + h - .04), ((x + px) / 2, (y + py) / 2, (z + gz) / 2 + h - .18), (px, py, gz + h - .04)], .013, 3, "#b9babc")
    for t, col in ((.32, "#d8d4c6"), (.58, "#77828c")):
        cx, cy = x + ca * L * t, y + sa * L * t
        cz = ground(cx, cy) + h - .22
        m.quad("fabric", (cx - sa * .42, cy + ca * .42, cz), (cx + sa * .42, cy - ca * .42, cz),
               (cx + sa * .40, cy - ca * .40, cz - .82), (cx - sa * .40, cy + ca * .40, cz - .82), col)


def _woodpile(m, x, y, ang=0):
    """Firewood: logs stacked across the pile, ends showing, under a small tin hood."""
    z = ground(x, y); ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    rr = .105
    for row, n in ((0, 5), (1, 4), (2, 3)):                        # pyramid, ends toward the viewer
        for k in range(n):
            o = (k - (n - 1) / 2) * (rr * 2 + .015)
            cx, cy = x - sa * o, y + ca * o
            cz = z + rr + row * rr * 1.9
            m.tube("wood", [(cx - ca * .8, cy - sa * .8, cz), (cx + ca * .8, cy + sa * .8, cz)], rr, 7, "#8a7a62" if row else "#7a6a56")
    for s in (-1, 1):                                             # two posts carrying the hood
        m.box("wood", (x + s * ca * .7, y + s * sa * .7, z + .55), (.08, .08, 1.1), ang, WOODC)
    m.quad("roof_metal", (x - ca * 1.0 - sa * .55, y - sa * 1.0 + ca * .55, z + 1.06), (x + ca * 1.0 - sa * .55, y + sa * 1.0 + ca * .55, z + 1.06),
           (x + ca * 1.0 + sa * .55, y + sa * 1.0 - ca * .55, z + 1.16), (x - ca * 1.0 + sa * .55, y - sa * 1.0 - ca * .55, z + 1.16), "#7d8288")


def _garden(m, x, y, ang, L=2.6, W=1.0, r=None):
    """A kitchen garden bed: dark soil, low wooden edging standing 30 cm out, a few plants."""
    z = ground(x, y); ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    c = [(x - ca * L / 2 - sa * W / 2, y - sa * L / 2 + ca * W / 2), (x + ca * L / 2 - sa * W / 2, y + sa * L / 2 + ca * W / 2),
         (x + ca * L / 2 + sa * W / 2, y + sa * L / 2 - ca * W / 2), (x - ca * L / 2 + sa * W / 2, y - sa * L / 2 - ca * W / 2)]
    m.drape("soil", Polygon(c), .15, 1.0)
    for i in range(4):
        p, q = c[i], c[(i + 1) % 4]
        m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, ground(*p) + .16), (math.dist(p, q) + .06, .07, .34), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), "#8a7a62")
    r = r or rng(x, y)
    for k in range(4):                                             # cabbages / beans in two rows
        t = .22 + k * .19
        for s in (-.22, .22):
            px, py = x + ca * L * (t - .5) - sa * W * s, y + sa * L * (t - .5) + ca * W * s
            pz = ground(px, py) + .15
            m.revolve("grass", [(0, 0), (.13, .02), (.15, .09), (.09, .17), (0, .19)], (px, py, pz), 7, color="#4d6b39")


def _canal(cell):
    """The Стубела as it crosses this cell: a clipped LineString, or None."""
    for l in D.lines:
        if l.get("tags", {}).get("name") == "Стубела":
            g = _clip(LineString(l["pts"]), cell)
            if not g.is_empty: return g
    return None


def build(cell, m, lod):
    if lod: return                                            # far view: the grass reads the same
    r = rng(cell, "details")
    sf = surfaces(cell)
    hard = _hard(sf)
    houses = D.in_cell("buildings", cell)
    hpoly = unary_union([b.poly() for b in houses])
    canal = _canal(cell)
    swale = None
    if canal is not None:                                     # dry grass banks over a dark soil bed
        swale = canal.buffer(2.0, cap_style=1, join_style=1).difference(unary_union([hard, hpoly]))
        if not swale.is_empty:
            m.drape("grass_dry", swale, .085, 2.0)
            bed = canal.buffer(.8, cap_style=1, join_style=1).difference(unary_union([hard, hpoly]))
            if not bed.is_empty: m.drape("soil", bed, .105, 2.0)
    cut = unary_union([hard, hpoly] + ([swale] if swale is not None and not swale.is_empty else []))
    # --- worn footpaths: door -> nearest hard surface, over grass and yard only
    bp = hard.boundary
    for b in houses:
        P = _door_point(b)
        T = bp.interpolate(bp.project(Point(P))).coords[0]
        _worn_path(m, cell, P, T, r, cut=cut)
    # --- gravel in front of the warehouse door
    w = D.by_id.get("w399748117")
    if w is not None:
        P = _door_point(w)
        T = bp.interpolate(bp.project(Point(P))).coords[0]
        _worn_path(m, cell, P, T, r, w=3.0, cut=cut, mat=GRAVEL)
    # --- yard life
    _clothes(m, -2963, 2879, 95)
    _clothes(m, -2950, 2930, 19)
    _woodpile(m, -2982, 2978, 0)
    _woodpile(m, -2960.5, 2886, 90)
    for k in range(3):
        _garden(m, -2972 + k * 1.7, 2880, 90)


def place(cell):
    """A bench on the pavement where the north street bends, clear of the lane."""
    x, y = -2914.7, 2988.2
    yield "furniture/bench", x, y, ground(x, y) + .13, 228, 1.0