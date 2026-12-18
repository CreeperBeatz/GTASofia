"""Street furniture and playgrounds: benches, bins, waste containers, recycling bells,
shelters, bollards, hydrants, post boxes, bike racks, fountains, info boards, electric
cabinet, statues, picnic tables, playground sets, outdoor fitness.

Every prop is built at the origin, standing on z=0, facing +x (the way a person sitting
on it would look, or the open side of a shelter). Params: none.
"""
import math
import shapely
from shapely.ops import nearest_points
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, kit, roads
from signs import sign_uv

# ---- colours (muted, sun-faded) -------------------------------------------------
def _dusty(h, dust=.30, wear=(.95, .94, .92)):
    """sun-bleached paint: pull the colour toward its own luminance, then multiply
    a light warm wear tint, so steel and plastic sit with the faded district instead
    of reading as new toy plastic (photo 109: powder blue, dusty brick, sage)"""
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    L = .30 * r + .59 * g + .11 * b
    out = [max(0, min(255, round(255 * (c * (1 - dust) + L * dust) * w)))
           for c, w in zip((r, g, b), wear)]
    return "#%02x%02x%02x" % tuple(out)

WOOD = "#8a6a42"          # weathered brown slats
WOOD_G = "#5c6a48"        # green-painted slats
IRON = "#3e4a41"          # dark green cast iron / steel
CONC = "#a19d92"          # concrete furniture
GALV = "#90959a"          # galvanised steel
STEEL = "#71777b"         # painted grey steel
DARK = "#33363a"
BLUE = _dusty("#33608c")
RED = _dusty("#a84a36")
YELLOW = _dusty("#c0a04a")
GREEN = _dusty("#557d49")
BRONZE = "#4c4238"
GRANITE = "#8f8b86"
POLE = "#79837c"          # grey-green painted steel, like the lamp posts
CONT_G = "#5d7060"        # faded green container

# ===============================================================================
#  drawing helpers
# ===============================================================================
def _box(m, mat, c, s, color=None):
    return m.box(mat, c, s, color=color)

def _quadx(m, mat, x, y0, y1, z0, z1, color=None):
    """vertical quad in the plane x=const, facing +x"""
    return m.quad(mat, (x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1), color)

def _signx(m, x, y, z, s, key):
    """square sign from the atlas, centred (y, z), facing +x; closed steel box 2 cm behind
    (a box, not a quad: the back must be visible from the far side of the road too)"""
    uv = sign_uv(key)
    m.quad("sign", (x, y - s / 2, z - s / 2), (x, y + s / 2, z - s / 2),
           (x, y + s / 2, z + s / 2), (x, y - s / 2, z + s / 2), uv=uv)
    _box(m, "metal", (x - 0.032, y, z), (0.02, s, s), STEEL)

# ===============================================================================
#  benches
# ===============================================================================
def _kit(name, **k): return lambda m, lod: kit.add(m, "prop/" + name, lod, **k)          # real models, see ks/kit.py
bench, bench_flat, bench_iron, bench_iron_flat = _kit("seat"), _kit("seat_flat"), _kit("seat", color="#b9cfb4"), _kit("seat_flat", color="#b9cfb4")

# ===============================================================================
#  waste bins
# ===============================================================================
def _disc(m, mat, r, z, color=None, n=9):
    return m.polygon(mat, [(r * math.cos(a), r * math.sin(a)) for a in
                    [2 * math.pi * k / n for k in range(n)]], z, color=color)

def bin_steel(m, lod):
    if lod >= 2: return _box(m, "metal", (0, 0, 0.35), (0.34, 0.34, 0.7))
    prof = [(0.15, 0.0), (0.17, 0.08), (0.16, 0.58), (0.185, 0.64), (0.165, 0.70)]
    if lod == 1: prof = [prof[0], prof[2], prof[4]]
    m.revolve("metal", prof, (0, 0, 0), 9 if lod == 0 else 6, STEEL)
    if lod == 0:                                   # domed lid with a rim and a small knob
        m.revolve("metal", [(0.185, 0.64), (0.19, 0.68), (0.12, 0.73), (0.03, 0.745)], (0, 0, 0), 9, STEEL)
        m.tube("metal_dark", [(0, 0, 0.745), (0, 0, 0.78)], 0.02, 5, DARK)
    else:
        _disc(m, "flat", 0.15, 0.665, "#26282a")
    if lod == 0: m.revolve("metal_dark", [(0.185, 0.60), (0.19, 0.635)], (0, 0, 0), 9, STEEL)
    return m

def bin_stone(m, lod):
    if lod >= 2: return _box(m, "concrete", (0, 0, 0.39), (0.5, 0.5, 0.78))
    prof = [(0.24, 0.0), (0.26, 0.06), (0.225, 0.70), (0.19, 0.78)]
    if lod == 1: prof = [prof[0], prof[3]]
    m.revolve("concrete", prof, (0, 0, 0), 9 if lod == 0 else 6, "#a49e91")
    if lod == 0:                                   # steel ring and a slotted steel top
        m.revolve("metal_dark", [(0.195, 0.72), (0.20, 0.78)], (0, 0, 0), 9, STEEL)
        m.revolve("metal", [(0.19, 0.78), (0.15, 0.82), (0.02, 0.84)], (0, 0, 0), 9, STEEL)
        _disc(m, "flat", 0.10, 0.845, "#2b2d2f")
    else:
        _disc(m, "flat", 0.17, 0.775, "#2b2d2f")
    return m

