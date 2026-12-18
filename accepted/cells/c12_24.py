"""c12_24: the university-side blocks — бл. 321 / 327, the 15-floor tower with
shops at its base, the two street shops on Цар Иван Александър and the school
at the north end under its deep entrance canopy.

Adds what the map can't know: paved entrance paths from each panel and the
shop doors to the pavement, a wide paved strip along the tower's shop wall,
and the school forecourt aprons under the canopy. All paving is clipped to
free ground: nothing crosses a traffic lane or a building.

The bus stops, container sites, lamps and parked cars are modules' work; this
file adds no duplicates.
"""
import math
import shapely
from shapely.geometry import Point
from ks import D, ground, rng, surfaces, cell_box, kit, roads

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0, "playground": .06}

# buildings that get entrance paths / aprons from their road-side walls
_PANELS = ("w167325727", "w167325734")        # бл. 321, 327
_SHOPS = ("w315990257", "w863623762")         # street shops on Цар Иван Александър
_TOWER = "w167325313"                         # 15 floors, shop strip at the base
_SCHOOL = "w167324860"                        # school under its canopy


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
    # the tower's shop door opens onto a mapped car park; paths may cross it
    park = sf.get("parking")
    allowed = free if park is None or park.is_empty else shapely.union_all([free, park])
    shapely.prepare(free); shapely.prepare(allowed)
    return sf, free, allowed


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _road_edges(bid, dmax=8.0, lmin=8.0, south=False):
    """(mx, my, nx, ny, L) of the building's long walls that face a road, outward normals.
    `south` walls with no road_dist at all also count if they face south (the tower's
    shop door opens onto the mapped car park, not onto a road)."""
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
        if L < lmin: continue
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L          # ring is ccw: outward
        if nx * (mx - cx) + ny * (my - cy) < 0: nx, ny = -nx, -ny
        if d is None:
            if not (south and ny < -.3): continue
        elif d > dmax: continue
        out.append((mx, my, nx, ny, L))
    return out


def _strip(m, allowed, mx, my, nx, ny, length, width):
    """a paved strip `width` wide running `length` m out from the wall face"""
    tx, ty = -ny, nx
    x0, y0 = mx + nx * .3, my + ny * .3
    quad = [(x0 + tx * width / 2, y0 + ty * width / 2),
            (x0 + nx * length + tx * width / 2, y0 + ny * length + ty * width / 2),
            (x0 + nx * length - tx * width / 2, y0 + ny * length - ty * width / 2),
            (x0 - tx * width / 2, y0 - ty * width / 2)]
    poly = shapely.Polygon(quad).intersection(allowed)
    if poly.is_empty or poly.area < 6: return
    m.drape("paving", poly, .13, 2.0)


def build(cell, m, lod):
    if lod > 0: return
    sf, free, allowed = _site(cell)

    # ---- entrance paths from the two panels to Цар Иван Александър
    for bid in _PANELS:
        for mx, my, nx, ny, L in _road_edges(bid):
            _strip(m, allowed, mx, my, nx, ny, 8.0, 2.2)

    # ---- short aprons at the two street shops
    for bid in _SHOPS:
        for mx, my, nx, ny, L in _road_edges(bid, dmax=6.0, lmin=6.0)[:1]:
            _strip(m, allowed, mx, my, nx, ny, 4.0, min(L - 2, 8.0))

    # ---- the tower: a paved strip along the south shop walls (the door at
    #      edge 8 has no road_dist — the mapped car park lies in between)
    for mx, my, nx, ny, L in _road_edges(_TOWER, dmax=12.0, lmin=8.0, south=True):
        _strip(m, allowed, mx, my, nx, ny, 9.0, 5.0)

    # ---- the school: aprons under the south canopy and at the east opening
    for mx, my, nx, ny, L in _road_edges(_SCHOOL, dmax=11.0, lmin=12.0)[:2]:
        _strip(m, allowed, mx, my, nx, ny, 8.0, 4.5)


def place(cell):
    sf, free, _allowed = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and not roads.in_lane(x, y, .3) \
            and (want is None or c in want)
    def z(x, y):
        return float(ground(x, y)) + _DZ.get(_cls(sf, x, y) or "", 0.0)
    out = []
    def add(nm, x, y, rot=0.0, sc=1.0):
        if ok(x, y): out.append((nm, x, y, z(x, y), rot, sc))

    # ---- the school forecourt: benches in the canopy shade, a fountain,
    #      bike racks and a bin along the apron
    ed = _road_edges(_SCHOOL, dmax=11.0, lmin=12.0)
    if ed:
        mx, my, nx, ny, L = ed[0]
        tx, ty = -ny, nx
        rot = math.degrees(math.atan2(ny, nx))
        for t in (-3.0, 0.0, 3.0):
            add("furniture/bench_iron", mx + nx * 3.4 + tx * t, my + ny * 3.4 + ty * t, rot)
        add("furniture/drinking_fountain", mx + nx * 3.0 + tx * 6.5, my + ny * 3.0 + ty * 6.5, rot)
        add("furniture/bike_rack", mx + nx * 2.6 + tx * 9.5, my + ny * 2.6 + ty * 9.5, rot)
        add("furniture/bike_rack", mx + nx * 2.6 - tx * 9.5, my + ny * 2.6 - ty * 9.5, rot)
        add("furniture/bin_steel", mx + nx * 2.0 + tx * 5.5, my + ny * 2.0 + ty * 5.5, rot)
    if len(ed) > 1:
        mx, my, nx, ny, L = ed[1]
        add("furniture/bin_steel", mx + nx * 2.0, my + ny * 2.0,
            math.degrees(math.atan2(ny, nx)))

    # ---- the tower strip: two benches and a bin by the shop door
    ed = _road_edges(_TOWER, dmax=12.0, lmin=8.0, south=True)
    if ed:
        mx, my, nx, ny, L = ed[0]
        tx, ty = -ny, nx
        rot = math.degrees(math.atan2(ny, nx))
        for t in (-4.0, 4.0):
            add("furniture/bench_iron", mx + nx * 2.6 + tx * t, my + ny * 2.6 + ty * t, rot)
        add("furniture/bin_steel", mx + nx * 2.0 + tx * 7.0, my + ny * 2.0 + ty * 7.0, rot)

    # ---- a bin beside each panel entrance
    for bid in _PANELS:
        for mx, my, nx, ny, L in _road_edges(bid):
            tx, ty = -ny, nx
            x, y = mx + nx * 2.2 + tx * 1.6, my + ny * 2.2 + ty * 1.6
            if ok(x, y, ("pavement", "path_paved", "grass", "yard", "bare")):
                out.append(("furniture/bin_steel", x, y, z(x, y), 0, 1.0))
                break
    return out