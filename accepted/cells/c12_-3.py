"""c12_-3 — Manastirski livadi north-east, west part: the village row on Acad. Georgi
Nadjakov (1980s 5-7fl co-ops + old detached houses), blocks 86-111 on 412-та/413-та
(2003-2010) and the Boyanska bara wood in the north-west corner with the stream in it.

build(): the stream as bank + water ribbons clipped to the wood, a trail from the service
road into the wood, and worn dirt paths along the Nadjakov row and between the blocks.
place(): benches and a picnic table the map data does not carry (the wood gets none).
"""
import math
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box

# the mapped waterway=stream line inside the wood (Боянска бара)
STREAM = [(598, -2121), (639, -2145), (653, -2155), (668, -2165), (679, -2174),
          (693, -2181), (704, -2186), (715, -2186), (724, -2183), (733, -2179),
          (742, -2178), (756, -2178)]
# worn paths: centre lines across open ground, width in m (clipped to what is not paved)
PATHS = [
    ([(634, -2049), (641, -2039), (648, -2030), (656, -2020), (663, -2010)], 1.8),  # Nadjakov row, east side
    ([(628, -2060), (636, -2058), (644, -2056)], 1.6),                 # village house clusters
    ([(716, -2061), (727, -2054), (736, -2046)], 1.6),                 # courtyard 88/89А/100
    ([(735, -2098), (742, -2092), (748, -2086)], 1.6),                 # block 100 front
    ([(690, -2108), (693, -2114), (695, -2122)], 1.4),                 # trail head to the wood
]
TRAIL = [(692, -2106), (696, -2118), (700, -2130), (698, -2146), (695, -2160), (693, -2172)]
TINT = ["#cfc4ae", "#c6b99f", "#d0c6b2"]
PATH_DZ = .10          # 4 cm above grass/wood (0.06), 2 cm above the terrain apron (0.08)
BANK_DZ = .10          # gravel lip around the water, 2 cm below it so it stays visible
WATER_DZ = .12         # stream lying in a shallow swale, never below ground level


def _open(cell):
    s = surfaces(cell)
    gs = [s[k] for k in ("grass", "yard", "bare", "path_unpaved", "wood")
          if s.get(k) is not None and not s.get(k).is_empty]
    return unary_union(gs) if gs else None


def _z(cell, x, y):
    """Prop standing height: +13 cm on pavement, +6 cm on grass/wood, 0 on bare ground."""
    s = surfaces(cell)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                  ("path_unpaved", .02), ("parking", .0), ("bare", .0),
                  ("grass", .06), ("yard", .06), ("wood", .06)):
        g = s.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + dz
    return ground(x, y) + .06


def build(cell, m, lod):
    r = rng(cell, "wear")
    s = surfaces(cell)
    wood = s.get("wood")
    cb = cell_box(cell).buffer(1.0)
    free = _open(cell)
    step = 2 if lod == 0 else 4
    # the stream: bank ring + water ribbon, only where the mapped wood is
    if wood is not None and not wood.is_empty:
        line = LineString(STREAM)
        bank = line.buffer(2.8, cap_style=2, join_style=1).difference(line.buffer(1.2, cap_style=2))
        bank = bank.intersection(wood).intersection(cb)
        if not bank.is_empty and bank.area > 1.0:
            m.drape("gravel", bank, BANK_DZ, step)
        water = line.buffer(1.2, cap_style=2, join_style=1).intersection(wood).intersection(cb)
        if not water.is_empty and water.area > 1.0:
            m.drape("water", water, WATER_DZ, step, "#39607c")   # deeper blue: the water material is mirror-bright
    if free is None:
        return
    # trail into the wood, worn dirt like the paths
    g = LineString(TRAIL).buffer(.8, cap_style=2, join_style=1).intersection(free).intersection(cb)
    if not g.is_empty and g.area > 1.0:
        m.drape("soil", g, PATH_DZ, step, "#c9bda6")
    for pts, w in PATHS:
        g = LineString(pts).buffer(w / 2, cap_style=2, join_style=1)
        g = g.intersection(free).intersection(cb)
        if g.is_empty or g.area < 1.0:
            continue
        m.drape("soil", g, PATH_DZ, step, r.choice(TINT))


def place(cell):
    # benches on the Nadjakov row and at the block courtyards, picnic table in the wood
    for x, y, rot in ((617, -2064, 45), (644, -2042, 225), (717, -2058, 150), (738, -2088, 180)):
        yield "furniture/bench", x, y, _z(cell, x, y), rot, 1.0
    yield "furniture/picnic_table", 688, -2172, _z(cell, 688, -2172), 25, 1.0
    for x, y in ((734, -2084), (648, -2032)):
        yield "furniture/bin_steel", x, y, _z(cell, x, y), rng(x, y, "bin").uniform(0, 360), 1.0