# ===============================================================================
#  waste container (Sofia 1.1 m3 wheeled dumpster: galvanised or faded green,
#  rounded plan, lid with rim, pull bar, four wheels)
# ===============================================================================
def _container(m, lod, col):
    L, W = 1.36, 0.86                             # length x, width y
    if lod >= 2: return _box(m, "metal", (0, 0, 0.55), (L, W, 1.0), col)
    c = 0.16                                      # rounded corners in plan
    ring = [(L / 2 - c, -W / 2), (L / 2, -W / 2 + c), (L / 2, W / 2 - c), (L / 2 - c, W / 2),
            (-L / 2 + c, W / 2), (-L / 2, W / 2 - c), (-L / 2, -W / 2 + c), (-L / 2 + c, -W / 2)]
    if lod == 1: ring = [ring[i] for i in (0, 2, 3, 5, 6)]   # chamfer only at the ends
    m.prism("metal", ring, 0.20, 0.94, top=False, color=col)
    _box(m, "metal", (0, 0, 0.965), (L + 0.02, W + 0.02, 0.05), col)          # lid
    _box(m, "metal", (0, 0, 1.005), (L * 0.8, W * 0.8, 0.04), col)            # raised lid panel
    for sx in (-1, 1):                            # wheels on axles
        for sy in (-1, 1):
            x, y = sx * (L / 2 - 0.28), sy * (W / 2 - 0.02)
            m.tube("metal_dark", [(x, y - 0.045, 0.115), (x, y + 0.045, 0.115)], 0.115, 6 if lod == 0 else 4, DARK)
            if lod == 0:
                m.tube("metal_dark", [(x, y - sy * 0.10, 0.115), (x, y, 0.115)], 0.03, 5, STEEL)
    if lod == 0:                                  # pull bar with stand-offs on the front
        m.tube("metal_dark", [(L / 2 + 0.05, -0.20, 0.72), (L / 2 + 0.05, 0.20, 0.72)], 0.022, 5, STEEL)
        for sy in (-1, 1):
            m.tube("metal_dark", [(L / 2 - 0.01, sy * 0.20, 0.72), (L / 2 + 0.05, sy * 0.20, 0.72)], 0.022, 5, STEEL)
        for sy in (-1, 1):                        # press ribs on the sides
            m.tube("metal", [(-0.32, sy * (W / 2 - 0.01), 0.26), (-0.32, sy * (W / 2 - 0.01), 0.90)], 0.018, 4, col)
            m.tube("metal", [(0.30, sy * (W / 2 - 0.01), 0.26), (0.30, sy * (W / 2 - 0.01), 0.90)], 0.018, 4, col)
    return m

def container(m, lod):     return _container(m, lod, GALV)
def container_green(m, lod): return _container(m, lod, CONT_G)

# ===============================================================================
#  recycling bell (coloured)
# ===============================================================================
def _bell(m, lod, col):
    if lod >= 2: return _box(m, "metal", (0, 0, 0.5), (0.6, 0.6, 0.95), col)
    sides = 9 if lod == 0 else 6
    m.revolve("metal", [(0.30, 0.14), (0.31, 0.22), (0.27, 0.70), (0.25, 0.76)], (0, 0, 0), sides, GALV)
    m.revolve("plastic", [(0.27, 0.76), (0.30, 0.81), (0.19, 0.90), (0.03, 0.95)], (0, 0, 0), sides, col)
    if lod == 0:                                  # lid rim and knob
        m.revolve("metal_dark", [(0.275, 0.755), (0.28, 0.79)], (0, 0, 0), sides, STEEL)
        m.tube("metal_dark", [(0, 0, 0.95), (0, 0, 0.985)], 0.025, 5, col)
    _box(m, "metal_dark", (0, 0, 0.05), (0.34, 0.34, 0.10), STEEL)
    if lod == 0:
        for sy in (-1, 1):
            m.tube("metal_dark", [(0, sy * 0.26 - 0.03, 0.13), (0, sy * 0.26 + 0.03, 0.13)], 0.12, 6, DARK)
    return m

def bell_blue(m, lod):   return _bell(m, lod, BLUE)
def bell_green(m, lod):  return _bell(m, lod, GREEN)
def bell_yellow(m, lod): return _bell(m, lod, YELLOW)

# ===============================================================================
#  bus / tram shelter (round posts, glass with rails, bench, ad panel,
#  timetable, readable СПИРКА sign); open side +x
# ===============================================================================
def shelter(m, lod):
    L, Dp, H = 3.0, 1.25, 2.35                 # length y, depth x, height
    xf, xb = Dp / 2 - 0.06, -(Dp / 2 - 0.06)   # front / back post lines
    if lod >= 2:
        _box(m, "metal", (0, 0, H + 0.02), (Dp + 0.3, L + 0.3, 0.10), "#70767a")
        return _box(m, "glass", (xb, 0, 1.2), (0.04, L - 0.2, 2.1))
    for sx in (xf, xb):
        for sy in (-1, 1):
            m.tube("metal_dark", [(sx, sy * (L / 2 - 0.06), 0), (sx, sy * (L / 2 - 0.06), H)], 0.05, 6 if lod == 0 else 4, POLE)
    _box(m, "metal", (0, 0, H + 0.05), (Dp + 0.35, L + 0.35, 0.09), "#70767a")   # roof
    _box(m, "metal_dark", (0, 0, H - 0.02), (Dp + 0.30, L + 0.30, 0.06), "#82888c")  # roof fascia band
    _box(m, "flat", (xb, 0, 1.22), (0.05, L - 0.18, 1.95), "#cfccc3")            # back: ad panel
    _box(m, "metal_dark", (xb, 0, 2.16), (0.07, L - 0.18, 0.08), STEEL)          # top rail
    _box(m, "metal_dark", (xb, 0, 0.30), (0.07, L - 0.18, 0.08), STEEL)          # bottom rail
    for sy in (-1, 1):                                                            # side glass with rails
        _box(m, "glass", ((xf + xb) / 2 - 0.18, sy * (L / 2 - 0.03), 1.28), (Dp - 0.45, 0.03, 1.86))
        _box(m, "metal_dark", ((xf + xb) / 2 - 0.18, sy * (L / 2 - 0.03), 0.42), (Dp - 0.40, 0.06, 0.10), STEEL)
    if lod == 0:
        for sy in (-1, 1):                                                        # mullions
            _box(m, "metal_dark", (xb, sy * 0.75, 1.22), (0.06, 0.05, 1.95), STEEL)
    _box(m, "wood", (xb + 0.32, 0, 0.46), (0.38, L - 0.6, 0.05), WOOD)           # bench slats
    _box(m, "wood", (xb + 0.32, 0, 0.52), (0.05, L - 0.6, 0.04), WOOD)
    for sy in (-1, 1):
        _box(m, "metal_dark", (xb + 0.30, sy * (L / 2 - 0.55), 0.22), (0.30, 0.05, 0.44), STEEL)
    _box(m, "flat", (xb + 0.06, 0.85, 1.55), (0.03, 0.55, 0.78), "#d9d6cd")      # timetable case
    _box(m, "metal_dark", (xb + 0.075, 0.85, 1.90), (0.03, 0.58, 0.10), BLUE)    # header visor, sticks out
    if lod == 0:
        _signx(m, xf + 0.06, -(L / 2) + 0.42, 1.95, 0.42, "bus_stop")            # stop sign on the front post
    return m

