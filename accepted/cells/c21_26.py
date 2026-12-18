"""c21_26: the old quarter south of the Central Station - 1915-1948 single-storey houses along
Черни Лом / Беласица / Струга, the 1950-60s blocks on бул. Христо Ботев, the tram corridor to the
station and the little park by Беласица.

No extra geometry: the ground modules already draw the worn pavements, the tram bed and the
platforms. This file only adds the street furniture the map data does not carry: benches for the
tram platforms and the shop fronts, bins where the shops concentrate, bike racks by the corner
shops, and two benches in the park by Беласица. Everything stands on pavement, yard or grass,
never in a traffic lane and never inside a building.
"""
import math
from ks import D, ground, rng


def build(cell, m, lod):
    """No extra geometry; the ground modules draw the pavements, tram bed and platforms."""


def place(cell):
    r = rng(cell, "place")
    # name, x, y, dz above ground, rot_deg  (bench +x = the sitter's back faces -x... props face +x)
    items = [
        # бул. Христо Ботев: benches + bins on the pavement by the 1960s blocks and the shops
        ("furniture/bench_iron", 2456.0, 3711.5, .13, 262),
        ("furniture/bin_steel", 2459.0, 3709.0, .13, 20),
        ("furniture/bench", 2478.0, 3731.0, .06, 250),
        ("furniture/bench_iron", 2483.0, 3731.5, .13, 252),
        ("furniture/bin_steel", 2482.5, 3729.5, .13, 300),
        # the tram stop by Струга: a bench by the platform end, on the yard side
        ("furniture/bench", 2468.0, 3678.0, .06, 30),
        # a bench on the platform itself, by the stop at Княгиня Мария Луиза
        ("furniture/bench", 2493.0, 3712.5, .06, 30),
        # corner shops on Черни Лом: bike rack and a bin where the travellers gather
        ("furniture/bike_rack", 2430.0, 3657.0, .06, 90),
        ("furniture/bike_rack", 2424.0, 3616.0, .06, 0),
        ("furniture/bin_steel", 2422.0, 3612.0, .06, 0),
        # the little park by Беласица: two benches under the trees, one bin at the path
        ("furniture/bench_iron", 2420.0, 3744.0, .06, 95),
        ("furniture/bench_iron", 2424.0, 3748.0, .06, 125),
        ("furniture/bin_steel", 2422.0, 3741.0, .06, 0),
    ]
    for name, x, y, dz, rot in items:
        yield name, x, y, ground(x, y) + dz, rot + r.uniform(-3, 3), 1.0