"""c45_05 - the sports school campus (Sportno uchilishte "Gen. Vl. Stoychev"):
school block, dormitory, sports complex and two halls behind a barbed fence line
along the west service road, with the entrance gate where the campus road turns in.
The fence stops where buildings cross the boundary: w166110093 pokes in from the
south-west, the big hall w166110039 runs along the fence line from the west."""
import math
from ks import ground

# ---- barbed/panel fence along the west boundary ----------------------------------
FX = 7209.5                       # fence line, 0.5 m inside the yard edge
SEGMENTS = [                      # (y0, y1); every gap probed against lanes+buildings
    (-543.0, -534.0),             # w166110093 crosses the line at y -532.7 .. -505.8
    (-503.0, -481.0),             # its wall closes that stretch
    (-449.0, -431.1),             # hall w166110039 crosses at y -478.8 .. -451.7
    (-417.5, -402.0),             # gate to the entrance roads w438467651/653
]
GATE = (-431.1, -417.5)           # gate posts; the fence butts straight into them
POST_H = 1.9
POST = "#9d9a92"
RAIL = "#6e7370"
BAR = "#7b807d"


def _fence(m, p0, p1, lod):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 0.4:
        return
    n = max(1, round(L / 3.0))
    ux, uy = dx / L, dy / L
    ang = math.degrees(math.atan2(dy, dx))
    pts = [(p0[0] + ux * L * i / n, p0[1] + uy * L * i / n) for i in range(n + 1)]
    gz = [ground(x, y) for x, y in pts]
    for (x, y), z in zip(pts, gz):
        m.box("concrete", (x, y, z + POST_H / 2 - 0.1), (0.09, 0.09, POST_H + 0.2), 0, POST)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        z0, z1 = gz[i], gz[i + 1]
        for zh in (0.35, 1.05, 1.78):
            m.tube("metal_dark", [(x0, y0, z0 + zh), (x1, y1, z1 + zh)], 0.025, 5, RAIL)
        if lod == 0:                       # vertical flat bars, one per metre
            nb = max(1, round(L / n))
            for j in range(1, nb):
                t = j / nb
                x, y, z = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
                m.box("metal_dark", (x, y, z + 1.0), (0.03, 0.07, 1.7), ang, BAR)


def _gate_post(m, x, y):
    z = ground(x, y)
    m.box("plaster", (x, y, z + 1.15), (0.35, 0.35, 2.5), 0, "#b9b3a4")
    m.box("concrete", (x, y, z + 2.44), (0.47, 0.47, 0.1), 0, "#8f8b82")


def build(cell, m, lod):
    for y0, y1 in SEGMENTS:
        _fence(m, (FX, y0), (FX, y1), lod)
    for y in GATE:
        _gate_post(m, FX, y)


def place(cell):
    """Street lights along the campus roads (none are placed by the data here),
    benches and bins by the school entrance, bike racks, a fitness corner and
    a hedge inside the west fence."""
    out = []
    g = ground
    # street lights, ~2.8 m off the centre lines of the campus service roads
    for x, y in ((7214.0, -428.0), (7224.0, -438.5), (7252.0, -473.0), (7297.0, -482.0),
                 (7219.3, -405.6), (7360.0, -414.6), (7334.7, -446.0), (7365.9, -440.0),
                 (7381.3, -490.9)):
        out.append(("lights/street_003", x, y, g(x, y), 0, 1))
    # school entrance: bench, bin, two bike racks (road side of the wall)
    out.append(("furniture/bench_iron", 7270.0, -476.5, g(7270, -476.5), -90, 1))
    out.append(("furniture/bin_steel", 7273.0, -477.5, g(7273, -477.5), 0, 1))
    out.append(("furniture/bike_rack", 7266.5, -476.8, g(7266.5, -476.8), 0, 1))
    out.append(("furniture/bike_rack", 7268.5, -476.8, g(7268.5, -476.8), 0, 1))
    # by the dormitory road and the gate
    out.append(("furniture/bin_steel", 7333.0, -441.0, g(7333, -441), 0, 1))
    out.append(("furniture/bin_steel", 7216.5, -423.5, g(7216.5, -423.5), 0, 1))
    out.append(("furniture/info_board", 7208.5, -419.0, g(7208.5, -419), 90, 1))
    # bench facing the sports complex, outdoor fitness corner between hall and complex
    out.append(("furniture/bench_iron", 7341.0, -496.0, g(7341, -496), 180, 1))
    out.append(("furniture/fitness", 7261.0, -500.0, g(7261, -500), 0, 1))
    # hedge inside the west fence: only where the fence line is clear - the two
    # big halls and w166110093 close the stretches in between
    for y in (-540.0, -496.0, -490.0, -486.0, -445.0, -412.0, -406.0):
        out.append(("trees/shrub", 7211.8, y, g(7211.8, y), 0, 1))
    return out