# ===============================================================================
#  bus / tram stop sign on a pole (stops without a shelter)
# ===============================================================================
def bus_sign(m, lod):
    if lod >= 2: return _box(m, "metal", (0, 0, 1.3), (0.1, 0.1, 2.6), POLE)
    m.tube("metal", [(0, 0, 0), (0, 0, 2.6)], 0.04, 6 if lod == 0 else 4, POLE)
    if lod == 0:
        _signx(m, 0.05, 0, 2.15, 0.42, "bus_stop")
        _box(m, "metal_dark", (0.02, 0, 2.15), (0.06, 0.05, 0.06), STEEL)        # bracket
    else:
        _box(m, "flat", (0.045, 0, 2.15), (0.03, 0.4, 0.4), BLUE)
    return m

# ===============================================================================
#  bollards
# ===============================================================================
def bollard(m, lod):
    if lod >= 2: return _box(m, "metal", (0, 0, 0.45), (0.12, 0.12, 0.9))
    sides = 8 if lod == 0 else 5
    m.tube("metal", [(0, 0, 0), (0, 0, 0.86)], 0.055, sides, "#5a5f62")
    if lod == 0:
        m.revolve("metal", [(0.065, 0.86), (0.045, 0.93), (0.005, 0.96)], (0, 0, 0), 8, "#5a5f62")
    return m

def bollard_stone(m, lod):
    if lod >= 2: return _box(m, "concrete", (0, 0, 0.36), (0.3, 0.3, 0.72))
    prof = [(0.17, 0.0), (0.155, 0.55), (0.12, 0.68), (0.02, 0.72)]
    if lod == 1: prof = [prof[0], prof[2], prof[3]]
    m.revolve("concrete", prof, (0, 0, 0), 9 if lod == 0 else 6, "#a8a49a")
    return m

# ===============================================================================
#  fire hydrant
# ===============================================================================
hydrant = _kit("hydrant")

# ===============================================================================
#  post box
# ===============================================================================
def postbox(m, lod):
    if lod >= 2: return _box(m, "pvc", (0, 0, 0.75), (0.4, 0.36, 1.5), BLUE)
    _box(m, "concrete", (0, 0, 0.04), (0.32, 0.32, 0.08), CONC)
    _box(m, "metal_dark", (0, 0, 0.55), (0.13, 0.13, 0.95), IRON)
    _box(m, "pvc", (0, 0, 1.27), (0.42, 0.36, 0.52), BLUE)
    _box(m, "pvc", (0, 0, 1.55), (0.46, 0.40, 0.06), BLUE)
    if lod == 0:
        _quadx(m, "flat", 0.235, -0.11, 0.11, 1.34, 1.40, DARK)                  # slot (2.5 cm off head)
        _quadx(m, "flat", 0.235, -0.13, 0.13, 1.10, 1.26, "#e8e6df")             # notice
    return m

# ===============================================================================
#  bike rack (row of inverted-U hoops along y)
# ===============================================================================
def bike_rack(m, lod):
    if lod >= 2: return _box(m, "metal", (0, 0, 0.4), (0.7, 2.2, 0.8), GALV)
    sides = 5 if lod == 0 else 4
    for y in (-0.9, -0.3, 0.3, 0.9):
        pts = [(-0.35, y, 0.0), (-0.35, y, 0.55), (-0.26, y, 0.72),
               (0.26, y, 0.72), (0.35, y, 0.55), (0.35, y, 0.0)]
        if lod >= 1: pts = [pts[0], pts[2], pts[3], pts[5]]
        m.tube("metal", pts, 0.03, sides, GALV)
    return m

# ===============================================================================
#  fountains
# ===============================================================================
def fountain(m, lod):
    if lod >= 2: return _box(m, "stone", (0, 0, 0.5), (2.0, 2.0, 1.0), GRANITE)
    oct_r = [(1.05 * math.cos(a), 1.05 * math.sin(a)) for a in
             [2 * math.pi * k / 8 + math.pi / 8 for k in range(8)]]
    if lod == 1:
        m.prism("stone", oct_r, 0, 0.5, color=GRANITE)
        return m
    m.prism("stone", oct_r, 0, 0.5, color=GRANITE)
    m.polygon("water", [(q[0] * 0.86, q[1] * 0.86) for q in oct_r], 0.42, color="#4d7c94")
    m.revolve("stone", [(0.14, 0.5), (0.10, 0.8), (0.09, 1.05)], (0, 0, 0), 8, GRANITE)
    m.revolve("stone", [(0.42, 1.05), (0.40, 1.13), (0.12, 1.21), (0.04, 1.23)], (0, 0, 0), 10, GRANITE)
    return m

def drinking_fountain(m, lod):
    if lod >= 2: return _box(m, "metal", (0, 0, 0.45), (0.24, 0.24, 0.9), STEEL)
    _box(m, "metal", (0, 0, 0.40), (0.20, 0.24, 0.80), STEEL)
    m.revolve("metal", [(0.15, 0.80), (0.16, 0.87), (0.05, 0.91), (0.02, 0.92)], (0, 0, 0), 8, GALV)
    if lod == 0:
        m.tube("metal", [(0.11, 0, 0.91), (0.11, 0, 0.98)], 0.012, 5, GALV)
        _box(m, "plastic", (-0.11, 0, 0.72), (0.03, 0.06, 0.06), GREEN)
    return m

# ===============================================================================
#  info board
# ===============================================================================
def info_board(m, lod):
    if lod >= 2: return _box(m, "flat", (0, 0, 1.3), (0.1, 1.3, 1.2), "#cfccc3")
    for sy in (-1, 1):
        m.tube("metal_dark", [(0, sy * 0.55, 0), (0, sy * 0.55, 0.95)], 0.045, 6, STEEL)
    _box(m, "metal_dark", (-0.01, 0, 1.42), (0.05, 1.40, 1.06), STEEL)
    _box(m, "flat", (0.045, 0, 1.42), (0.03, 1.30, 0.96), "#cfccc3")
    _box(m, "metal", (0.0, 0, 1.99), (0.20, 1.46, 0.04), "#70767a")
    if lod == 0:
        _quadx(m, "flat", 0.085, -0.58, 0.58, 1.72, 1.86, BLUE)                  # header band (2.5 cm off board)
        _quadx(m, "flat", 0.085, -0.58, 0.05, 1.05, 1.62, "#b9b6ad")             # map area
        _quadx(m, "flat", 0.085, 0.12, 0.58, 1.05, 1.62, "#c4c1b8")              # text area
    return m

