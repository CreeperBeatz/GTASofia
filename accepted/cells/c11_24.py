"""c11_24: бл. 317А / 319 / 320 and the Billa at the Цар Иван Александър bend.

Paved entrance paths from the panel stacks to the street, a paved forecourt in front
of the Billa with planters, a gravel apron at the old garage row, and the small
playground mapped at 572.7, 3236.2 (sand bed, set, bench, bin). Everything is clipped
to free ground: nothing stands in a traffic lane or inside a building.
"""
import math
import shapely
from shapely.geometry import Point, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit, roads

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0, "playground": .06}

# ids that get entrance paths from their road-side walls
_PANELS = ("w167325714", "w167325715", "w167325722", "w208567380")
_BILLA = "w208567382"
_GARAGE = "w1454496704"
_PLAY = (572.7, 3236.2)          # mapped playground point
_PLAY_R = 5.5


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial", "parking"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _road_edges(bid, dmax=8.0, lmin=8.0):
    """(mx, my, nx, ny, L) of the building's long walls that face a road, outward normals."""
    b = D.by_id[bid]
    R = b.ring; E = {e["i"]: e for e in b.edges}
    cx = sum(p[0] for p in R) / len(R); cy = sum(p[1] for p in R) / len(R)
    out = []
    for i in range(len(R)):
        e = E.get(i)
        if e is None: continue
        d = e.get("road_dist")
        p, q = R[i], R[(i + 1) % len(R)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if d is None or d > dmax or L < lmin: continue
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L          # ring is ccw: outward
        if nx * (mx - cx) + ny * (my - cy) < 0: nx, ny = -nx, -ny
        out.append((mx, my, nx, ny, L))
    return out


def _strip(m, free, mx, my, nx, ny, length, width):
    """a paved strip `width` wide running `length` m out from the wall face"""
    tx, ty = -ny, nx
    x0, y0 = mx + nx * .3, my + ny * .3
    quad = [(x0 + tx * width / 2, y0 + ty * width / 2),
            (x0 + nx * length + tx * width / 2, y0 + ny * length + ty * width / 2),
            (x0 + nx * length - tx * width / 2, y0 + ny * length - ty * width / 2),
            (x0 - tx * width / 2, y0 - ty * width / 2)]
    poly = shapely.Polygon(quad).intersection(free)
    if poly.is_empty or poly.area < 6: return
    m.drape("paving", poly, .13, 2.0)


def _planter(m, sf, x, y, ang):
    if _cls(sf, x, y) in (None,) + _BLOCK or roads.in_lane(x, y, .5): return
    z = ground(x, y) + .13
    kit.add(m, "prop/planter", 0, pos=(x, y, z), rot=ang)


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)

    # ---- entrance paths from the panel stacks and the brick block to the street
    for bid in _PANELS:
        for mx, my, nx, ny, L in _road_edges(bid):
            _strip(m, free, mx, my, nx, ny, 8.0, 2.2)

    # ---- Billa forecourt: a paved band along its two street walls, planters and a bin
    fore = []
    for mx, my, nx, ny, L in _road_edges(_BILLA, dmax=14.0, lmin=15.0):
        _strip(m, free, mx, my, nx, ny, 5.0, min(L - 2, 20.0))
        fore.append((mx, my, nx, ny))
    for mx, my, nx, ny in fore:
        tx, ty = -ny, nx
        for s in (-1, 1):
            _planter(m, sf, mx + nx * 2.2 + tx * s * 3.2, my + ny * 2.2 + ty * s * 3.2,
                     math.degrees(math.atan2(ny, nx)))

    # ---- garages: gravel apron in front
    b = D.by_id[_GARAGE]
    apron = b.poly().buffer(3.5).difference(b.poly().buffer(.2)).intersection(free)
    if not apron.is_empty and apron.area > 15:
        m.drape("gravel", apron, .08, 2.5)

    # ---- the small playground: a pale sand bed (equipment goes in place()).
    # dz .12 keeps it clearly above the grass tessellation, like a raked bed.
    pad = Point(_PLAY).buffer(_PLAY_R, 16).intersection(free)
    if not pad.is_empty and pad.area > 30:
        m.drape("sand", pad, .12, 3.0, color="#dde1de")


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and not roads.in_lane(x, y, .3) \
            and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    out = []
    # ---- playground set on its sand bed
    pad = Point(_PLAY).buffer(_PLAY_R - .8, 16)
    r = rng("c11_24", "play")
    for nm, dx, dy in (("furniture/swing", -1.4, -1.2), ("furniture/slide", 1.8, 1.4),
                       ("furniture/spring_rider", -.4, 2.2)):
        x, y = _PLAY[0] + dx, _PLAY[1] + dy
        if pad.contains(Point(x, y)) and ok(x, y, ("grass", "yard", "bare", "playground")):
            out.append((nm, x, y, z(x, y), r.uniform(0, 360), .95))
    # a bench and a bin at its edge
    for nm, x, y, rot in (("furniture/bench", _PLAY[0] - 4.6, _PLAY[1] + 1.2, 15),
                          ("furniture/bin_steel", _PLAY[0] + 3.6, _PLAY[1] - 3.4, 0)):
        if ok(x, y):
            out.append((nm, x, y, z(x, y), rot, 1.0))
    # ---- a bin beside each panel entrance path
    for bid in _PANELS:
        for mx, my, nx, ny, L in _road_edges(bid):
            tx, ty = -ny, nx
            x, y = mx + nx * 2.2 + tx * 1.6, my + ny * 2.2 + ty * 1.6
            if ok(x, y, ("pavement", "path_paved", "grass", "yard", "bare")):
                out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
                break                                # one bin per wall, not per metre
    # ---- bike rack by the Billa doors
    for mx, my, nx, ny, L in _road_edges(_BILLA, dmax=14.0, lmin=15.0):
        tx, ty = -ny, nx
        x, y = mx + nx * 3.4 + tx * 5.0, my + ny * 3.4 + ty * 5.0
        if ok(x, y, ("pavement", "path_paved")):
            out.append(("furniture/bike_rack", x, y, z(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
            break
    return out