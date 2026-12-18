"""c46_05 - the closed kart-track facility ("Zakrita karting pista"): big weathered
diagonal halls, the guard hut, a parking row off the dead-end road and village
houses on the ridge. The halls themselves close the yard (a fence line along the
old south boundary would cut through w166110410 and w166110510, which poke into
this cell from the south), so the detail stays on the ground: oil stains in the
pit lane along the main hall's south-west wall, painted bays with wheel stops by
the guard hut, and tyre stacks - the only tall geometry, at probed positions."""
import math
from ks import ground

# ---- pit lane along the hall's south-west wall -----------------------------------
# w224323381 runs (7386.89,-533.04) -> (7511.76,-578.25); the yard is 2.5-6 m
# south of it. Flat stains sit at ground + 2.5 cm, never in the way of anything.
STAINS = [(7424.0, -551.0, 2.8, 1.9), (7437.0, -555.5, 3.2, 2.1), (7450.0, -559.5, 2.4, 1.7)]
OIL = "#55524d"

# ---- parking bays in front of the guard hut m2748219429 (7478..7486,-568..-574) --
BAY_X = (7479.0, 7481.7, 7484.4, 7487.1)   # bay lines, 2.7 m spacing
BAY_Y0, BAY_Y1 = -576.3, -581.8            # deep end at the hut, opening to the road
BAY_W = 0.12
LINE = "#c8c6bb"                            # faded white paint
STOP_W, STOP_L, STOP_H = 0.2, 1.1, 0.12     # wheel stop at the deep end
STOP_X = (7480.35, 7483.05, 7485.75)
STOP_Y = -576.6

# ---- tyre stacks in the pit lane (the only tall detail here) ----------------------
TYRES = [(7432.0, -552.0), (7438.0, -554.0), (7444.0, -557.0), (7450.0, -560.0)]
TYRE_R, TYRE_R_TUBE, TYRE_N = 0.34, 0.115, 3
RUBBER = "#3b3b39"
# closed circular cross-section (radius, height), bottom -> outside -> top -> inside
TYRE_PROF = tuple((TYRE_R + TYRE_R_TUBE * math.cos(math.pi * (-0.5 + i / 6.0)),
                   TYRE_R_TUBE * math.sin(math.pi * (-0.5 + i / 6.0)))
                  for i in range(13))


def _patch(m, x, y, w, h, z, color):
    m.quad("flat", (x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z),
           (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z), color=color)


def _bay_line(m, x, color):
    """Painted line running N-S, in 2 m segments so it hugs the ground."""
    n = 3
    for i in range(n):
        ya = BAY_Y0 + (BAY_Y1 - BAY_Y0) * i / n          # north end of the segment
        yb = BAY_Y0 + (BAY_Y1 - BAY_Y0) * (i + 1) / n    # south end
        za, zb = ground(x, ya) + 0.03, ground(x, yb) + 0.03
        m.quad("flat", (x - BAY_W / 2, yb, zb), (x + BAY_W / 2, yb, zb),
               (x + BAY_W / 2, ya, za), (x - BAY_W / 2, ya, za), color=color)


def _tyre_stack(m, x, y, lod):
    z = ground(x, y)
    for k in range(TYRE_N if lod == 0 else 1):
        zz = z + TYRE_R_TUBE + k * 0.19     # squashed tyres, ~0.19 m each
        m.revolve("rubber", TYRE_PROF, (x, y, zz), 10, RUBBER)


def build(cell, m, lod):
    for x, y, w, h in STAINS:
        _patch(m, x, y, w, h, ground(x, y) + 0.025, OIL)
    for x in BAY_X:
        _bay_line(m, x, LINE)
    for x in STOP_X:
        m.box("concrete", (x, STOP_Y, ground(x, STOP_Y) + 0.03),
              (STOP_L, STOP_W, STOP_H), 0, "#8f8b82")
    for x, y in TYRES:
        _tyre_stack(m, x, y, lod)


def place(cell):
    """Bus stop on the ridge road, a bin by the facility parking, an info board and
    two street lights on the parking access road - all probed against the lane
    buffers and the buildings that poke into this cell from the south."""
    out = []
    g = ground
    out.append(("furniture/bench_iron", 7595.0, -446.0, g(7595, -446), 0, 1))
    out.append(("furniture/bin_steel", 7596.0, -443.0, g(7596, -443), 0, 1))
    out.append(("furniture/bin_steel", 7438.0, -472.0, g(7438, -472), 0, 1))
    out.append(("furniture/info_board", 7419.0, -581.0, g(7419, -581), 180, 1))
    for x, y in ((7402.4, -455.9), (7426.0, -471.7)):
        out.append(("lights/street_003", x, y, g(x, y), 0, 1))
    return out