# ===============================================================================
#  electric cabinet
# ===============================================================================
cabinet, cabinet_s, block, trashbag = _kit("cabinet"), _kit("cabinet_s"), _kit("block"), _kit("trashbag")

# ===============================================================================
#  statue: slender bronze figure on a low wide slab plinth (photo 103)
# ===============================================================================
def statue(m, lod):
    if lod >= 2:
        _box(m, "stone", (0, 0, 0.08), (1.6, 1.1, 0.16), GRANITE)
        return _box(m, "metal_dark", (0, 0, 1.15), (0.24, 0.40, 1.6), BRONZE)
    _box(m, "stone", (0, 0, 0.08), (1.60, 1.10, 0.16), GRANITE)                  # low wide slab
    _box(m, "stone", (0, 0, 0.23), (1.30, 0.86, 0.14), "#98948c")                # second step
    _box(m, "flat", (0.685, 0, 0.225), (0.03, 0.34, 0.13), "#6e6248")            # plaque, 2 cm off face
    if lod == 1:
        return _box(m, "metal_dark", (0, 0, 1.16), (0.24, 0.40, 1.62), BRONZE)
    zt = 0.30                                                                    # figure stands on step
    _box(m, "metal_dark", (0.0, 0, zt + 0.39), (0.17, 0.36, 0.78), BRONZE)       # legs
    _box(m, "metal_dark", (0.01, 0, zt + 1.09), (0.25, 0.42, 0.62), BRONZE)      # torso / coat
    _box(m, "metal_dark", (0.15, 0.10, zt + 0.98), (0.09, 0.09, 0.52), BRONZE)   # arm at side
    _box(m, "metal_dark", (0.02, 0, zt + 1.51), (0.18, 0.20, 0.24), BRONZE)      # head
    return m

# ===============================================================================
#  picnic table
# ===============================================================================
picnic_table = _kit("picnic")

# ===============================================================================
#  playground equipment (round tubes, muted photo colours)
# ===============================================================================
PC_R, PC_B, PC_Y, PC_G = (_dusty("#a5573f", .30), _dusty("#6b92ad", .30),
                          _dusty("#c2a355", .30), _dusty("#5f7d4e", .30))

def swing(m, lod):
    H, half = 2.1, 1.05                        # crossbar height, A-frame spread in y
    if lod >= 2:
        return _box(m, "wood", (0, 0, 1.0), (1.6, 2 * half, 2.0), WOOD)
    sides = 6 if lod == 0 else 4
    for sy in (-1, 1):                          # warm wooden A-frames (photo 064)
        y = sy * half
        m.tube("wood", [(-0.72, y, 0), (0, y, H)], 0.06, sides, WOOD)
        m.tube("wood", [(0.72, y, 0), (0, y, H)], 0.06, sides, WOOD)
        if lod == 0:
            m.tube("wood", [(-0.42, y, 0.72), (0.42, y, 0.72)], 0.045, sides, WOOD)   # cross brace
    m.tube("metal", [(0, -half - 0.1, H), (0, half + 0.1, H)], 0.045, sides, "#8a8f92")
    for sy in (-0.5, 0.5):
        for sx in (-0.15, 0.15):
            m.tube("metal_dark", [(sx * 0.5, sy, H - 0.02), (sx, sy, 0.42)], 0.012, 4, STEEL)
        _box(m, "rubber", (0, sy, 0.40), (0.24, 0.40, 0.04), PC_R)
    return m

def slide(m, lod):
    """compact slide: deck at 1.0 m, chute <= 2.2 m with side rails and a rounded start"""
    if lod >= 2: return _box(m, "plastic", (0.7, 0, 0.6), (2.6, 0.9, 1.2), PC_B)
    Hd = 1.0                                     # deck height
    sides = 6 if lod == 0 else 4
    for sx in (-1, 1):                           # round wooden posts
        for sy in (-1, 1):
            m.tube("wood", [(sx * 0.42, sy * 0.40, 0), (sx * 0.42, sy * 0.40, Hd + 0.03)], 0.06, sides, WOOD)
    _box(m, "wood", (0, 0, Hd + 0.02), (0.98, 0.94, 0.06), "#9a7a4e")             # deck
    for sy in (-1, 1):                           # ladder rails + rungs
        m.tube("wood", [(-0.50, sy * 0.26, 0), (-0.50, sy * 0.26, Hd + 0.42)], 0.05, sides, WOOD)
        if lod == 0:
            m.tube("wood", [(-0.50, sy * 0.26, Hd + 0.42), (-0.30, sy * 0.26, Hd + 0.10)], 0.04, sides, WOOD)  # hand grip
    for z in (0.30, 0.62):
        m.tube("metal", [(-0.50, -0.26, z), (-0.50, 0.26, z)], 0.025, 5, GALV)
    # chute: floor + two solid side walls + end cap, from the deck edge down to the ground
    x0, x1, z0, z1, w, t, rh = 0.46, 2.10, 0.92, 0.06, 0.27, 0.035, 0.19
    m.quad("plastic", (x0, -w, z0), (x1, -w, z1), (x1, w, z1), (x0, w, z0), PC_B)          # floor
    for sy in (-1, 1):                             # side walls as solid slabs: inner, outer, top cap
        yi, yo = sy * w, sy * (w + t)
        z0i, z1i = z0, z1                          # wall base sits on the floor edges
        if sy < 0:                                 # left wall: inner face +y, outer face -y, cap seen from above
            m.quad("plastic", (x0, yi, z0i + rh), (x1, yi, z1i + rh), (x1, yi, z1i), (x0, yi, z0i), PC_B)
            m.quad("plastic", (x0, yo, z0i), (x1, yo, z1i), (x1, yo, z1i + rh), (x0, yo, z0i + rh), PC_B)
            m.quad("plastic", (x0, yo, z0i + rh), (x1, yo, z1i + rh), (x1, yi, z1i + rh), (x0, yi, z0i + rh), PC_B)
        else:                                      # right wall: inner face -y, outer face +y
            m.quad("plastic", (x0, yi, z0i), (x1, yi, z1i), (x1, yi, z1i + rh), (x0, yi, z0i + rh), PC_B)
            m.quad("plastic", (x0, yo, z0i + rh), (x1, yo, z1i + rh), (x1, yo, z1i), (x0, yo, z0i), PC_B)
            m.quad("plastic", (x0, yi, z0i + rh), (x1, yi, z1i + rh), (x1, yo, z1i + rh), (x0, yo, z0i + rh), PC_B)  # cap
    m.quad("plastic", (x1, -(w + t), z1), (x1, w + t, z1), (x1, w + t, z1 + rh), (x1, -(w + t), z1 + rh), PC_B)  # end cap
    if lod == 0:
        m.tube("metal", [(x0, -w, z0 + rh * 0.5), (x0, w, z0 + rh * 0.5)], 0.03, 5, GALV)        # pivot bar
    return m

