"""c57_14: the two MRO hangars and their apron. The big hangar (w89114682) opens to the apron
to the north with four tall doors, one standing open; the smaller neighbour (w464765877) gets
two doors on its apron face, the first of them open. Ridge ventilators on the big roof; the
apron itself is already marked ground."""
from ks import D, Wall

DOOR_COLOR = "#687074"              # faded steel doors
RIB = "#5b6266"
FRAME = "#a5a199"


def _hangar_doors(m, w, zs, n, dw, dh, one_open=1):
    """A row of hangar doors on wall w; leaf `one_open` stands open (black hole, leaves split)."""
    L = w.L
    s = (L - 6.0) / n
    u0 = 2.5
    u_end = u0
    for k in range(n):
        u = u0 + k * s + (s - dw) / 2
        if u < .5 or u + dw > L - .5: continue
        u_end = u + dw + .5
        if k == one_open:
            m.panel("flat", w, u + .3, zs, dw * .28, dh, n=.04, color=DOOR_COLOR)      # leaf slid left
            m.panel("flat", w, u + dw - dw * .28 - .3, zs, dw * .28, dh, n=.04, color=DOOR_COLOR)
            m.panel("flat", w, u, zs, dw, dh, n=.02, color="#101215")                   # dark interior
        else:
            m.panel("metal_dark", w, u, zs, dw, dh, n=.05, color=DOOR_COLOR)
            for j in range(1, 6):                                                        # horizontal ribs
                m.block("metal", w, u + .08, zs + j * dh / 6.5, dw - .16, .06, .05, .08, RIB)
        m.block("concrete", w, u - .22, zs - .05, .22, dh + .3, .0, .14, FRAME)           # frame posts
        m.block("concrete", w, u + dw, zs - .05, .22, dh + .3, .0, .14, FRAME)
        m.block("concrete", w, u - .22, zs + dh + .08, dw + .44, .22, .0, .16, FRAME)     # lintel
        m.block("metal", w, u - .5, zs + dh + .34, dw + 1.0, .08, .0, .7, "#9b978d")      # drip canopy
    # slide rail, clipped to the canopies so it stays inside the cell
    m.block("metal_dark", w, u0 - .5, zs + dh + .5, u_end - (u0 - .5), .1, .06, .12, "#4a4f52")


def build(cell, m, lod):
    b = D.by_id.get("w89114682")
    if b is not None:
        R = b.ring
        ws = [Wall(R[i], R[(i + 1) % len(R)], b.z0, b.z1) for i in range(len(R))]
        zs = b.zg - b.z0
        # four tall doors on the apron face (edge 1), the second one open
        _hangar_doors(m, ws[1], zs, 4, 10.5, 7.2, one_open=1)
        if lod == 0:
            # roof ventilators sitting on the ridge of the gable (ridge = 2.2 m above the eaves,
            # mid-width); only the ones whose roof position stays inside this cell
            w1 = ws[1]
            nx, ny = w1.n
            for u in range(42, 82, 16):
                ex, ey, _ = w1.at(u, 0)
                m.box("metal", (ex - nx * 32.0, ey - ny * 32.0, b.z1 + 2.0), (1.6, 1.2, 1.0),
                      w1.angle, "#8d9393")
    b = D.by_id.get("w464765877")
    if b is not None:
        R = b.ring
        w3 = Wall(R[3], R[0], b.z0, b.z1)         # apron face to the north
        _hangar_doors(m, w3, b.zg - b.z0, 2, 9.5, 7.0, one_open=0)
