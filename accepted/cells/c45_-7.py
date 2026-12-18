"""Mladost 1A, cell c45_-7: the two 17-storey towers (бл. 44, 44А), бл. 43 (1968
panel), the Чайна сити market and the long park between the towers and the market.
No data point places park furniture here, so the cell file puts benches and bins
along the park's diagonal walk and a picnic table at the north end.
"""
from ks.data import ground

# the park has no mapped footway, so the cell file lays a gravel walk along its
# diagonal plus a spur to the tower entrance; benches and bins stand on it
WALK = ((7301.0, -3000.0), (7312.0, -2990.0), (7322.0, -2977.0), (7340.0, -2963.0),
        (7352.0, -2948.0), (7366.0, -2933.0), (7382.0, -2918.0), (7392.0, -2902.0),
        (7394.0, -2886.0))
SPUR = ((7322.0, -2977.0), (7308.0, -2971.0), (7296.0, -2966.0))

# benches along the walk, bins at the two widest spots
_ITEMS = (
    ("furniture/bench_iron", 7312.0, -2991.0, 45, 1.0),
    ("furniture/bench_iron", 7340.0, -2964.0, 45, 1.0),
    ("furniture/bench_iron", 7300.0, -2975.0, 45, 1.0),
    ("furniture/bench_iron", 7366.0, -2934.0, 45, 1.0),
    ("furniture/bench_iron", 7390.0, -2903.0, 45, 1.0),
    ("furniture/bin_steel", 7322.0, -2978.0, 0, 1.0),
    ("furniture/bin_steel", 7382.0, -2919.0, 0, 1.0),
    ("furniture/picnic_table", 7393.0, -2888.0, 45, 1.0),
)


def build(cell, m, lod):
    if lod > 1:
        return
    z = lambda xs, ys: ground(xs, ys) + .10
    m.ribbon("gravel", WALK, 2.2, z)
    m.ribbon("gravel", SPUR, 1.8, z)


def place(cell):
    for name, x, y, rot, k in _ITEMS:
        yield name, x, y, ground(x, y) + .06, rot, k