def climbing_frame(m, lod):
    """sphere cage of coloured round tubes (photo 109)"""
    R, H = 1.1, 1.55                        # plan radius, height
    if lod >= 2: return _box(m, "metal", (0, 0, H / 2), (2 * R, 2 * R, H), GALV)
    sides = 5 if lod == 0 else 4
    cols = (PC_B, PC_R, PC_G, PC_B)
    n = 8 if lod == 0 else 5
    for k, a in enumerate((0, 45, 90, 135)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(R * math.cos(t) * ca, R * math.cos(t) * sa, H * math.sin(t)) for t in
               [math.pi * i / n for i in range(n + 1)]]
        if lod == 1: pts = pts[::2]
        m.tube("metal", pts, 0.035, sides, cols[k % 4])
    for z, col in (((0.8, PC_R), (1.3, PC_G)) if lod == 0 else ((1.0, PC_R),)):
        f = math.sqrt(max(0.0, 1 - (z / H) ** 2))
        ring = [(R * f * math.cos(2 * math.pi * i / 10), R * f * math.sin(2 * math.pi * i / 10), z) for i in range(11)]
        m.tube("metal", ring, 0.03, sides, col)
    if lod == 0:
        m.tube("metal_dark", [(0, 0, H - 0.02), (0, 0, H + 0.10)], 0.05, 5, STEEL)   # top knob
    return m

def seesaw(m, lod):
    if lod >= 2: return _box(m, "plastic", (0, 0, 0.5), (2.2, 0.5, 1.0), PC_Y)
    sides = 5 if lod == 0 else 4
    for sy in (-1, 1):                          # pivot trestles
        y = sy * 0.16
        m.tube("metal", [(-0.42, y, 0), (0, y, 0.50)], 0.05, sides, GALV)
        m.tube("metal", [(0.42, y, 0), (0, y, 0.50)], 0.05, sides, GALV)
    _box(m, "plastic", (0, 0, 0.55), (2.1, 0.30, 0.06), PC_Y)
    for sx in (-1, 1):
        _box(m, "rubber", (sx * 0.80, 0, 0.61), (0.40, 0.34, 0.05), PC_R)
        if lod == 0:
            m.tube("metal", [(sx * 0.60, 0, 0.58), (sx * 0.60, 0, 0.95)], 0.02, 5, STEEL)
    if lod == 0:
        m.tube("metal_dark", [(0, -0.2, 0.30), (0, 0.2, 0.30)], 0.04, 5, STEEL)     # axle
    return m

def spring_rider(m, lod):
    col = (PC_R, PC_B, PC_G, PC_Y)
    if lod >= 2: return _box(m, "plastic", (0, 0, 0.5), (0.5, 0.4, 1.0), PC_R)
    _box(m, "rubber", (0, 0, 0.025), (0.42, 0.42, 0.05), "#3a3d40")
    pts = [(0, 0, 0.05), (0.09, 0, 0.24), (-0.09, 0, 0.42), (0.09, 0, 0.60), (0, 0, 0.68)]
    if lod == 1: pts = [pts[0], pts[2], pts[4]]
    m.tube("metal", pts, 0.035, 6, GALV)
    _box(m, "plastic", (0, 0, 0.71), (0.36, 0.26, 0.06), col[0])
    if lod == 0:
        for sy in (-1, 1):
            m.tube("metal", [(0.13, sy * 0.09, 0.72), (0.20, sy * 0.09, 0.98)], 0.016, 5, STEEL)
        m.tube("metal", [(0.20, -0.09, 0.98), (0.20, 0.09, 0.98)], 0.016, 5, STEEL)
        _box(m, "plastic", (0.14, 0, 1.02), (0.20, 0.16, 0.20), col[1])          # animal head
        _box(m, "plastic", (0.10, -0.05, 1.14), (0.05, 0.05, 0.08), col[1])
        _box(m, "plastic", (0.10, 0.05, 1.14), (0.05, 0.05, 0.08), col[1])
    return m

def fitness(m, lod):
    if lod >= 2: return _box(m, "metal", (0, 0, 1.05), (0.3, 1.3, 2.1), GALV)
    sides = 6 if lod == 0 else 4
    for sy in (-1, 1):
        m.tube("metal", [(0, sy * 0.55, 0), (0, sy * 0.55, 2.1)], 0.055, sides, GALV)
    m.tube("metal", [(0, -0.55, 2.1), (0, 0.55, 2.1)], 0.04, sides, GALV)
    _box(m, "metal", (0.06, 0, 1.25), (0.05, 0.5, 0.4), STEEL)
    if lod == 0:
        for sy in (-0.28, 0.28):
            m.tube("rubber", [(0, sy, 2.08), (0, sy, 1.45)], 0.015, 4, "#26282a")
    return m

# ===============================================================================
#  registry
# ===============================================================================
PROPS = {
    "bench": bench, "bench_flat": bench_flat,
    "bench_iron": bench_iron, "bench_iron_flat": bench_iron_flat,
    "bin_steel": bin_steel, "bin_stone": bin_stone,
    "container": container, "container_green": container_green,
    "bell_blue": bell_blue, "bell_green": bell_green, "bell_yellow": bell_yellow,
    "shelter": shelter, "bus_sign": bus_sign,
    "bollard": bollard, "bollard_stone": bollard_stone,
    "hydrant": hydrant, "postbox": postbox, "bike_rack": bike_rack,
    "fountain": fountain, "drinking_fountain": drinking_fountain,
    "info_board": info_board, "cabinet": cabinet, "statue": statue,
    "picnic_table": picnic_table, "cabinet_s": cabinet_s, "block": block, "trashbag": trashbag,
    "swing": swing, "slide": slide, "climbing_frame": climbing_frame,
    "seesaw": seesaw, "spring_rider": spring_rider, "fitness": fitness,
}
_KIT = ("bench", "bench_flat", "bench_iron", "bench_iron_flat", "hydrant", "cabinet", "cabinet_s", "picnic_table", "block", "trashbag")
LOD = {n: (22, 60, 260) for n in PROPS}; LOD.update({n: (40, 120, 600) for n in ("shelter", "bus_sign", "swing", "slide", "climbing_frame", "statue", "fountain", "container", "container_green")})
BUDGET = {"shelter": (2500, 600, 36), "swing": (2500, 500, 36), "climbing_frame": (2500, 500, 36),
          "slide": (2500, 500, 36), "statue": (2500, 500, 36), "fountain": (2500, 500, 36)}
