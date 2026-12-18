"""c03_-5: east end of the park slope - a low service hall by the lane in the
south-west, and the memorial corner with benches in the north-east.

The map already has benches, light poles and a memorial here (D.points); this
module adds what they need around them: a gravel yard and dirt drive by the
service hall, kerbed flower beds by the memorial, a couple of bins.
"""
import math

from ks import ground, rng, surfaces
from ks import roads as R

GRAVEL_DZ = 0.08
PATH_DZ = 0.10               # 2 cm above the gravel, 4 cm above the grass


def _z(x, y, dz):
    return ground(x, y) + dz


def build(cell, m, lod):
    r = rng(cell, "service")
    sf = surfaces(cell)

    # ---- gravel yard around the service hall (footprint ~[-1173,-2581]-[-1144,-2555]);
    # the service lane runs along its north edge, so cut the yard where the lane is
    yard = [(-1177.0, -2586.0), (-1139.0, -2586.0), (-1139.0, -2550.0), (-1177.0, -2550.0)]
    q = _poly(yard)
    cw = sf.get("carriageway")
    if cw is not None:
        q = q.difference(cw.buffer(0.3))
    if not q.is_empty:
        m.drape("gravel", q, dz=GRAVEL_DZ, step=4.0, color="#b0a894")
    # dirt path from the hall's south door into the park
    drive = [(-1158.0, -2582.0), (-1156.0, -2592.0), (-1152.0, -2600.0)]
    m.ribbon("gravel", drive, 2.0, lambda x, y: _z(x, y, PATH_DZ), color="#b3a68e")

    # ---- kerbed flower beds framing the memorial corner (north-east, by the pavement)
    beds = [(-1098.0, -2412.0, 6.0, 1.8), (-1084.0, -2414.5, 6.0, 1.8), (-1091.0, -2405.0, 1.8, 6.0)]
    beds = [(bx, by, L, W) for bx, by, L, W in beds
            if not any(R.in_lane(x, y) for x, y in ((bx - L / 2, by - W / 2), (bx + L / 2, by - W / 2),
                                                    (bx + L / 2, by + W / 2), (bx - L / 2, by + W / 2), (bx, by)))]
    if lod == 0:
        for bx, by, L, W in beds:
            ring = [(bx - L / 2, by - W / 2), (bx + L / 2, by - W / 2), (bx + L / 2, by + W / 2), (bx - L / 2, by + W / 2)]
            z0 = _z(bx, by, 0.15)
            m.prism("soil", ring, z0 - 0.02, z0 + 0.10, top=True, color="#6f5f4c")
            m.sweep("kerb", [(-0.07, 0.0), (0.07, 0.0), (0.07, 0.14), (-0.07, 0.14)],
                    ring, z=z0, closed=True, color="#b6b2a6")
            for k in range(4):
                cx = bx - L / 2 + 0.9 + k * (L - 1.8) / 3.0
                cy = by - W / 2 + 0.9 + k * (W - 1.8) / 3.0 if W > L else by + W / 2 - 0.9 - k * (W - 1.8) / 3.0
                h = r.uniform(0.4, 0.65); w = 0.7; a = r.uniform(0, math.pi)
                for rot in (a, a + math.pi / 2):
                    dx, dy = math.cos(rot) * w / 2, math.sin(rot) * w / 2
                    zt = z0 + 0.08
                    m.quad("hedge", (cx - dx, cy - dy, zt), (cx + dx, cy + dy, zt),
                           (cx + dx, cy + dy, zt + h), (cx - dx, cy - dy, zt + h),
                           uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    else:
        for bx, by, L, W in beds:
            ring = [(bx - L / 2, by - W / 2), (bx + L / 2, by - W / 2), (bx + L / 2, by + W / 2), (bx - L / 2, by + W / 2)]
            z0 = _z(bx, by, 0.15)
            m.prism("soil", ring, z0 - 0.02, z0 + 0.10, top=True, color="#6f5f4c")


def _poly(ring):
    from shapely.geometry import Polygon
    return Polygon(ring)


def place(cell):
    r = rng(cell, "service-props")
    # bins by the memorial benches and at the hall gate
    for x, y in [(-1103.5, -2413.5), (-1055.5, -2434.5), (-1024.0, -2447.0)]:
        if not R.in_lane(x, y):
            yield "furniture/bin_steel", x, y, ground(x, y) + 0.13, r.uniform(0, 360), 1.0
    # drinking fountain near the memorial
    x, y = -1094.0, -2422.0
    if not R.in_lane(x, y):
        yield "furniture/drinking_fountain", x, y, ground(x, y) + 0.13, 90.0, 1.0