"""c45_06 - the boulevard strip (bul. Asen Yordanov / SPZ Slatina west):
EKO fuel station under its canopy, tram + bus stops, garage yard, small houses.
Detail here is low to the ground on purpose: the pump islands, wheel stops and
oil stains sit under the canopy building (w1123181656), where only geometry
below 0.2 m above ground is allowed - so every pad is based on the LOWEST
ground under it. Furniture is placed with place()."""
from ks import ground

# ---- EKO fuel station (canopy w1123181656: x 7230..7246, y -325..-303) ----------
ISLANDS = [(7234.6, -312.0), (7241.4, -312.0)]     # pad centres, pads run N-S 8.5 m
ISLAND_W, ISLAND_L, ISLAND_H = 0.8, 8.5, 0.16
STOP_L, STOP_W, STOP_H = 1.0, 0.22, 0.14           # wheel stops at the pad ends
CONC = "#a5a199"
OIL = "#55524d"

# garage yard in front of w225066077 (doors face the road to the south)
YARD_STAINS = [(7250, -242.5, 3.0, 2.2), (7263, -242.0, 2.4, 1.8), (7275, -242.8, 3.4, 2.4)]


def _patch(m, x, y, w, h, z, color):
    m.quad("flat", (x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z),
           (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z), color=color)


def build(cell, m, lod):
    # --- pump islands: concrete pads + wheel stops, every vertex <= 0.2 m above
    #     the ground (they live under the canopy building; taller geometry there
    #     would be flagged). The terrain falls ~0.2 m across a pad, so the bases
    #     use the lowest sampled ground instead of the pad centre. ---
    for x, y in ISLANDS:
        zmin = min(ground(x + sx * 0.5, y + sy * ISLAND_L / 2)
                   for sx in (-1, 1) for sy in (-1, 1))
        m.box("concrete", (x, y, zmin + ISLAND_H / 2 - 0.04), (ISLAND_W, ISLAND_L, ISLAND_H), 0, CONC)
        for sy in (-1, 1):
            m.box("concrete", (x, y + sy * (ISLAND_L / 2 - 0.15), zmin + STOP_H / 2 - 0.03),
                  (STOP_L, STOP_W, STOP_H), 0, "#8f8b82")
        if lod == 0:   # oil stains where the cars stand to fill up
            for sx, sy in ((-1.15, -1.6), (1.15, 1.6)):
                _patch(m, x + sx, y + sy, 1.5, 2.6, ground(x + sx, y + sy) + 0.025, OIL)
    # --- worn apron in front of the garage row ---
    if lod == 0:
        for x, y, w, h in YARD_STAINS:
            _patch(m, x, y, w, h, ground(x, y) + 0.025, "#6a675f")


def place(cell):
    """Bins and benches at the stops, bollards guarding the forecourt, shrubs
    along the garden edge of the small houses to the north. Positions probed
    against the lane buffers: the tram bench stands E of the 9.9 m wide road,
    the west bollard pair guards the entry curve outside its lane."""
    out = []
    g = ground
    # tram stop "SK CSKA" (shelter auto at 7213,-281) and the bus stop (7239,-300)
    out.append(("furniture/bin_steel", 7218.0, -282.0, g(7218, -282), 0, 1))
    out.append(("furniture/bench_iron", 7216.0, -280.5, g(7216, -280.5), 180, 1))
    out.append(("furniture/bin_steel", 7236.0, -301.5, g(7236, -301.5), 0, 1))
    out.append(("furniture/bench_iron", 7240.5, -301.0, g(7240.5, -301), 90, 1))
    # a bin for the office row to the south-east
    out.append(("furniture/bin_steel", 7299.0, -315.5, g(7299, -315.5), 0, 1))
    # bollards guarding the fuel forecourt, outside canopy and drive lanes
    for x, y in ((7226.0, -321.0), (7228.0, -306.5), (7248.0, -316.5), (7248.0, -306.5)):
        out.append(("furniture/bollard", x, y, g(x, y), 0, 1))
    # shrubs along the west garden edge of the houses (w595419021/024)
    for x, y in ((7216.0, -250.0), (7215.5, -244.0), (7216.0, -238.0),
                 (7215.0, -232.0), (7214.5, -222.5), (7215.0, -219.0), (7217.0, -212.0)):
        out.append(("trees/shrub", x, y, g(x, y), 0, 1))
    return out