BUDGET.update({n: (1600, 230, 60) for n in _KIT})

# ===============================================================================
#  placement
# ===============================================================================
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "wood": 0.06, "playground": 0.06,
       "pitch": 0.06, "flowerbed": 0.06}
_PAVE = ("pavement", "path_paved", "cycleway")
_ROADY = ("primary", "primary_link", "secondary", "secondary_link", "tertiary",
          "tertiary_link", "residential", "service", "unclassified", "living_street",
          "pedestrian", "footway", "path", "cycleway", "track", "bridleway")
_MAIN = ("primary", "primary_link", "secondary", "secondary_link", "tertiary",
         "tertiary_link", "residential", "service", "unclassified", "living_street", "pedestrian")

# tram platforms, as ground/tram.py draws them: keep these in sync with that file
PLAT_W, PLAT_H, PLAT_OFF = 3.0, 0.22, 2.75

class _Site:
    """surface lookup + nearest-road helpers for one cell"""
    def __init__(self, cell):
        self.cell = cell
        self.sf = surfaces(cell)
        self._roads = None
        self._tracks_ = None

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def ok(self, x, y):
        return self.cls(x, y) not in _BLOCK

    def z(self, x, y, c):
        return float(ground(x, y)) + _DZ.get(c, 0.0)

    @property
    def roads(self):
        if self._roads is None:
            self._roads = [(shapely.LineString(r["pts"]), r) for r in D.in_cell("roads", self.cell)
                           if r["kind"] in _ROADY and len(r["pts"]) > 1]
        return self._roads

    def road_near(self, x, y, kinds=None):
        """nearest point + direction (deg, math frame) of the nearest road line"""
        best, bd, bang = None, 1e18, 0.0
        for g, r in self.roads:
            if kinds and r["kind"] not in kinds: continue
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd:
                bd, best = d, (q.x, q.y)
                loc = shapely.line_locate_point(g, q)
                r2 = shapely.line_interpolate_point(g, min(loc + 2, g.length))
                bang = math.degrees(math.atan2(r2.y - q.y, r2.x - q.x))
        return best or (x + 1.0, y), bang

    def face(self, x, y, want=None):
        """rotation (deg) so the prop's +x points at the nearest area of class `want`,
        else at the nearest road"""
        if want:
            bd, best = 1e18, None
            for k in want:
                g = self.sf.get(k)
                if g is None: continue
                q = nearest_points(Point(x, y), g)[1]
                d = (q.x - x) ** 2 + (q.y - y) ** 2
                if d < bd: bd, best = d, (q.x, q.y)
            if best is not None and bd < 900:
                return math.degrees(math.atan2(best[1] - y, best[0] - x))
        near = self.road_near(x, y)
        if not near or near[0] is None or near[0][0] is None: return 0.0
        tx, ty = near[0]
        return math.degrees(math.atan2(ty - y, tx - x))

    def roadside(self, x, y):
        """first standing spot on the pavement beside the nearest road: the point
        pushed perpendicular off the road until it is on pavement and out of the lane.
        Tram platforms reach far from the mapped stop, so probe out to 8 m"""
        (_tx, _ty), bang = self.road_near(x, y, _MAIN)
        if (_tx is None): (_tx, _ty), bang = self.road_near(x, y)
        pa = math.radians(bang + 90)
        px, py = math.cos(pa), math.sin(pa)
        best = None
        for side in (1, -1):
            for off in [0.4, 0.8, 1.2, 1.6, 2.0, 2.5, 3.0, 3.6, 4.2, 5.0, 6.0, 7.0, 8.0]:
                xx, yy = x + px * off * side, y + py * off * side
                if self.cls(xx, yy) in _PAVE and not roads.in_lane(xx, yy, .25):
                    if best is None or off < best[0]: best = (off, xx, yy)
                    break
        if best: return best[1], best[2], bang
        return x, y, bang

    def stop_spot(self, x, y):
        """where a shelter / sign can stand for a stop mapped at (x, y). The mapped
        point itself often sits on the tram bed or the carriageway, so probe beside
        the road first, then fall back to snapping into the nearest pavement"""
        xx, yy, bang = self.roadside(x, y)
        if self.ok(xx, yy) and not roads.in_lane(xx, yy, .25): return xx, yy, bang
        bd, best, bp = 1e18, None, None
        pt = Point(x, y)
        for k in _PAVE:
            g = self.sf.get(k)
            if g is None: continue
            for part in getattr(g, "geoms", [g]):
                if part.geom_type != "Polygon": continue
                q = nearest_points(pt, part)[1]
                d = (q.x - x) ** 2 + (q.y - y) ** 2
                if d < bd: bd, best, bp = d, q, part
        if best is None or bd > 169: return None, None, bang        # no pavement within 13 m
        tx, ty = bp.representative_point().coords[0]                # pull inside the pavement
        dx, dy = tx - best.x, ty - best.y
        n = math.hypot(dx, dy) or 1.0
        for off in (1.0, 0.6, 0.3):
            xx, yy = best.x + dx / n * off, best.y + dy / n * off
            if not bp.covers(Point(xx, yy)): continue
            if not roads.in_lane(xx, yy, .25): return xx, yy, bang
        return best.x, best.y, bang          # pavement hugs a lane: place() pushes it out

    def _tracks(self):
        """tram track centre lines exactly as ground/tram.py draws them (same
        de-duplication, so the platform side recomputed here is the one it builds)"""
        if self._tracks_ is None:
            import ground.tram as GT
            self._tracks_ = [L["g"] for L in GT._lines()]
        return self._tracks_

    def plat_spot(self, x, y):
        """standing spot on the tram platform of the stop mapped at (x, y). The side
        is ground/tram.py's own choice (its rng + clear-track scoring, same draws),
        so the shelter lands on the slab the tram module draws, back to the far edge,
        open side to the track. Returns (x, y, z, rot) or None"""
        ls = self._tracks()
        best, bd = None, 30.0
        for g in ls:
            d = shapely.distance(g, Point(x, y))
            if d < bd: best, bd = g, d
        if best is None: return None
        loc = best.project(Point(x, y))
        a = best.interpolate(max(0.0, loc - .6)); b = best.interpolate(min(best.length, loc + .6))
        dx, dy = b.x - a.x, b.y - a.y
        n = math.hypot(dx, dy) or 1.0
        dx, dy = dx / n, dy / n
        nx, ny = -dy, dx
        r = rng(x, y, "plat")
        want = 1 if r.random() < 0.5 else -1
        hl = r.uniform(19, 26)                                # same draws as tram.py
        near = [g for g in ls if g is not best and shapely.distance(g, Point(x, y)) < 40]
        def score(sgn):                                   # platform must not swallow another track
            c = (x + nx * sgn * PLAT_OFF, y + ny * sgn * PLAT_OFF)
            poly = Polygon([(c[0] + dx * u + nx * sgn * v, c[1] + dy * u + ny * sgn * v)
                            for u, v in ((-hl, -PLAT_W / 2), (hl, -PLAT_W / 2), (hl, PLAT_W / 2), (-hl, PLAT_W / 2))])
            return min([shapely.distance(poly, g) for g in near] or [99.0])
        side = want if score(want) >= score(-want) else -want
        off = PLAT_OFF + PLAT_W / 2 - 0.06 - 0.625        # back of the shelter at the far edge
        xx, yy = x + nx * side * off, y + ny * side * off
        return xx, yy, float(ground(xx, yy)) + PLAT_H, math.degrees(math.atan2(y - yy, x - xx))

