"""c21_25: the hematology hospital on бул. Христо Ботев, the "Алжир" garden south of it with its
playground, the tram corridor along the railway cutting and the old houses by Черни Лом.

No extra geometry (garden, paths and playground surface are drawn by the ground modules; the
playground sets come from props/furniture). This file adds the furniture the map data lacks:
benches and a drinking fountain on the hospital pavement, benches in the garden and by the
playground, bins at the tram stop and the garden entrance. Nothing in a traffic lane, nothing
inside a building.
"""
from ks import D, ground, rng


def build(cell, m, lod):
    """No extra geometry; garden, paths and playground surface come from the ground modules."""


def place(cell):
    r = rng(cell, "place")
    items = [
        # hospital frontage: benches and a fountain on the pavement strip south of the wings
        ("furniture/bench_iron", 2474.0, 3552.5, .13, 90),
        ("furniture/bench_iron", 2478.0, 3552.5, .13, 90),
        ("furniture/bin_steel", 2481.0, 3552.5, .13, 0),
        ("furniture/drinking_fountain", 2476.0, 3552.5, .13, 90),
        ("furniture/bench", 2481.0, 3572.0, .06, 180),
        # "Алжир" garden: benches on the grass west of the dog run, by the playground
        ("furniture/bench_iron", 2484.0, 3476.0, .06, 340),
        ("furniture/bench_iron", 2482.0, 3468.0, .06, 330),
        ("furniture/bench", 2514.0, 3472.0, .06, 280),
        ("furniture/bin_steel", 2470.0, 3429.0, .06, 0),
        ("furniture/bench", 2530.0, 3468.0, .06, 200),
        ("furniture/bench_iron", 2524.0, 3462.0, .13, 20),
        # tram stop by Черни Лом and the yard north of it
        ("furniture/bench", 2424.0, 3452.0, .06, 0),
        ("furniture/bin_steel", 2443.0, 3452.0, .06, 0),
        ("furniture/bench_iron", 2438.0, 3404.0, .06, 90),
    ]
    for name, x, y, dz, rot in items:
        yield name, x, y, ground(x, y) + dz, rot + r.uniform(-4, 4), 1.0