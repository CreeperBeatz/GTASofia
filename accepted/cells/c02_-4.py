"""Cell detail for c02_-4: roadside billboard above the park strip.

The mapped point (-1239.3, -2232.9) is a billboard on the bend by road
w1210002131 (the southern approach). It looks across the asphalt to the
south-west; the poster face follows that direction. Two steel posts on
concrete pads, dark backing panel, three poster frames on its front.
All posters are the generic sale/concert/loto ones from the sign atlas -
no invented brand names.
"""
import math

from ks import ground, rng
from signs import sign_uv


def build(cell, m, lod):
    if lod > 1:
        return
    bx, by = -1239.3, -2232.9
    z = float(ground(bx, by))

    # face the road bend (map point (-1274.1, -2229.5) on w1210002131)
    n = (-1274.1 - bx, -2229.5 - by)
    ln = math.hypot(*n)
    n = (n[0] / ln, n[1] / ln)                    # towards the road
    t = (-n[1], n[0])                             # along the poster row
    rot = math.degrees(math.atan2(t[1], t[0]))

    # posts + footings, 0.30 m behind the panel face
    for s in (-1.9, 1.9):
        px = bx + t[0] * s - n[0] * 0.30
        py = by + t[1] * s - n[1] * 0.30
        m.tube("metal_dark", [(px, py, z - 0.2), (px, py, z + 5.30)], 0.11, 6, "#5a5d61")
        m.box("concrete", (px, py, z + 0.14), (0.62, 0.62, 0.28), rot, "#9a958b")

    # backing panel (centre 0.14 m behind the poster plane)
    m.box("metal_dark", (bx - n[0] * 0.14, by - n[1] * 0.14, z + 4.22),
          (6.35, 0.16, 2.95), rot, "#4a4d52")

    # three posters, 2 cm in front of the backing face, CCW seen from the road
    keys = ["poster_sale", "poster_concert", "poster_loto"]
    r = rng("bb", cell, "posters")
    r.shuffle(keys)
    for k, s in zip(keys, (-2.05, 0.0, 2.05)):
        px = bx + t[0] * s - n[0] * 0.04
        py = by + t[1] * s - n[1] * 0.04
        a0, a1 = -0.95, 0.95                    # half width around the centre
        m.quad("sign",
               (px + t[0] * a0, py + t[1] * a0, z + 3.02),
               (px + t[0] * a1, py + t[1] * a1, z + 3.02),
               (px + t[0] * a1, py + t[1] * a1, z + 5.42),
               (px + t[0] * a0, py + t[1] * a0, z + 5.42),
               "#d8d4ca", uv=sign_uv(k))