_cellpts = {}
def _pts(cell, kind):
    key = (cell, kind)
    v = _cellpts.get(key)
    if v is None:
        v = _cellpts[key] = [p for p in D.points.get(kind, ()) if p["cell"] == cell]
    return v

def _spots(poly, rad, n, sep, r):
    """n well-spread points at least rad inside poly"""
    for rr in (rad, rad * 0.55, rad * 0.25):
        inner = poly.buffer(-rr)
        if inner.is_empty: continue
        x0, y0, x1, y1 = inner.bounds
        step = max(0.7, min(2.0, (x1 - x0) / 10))
        cand = []
        yy = y0 + step / 2
        while yy <= y1:
            xx = x0 + step / 2
            while xx <= x1:
                if inner.contains(Point(xx, yy)): cand.append((xx, yy))
                xx += step
            yy += step
        r.shuffle(cand)
        out = []
        for p in cand:
            if all(math.dist(p, q) > sep for q in out): out.append(p)
            if len(out) == n: break
        if out: return out
    return []

def _mbr_angle(poly):
    """angle (deg) of the long side of the minimum rotated rectangle"""
    co = list(poly.minimum_rotated_rectangle.exterior.coords)
    best, ba = -1, 0.0
    for i in range(len(co) - 1):
        d = math.hypot(co[i + 1][0] - co[i][0], co[i + 1][1] - co[i][1])
        if d > best:
            best = d; ba = math.degrees(math.atan2(co[i + 1][1] - co[i][1], co[i + 1][0] - co[i][0]))
    return ba

def place(cell):
    for n, x, y, z, rot, k in _place(cell):                   # nothing stands in a traffic lane
        if roads.in_lane(x, y, .25):
            q = roads.push_out(x, y, .55)
            if q is None or math.dist(q, (x, y)) > 4: continue
            z += ground(*q) - ground(x, y) + .13; x, y = q
        if not roads.prop_blocks_lane("furniture/" + n, x, y, rot, k): yield n, x, y, z, rot, k

def _place(cell):
    S = _Site(cell)
    P = _pts

    # ---- benches: towards the path they stand on, else towards the road
    for p in P(cell, "bench"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        t = p["tags"].get("direction")
        rb = rng(x, y, "bench")
        rot = 90.0 - float(t) if t else S.face(x, y, ("path_paved", "pavement"))
        rot += rb.uniform(-4, 4)                             # nobody stands them perfectly square
        mat, back = p["tags"].get("material"), p["tags"].get("backrest", "yes") != "no"
        green = p["tags"].get("colour") == "green"
        if mat in ("steel", "metal", "plastic") or green or rng(round(x / 60), round(y / 60), "seat").random() < .35: name = "bench_iron" if back else "bench_iron_flat"
        else: name = "bench" if back else "bench_flat"
        yield name, x, y, S.z(x, y, S.cls(x, y)), rot, 0.92 + 0.16 * rb.random()

    # ---- waste bins
    for p in P(cell, "waste_basket"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        r = rng(x, y, "basket")
        name = "bin_stone" if p["tags"].get("material") in ("concrete", "stone") or r.random() < 0.4 else "bin_steel"
        yield name, x, y, S.z(x, y, S.cls(x, y)), r.uniform(0, 360), 1.0

    # ---- groups of grey 1.1 m3 containers, aligned with the road
    for p in P(cell, "waste_disposal"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        (_tx, _ty), ang = S.road_near(x, y)
        r = rng(x, y, "wd")
        n = 1 if r.random() < 0.55 else 2 + (r.random() < 0.3)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for i in range(int(n)):
            xx, yy = x + ca * 1.6 * i, y + sa * 1.6 * i
            if not S.ok(xx, yy): continue
            nm = "container_green" if r.random() < 0.25 else "container"
            yield nm, xx, yy, S.z(xx, yy, S.cls(xx, yy)), ang + r.uniform(-4, 4), 1.0
        for i in range(r.choice((0, 0, 1, 2, 3))):              # bags that did not fit in
            u, v = r.uniform(-1, 1.5 * n), r.choice((-1, 1)) * r.uniform(.75, 1.0); xx, yy = x + ca * u - sa * v, y + sa * u + ca * v
            if S.ok(xx, yy) and not roads.in_lane(xx, yy, .3): yield "trashbag", xx, yy, S.z(xx, yy, S.cls(xx, yy)), r.uniform(0, 360), r.uniform(.8, 1.15)

    # ---- coloured recycling bells
    for p in P(cell, "recycling"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        r = rng(x, y, "rec")
        name = ("bell_blue", "bell_green", "bell_yellow")[r.randrange(3)] \
            if p["tags"].get("recycling_type") != "bin" else ("bin_steel", "bin_stone")[r.randrange(2)]
        (_tx, _ty), ang = S.road_near(x, y)
        yield name, x, y, S.z(x, y, S.cls(x, y)), ang + r.uniform(-10, 10), 1.0

    # ---- bus / tram shelters on the pavement, open side towards the road;
    #      stops without a shelter get a sign pole (and a bin where mapped).
    #      The mapped point may sit on the tram bed, so find its own standing spot
    for kind in ("bus_stop", "tram_stop", "shelter"):
        for p in P(cell, kind):
            x, y = p["x"], p["y"]
            tags = p["tags"]
            if S.cls(x, y) in ("building", "cut"): continue        # mapped inside a building
            if kind == "tram_stop":
                ps = S.plat_spot(x, y)
                if ps: yield "shelter", ps[0], ps[1], ps[2], ps[3], 1.0
                continue
            xx, yy, bang = S.stop_spot(x, y)
            if xx is None: continue
            if kind == "bus_stop" and tags.get("shelter") == "no":
                yield "bus_sign", xx, yy, S.z(xx, yy, S.cls(xx, yy)), math.degrees(math.atan2(y - yy, x - xx)), 1.0
                if tags.get("bin") == "yes":
                    bx, by = xx + 1.0, yy
                    if S.ok(bx, by):
                        yield "bin_steel", bx, by, S.z(bx, by, S.cls(bx, by)), 0, 1.0
                continue
            rot = math.degrees(math.atan2(y - yy, x - xx))     # open side +x faces the road
            yield "shelter", xx, yy, S.z(xx, yy, S.cls(xx, yy)), rot, 1.0

    # ---- bollards (steel tubes and concrete cones)
    for p in P(cell, "bollard"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        r = rng(x, y, "bollard")
        name = "bollard_stone" if r.random() < 0.6 else "bollard"
        yield name, x, y, S.z(x, y, S.cls(x, y)), 0, 1.0

    # ---- hydrants, post boxes, bike racks
    for p in P(cell, "fire_hydrant"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        yield "hydrant", x, y, S.z(x, y, S.cls(x, y)), 0, 1.0
    for p in P(cell, "post_box"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        (_tx, _ty), ang = S.road_near(x, y)
        rot = math.degrees(math.atan2(y - _ty, x - _tx)) if _tx is not None else 0.0   # slot faces the pavement
        yield "postbox", x, y, S.z(x, y, S.cls(x, y)), rot, 1.0
    for p in P(cell, "bicycle_parking"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        (_tx, _ty), ang = S.road_near(x, y)
        r = rng(x, y, "bike")
        yield "bike_rack", x, y, S.z(x, y, S.cls(x, y)), ang + (90 if r.random() < 0.5 else 0), 1.0

    # ---- fountains
    for p in P(cell, "fountain"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        yield "fountain", x, y, S.z(x, y, S.cls(x, y)), 0, 1.0
    for p in P(cell, "drinking_water"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        rot = S.face(x, y, ("path_paved", "pavement"))
        yield "drinking_fountain", x, y, S.z(x, y, S.cls(x, y)), rot, 1.0

    # ---- info boards
    for kind in ("information", "board"):
        for p in P(cell, kind):
            x, y = p["x"], p["y"]
            if not S.ok(x, y): continue
            yield "info_board", x, y, S.z(x, y, S.cls(x, y)), S.face(x, y, ("path_paved", "pavement")), 1.0

    # ---- electric cabinets (substation ones are bigger)
    for p in P(cell, "street_cabinet"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        big = "ТП" in (p["tags"].get("name") or "")
        (_tx, _ty), ang = S.road_near(x, y)
        yield "cabinet" if big or rng(x, y, "cab").random() < .5 else "cabinet_s", x, y, S.z(x, y, S.cls(x, y)), ang + 90, 1.4 if big else 1.0
    for p in P(cell, "block"):
        x, y = p["x"], p["y"]
        if S.ok(x, y) and not roads.in_lane(x, y, .3): yield "block", x, y, S.z(x, y, S.cls(x, y)), S.road_near(x, y)[1] + 90, 1.0

    # ---- statues: memorials, monuments, sculpture artworks; plaque to the path
    for kind in ("memorial", "monument"):
        for p in P(cell, kind):
            x, y = p["x"], p["y"]
            if not S.ok(x, y): continue
            rot = S.face(x, y, ("path_paved", "pavement"))
            yield "statue", x, y, S.z(x, y, S.cls(x, y)), rot, 1.0
    for p in P(cell, "artwork"):
        x, y = p["x"], p["y"]
        if p["tags"].get("artwork_type") not in ("sculpture", "statue"): continue
        if not S.ok(x, y): continue
        rot = S.face(x, y, ("path_paved", "pavement"))
        yield "statue", x, y, S.z(x, y, S.cls(x, y)), rot, 0.9

    # ---- picnic tables
    for p in P(cell, "picnic_table"):
        x, y = p["x"], p["y"]
        if not S.ok(x, y): continue
        yield "picnic_table", x, y, S.z(x, y, S.cls(x, y)), rng(x, y, "picnic").uniform(0, 180), 1.0

    # ---- playgrounds and outdoor fitness
    for a in D.in_cell("areas", cell):
        kind = a["kind"]
        if kind == "leisure=playground":
            poly = Polygon(a["ring"], a.get("holes") or ())
            if poly.is_empty or poly.area < 15: continue
            r = rng(a["id"], "play")
            ang = _mbr_angle(poly)
            sc = 1.0 if poly.area >= 70 else 0.82          # kindergarten sets get smaller sets
            items = [("swing", 0), ("slide", 0)]
            if poly.area >= 70: items.append(("climbing_frame", 0))
            if poly.area >= 55: items.append(("seesaw", 0))
            if poly.area >= 40: items.append(("spring_rider", 0))
            if poly.area >= 130: items.append(("slide", 0))      # big sets get a second slide
            spots = _spots(poly, 1.7 * sc, len(items), 3.0 * sc, r)
            for (nm, _), (x, y) in zip(items, spots):
                if not S.ok(x, y): continue
                rot = ang + (180 if r.random() < 0.5 else 0)
                if nm == "slide":                          # the chute must not run onto the grass
                    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
                    fits = [rr for rr in (rot, rot + 180) if poly.buffer(-0.3).contains(
                        Point(x + math.cos(math.radians(rr)) * 2.2 * sc, y + math.sin(math.radians(rr)) * 2.2 * sc))]
                    if fits: rot = fits[0]
                yield nm, x, y, float(ground(x, y)) + 0.06, rot, sc
        elif kind == "leisure=fitness_station":
            poly = Polygon(a["ring"], a.get("holes") or ())
            if poly.is_empty: continue
            r = rng(a["id"], "fit")
            for x, y in _spots(poly, 1.2, 2 if poly.area > 40 else 1, 3.0, r):
                if not S.ok(x, y): continue
                yield "fitness", x, y, float(ground(x, y)) + 0.06, \
                    (0.0, 90.0, 180.0, 270.0)[r.randrange(4)], 1.0