"""Къща музей на Райна Попгеоргиева Княгиня (house museum, Софроний Врачански 119, 1856).

One of the oldest preserved houses of Sofia: a small National Revival merchant
house. Stone ground storey, two plastered upper storeys under a hipped red tile
roof with wide eaves and a chimney; small windows with wooden frames and sills,
a boarded wooden balcony (teske) with railing over the entrance, a timber door
with fanlight, and a white museum plaque by the door.

Params: wall_color, roof_color, height."""
import math
import numpy as np
from ks import Opening, Wall
from arch.utility import _ccw, walls, _Shim, _tint
from parts.windows import window
from parts.roofs import pitched_roof

PLASTER = "#ddd2b4"       # sun-faded lime wash, warm cream
PLASTER2 = "#cfc2a0"
STONE = "#9a8f7c"         # stone ground storey, clearly greyer than the plaster
STONE_D = "#857a68"
ROOF = "#9a4f3a"
WOOD = "#5d4a37"          # dark brown timber
WOOD_D = "#4a3a2b"
GREEN = "#42523f"         # painted door / shutters
GLASS = "#46525a"

GROUND_H = 3.05           # stone storey height above zg
EAVE = 9.5                # top of the walls

# stroke lettering for the plaque: "КЪЩА МУЗЕЙ"
GLYPHS = {
    "К": [((0, 0), (0, .93)), ((.57, .93), (.05, .46)), ((.05, .46), (.57, 0))],
    "Ъ": [((0, 0), (.24, 0)), ((.12, 0), (.12, .93)), ((.12, .93), (.30, .93)), ((.30, .93), (.30, .60)),
          ((.30, .60), (.59, .60)), ((.59, .60), (.59, 0)), ((.34, 0), (.59, 0)), ((.34, .60), (.34, 0))],
    "Щ": [((0, 0), (0, .93)), ((0, 0), (.59, 0)), ((.59, 0), (.59, .93)), ((.295, 0), (.295, .93)),
          ((.59, 0), (.74, -.20))],
    "А": [((0, 0), (.295, .93)), ((.59, 0), (.295, .93)), ((.135, .33), (.455, .33))],
    "М": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((0, .93), (.295, 0)), ((.295, 0), (.59, .93))],
    "У": [((0, .93), (.30, .28)), ((.59, .93), (.13, -.18)), ((.16, .48), (.44, .48))],
    "З": [((.52, .93), (.10, .82)), ((.10, .82), (.40, .52)), ((.40, .52), (.08, .22)), ((.08, .22), (.52, .08))],
    "Е": [((0, 0), (.55, 0)), ((0, .93), (.55, .93)), ((0, 0), (0, .93)), ((0, .45), (.50, .45))],
    "Й": [((0, 0), (0, .93)), ((.59, 0), (.59, .93)), ((.045, .03), (.545, .90)),
          ((.17, 1.02), (.295, .96)), ((.295, .96), (.42, 1.02))],
}


def _tw(s, h):
    return sum((.38 if c == " " else .72) * h for c in s[:-1]) + .62 * h


def _stroke(m, w, a, b, t, n, color):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L * t / 2, dx / L * t / 2
    m.quad("plastic", w.at(a[0] - px, a[1] - py, n), w.at(b[0] - px, b[1] - py, n),
           w.at(b[0] + px, b[1] + py, n), w.at(a[0] + px, a[1] + py, n), color)


def plaque(m, w, uc, v):
    """White museum plaque with dark stroke lettering, 6 cm off the wall."""
    text = "КЪЩА МУЗЕЙ"
    h = .16
    tw = _tw(text, h)
    m.block("plastic", w, uc - tw / 2 - .10, v - .09, tw + .20, .34, .01, .05, "#e8e5da")
    x = uc - tw / 2
    for ch in text:
        if ch == " ":
            x += .38 * h; continue
        for a, b in GLYPHS[ch]:
            _stroke(m, w, (x + a[0] * h, v + a[1] * h), (x + b[0] * h, v + b[1] * h), .085 * h, .065, "#3a3a38")
        x += .72 * h


def _teske(m, w, uc, v, wd, depth):
    """Boarded wooden balcony with a solid carved parapet (teske), v = slab top."""
    x0 = uc - wd / 2
    m.block("wood", w, x0, v - .16, wd, .16, .0, depth, WOOD_D)        # slab
    m.block("wood", w, x0, v, wd, .95, depth - .10, depth, WOOD)       # solid parapet
    npan = 4
    pw = (wd - .44) / npan
    for k in range(npan):                                              # recessed-look panels
        m.block("wood", w, x0 + .22 + k * pw + .05, v + .16, pw - .10, .62,
                depth - .005, depth + .02, WOOD_D)
    m.block("wood", w, x0 - .05, v + .95, wd + .10, .10, depth - .14, depth + .035, WOOD_D)
    for sx in (x0, x0 + wd - .10):                                     # side returns
        m.block("wood", w, sx, v, .10, .95, depth - .55, depth, WOOD)


def museum_door(m, w, uc, vg, lod):
    dw, dh = 1.15, 2.35
    u0 = uc - dw / 2
    if lod == 0:
        m.block("plastic", w, u0 - .22, vg, .22, dh + .30, .0, .07, STONE_D)
        m.block("plastic", w, u0 + dw, vg, .22, dh + .30, .0, .07, STONE_D)
        m.block("plastic", w, u0 - .22, vg + dh, dw + .44, .30, .0, .07, STONE_D)
    m.panel("door", w, u0, vg, dw, dh, -.07, GREEN)
    if lod == 0:
        m.panel("glass", w, u0 + .09, vg + dh - .55, dw - .18, .42, -.055, "#5a6870")
        m.block("door", w, uc - .025, vg, .05, dh - .55, -.06, -.04, _tint(GREEN, .8))


def build(b, m, lod, r, P):
    ring = _ccw(b.ring)
    holes = b.holes or []
    zg, z0 = b.zg, b.z0
    vg = zg - z0
    wc = P.get("wall_color") or PLASTER
    rc = P.get("roof_color") or ROOF
    z1 = zg + EAVE
    ws = walls(ring, holes, z0, z1)
    E = {e["i"]: e for e in b.get("edges") or []}
    front = next((w for _e, w in ws if np.allclose(w.p, ring[7], atol=1e-6)), None)

    if lod == 2:
        m.prism("flat", ring, z0, z1, [], color=wc, top_mat="flat", top_color=rc)
        return

    if lod == 1:
        for _e, w in ws:
            if w.L < .4:
                continue
            m.wall("flat", w, (), wc)
            isf = front is not None and np.allclose(w.p, front.p, atol=1e-6)
            # one dark strip per floor on the street side, dark panels elsewhere
            n = max(1, round(w.L / 3.0))
            for f, (vv, wh) in enumerate(((vg + 1.0, 1.3), (vg + 4.0, 1.6), (vg + 7.0, 1.2))):
                for k in range(n):
                    if f == 0 and isf and abs((k + .5) * w.L / n - w.L / 2) < 1.0:
                        continue
                    m.panel("glass", w, (k + .5) * w.L / n - .55, vv, 1.1, wh, .02, GLASS)
        pitched_roof(m, _Shim(ring, holes, rc), z1, 1, r, kind="hipped", pitch=33, overhang=.55, color=rc, chimneys=1)
        if front is not None and front.L > 3:
            m.block("wood", front, front.L / 2 - 3.2, vg + GROUND_H + 2.55, 6.4, .18, .0, 1.15, WOOD)
        return

    # ------------------------------------------------ lod 0
    for i, (e, w) in enumerate(ws):
        ed = E.get(i) or {}
        if w.L < 1.2:
            continue
        isf = front is not None and np.allclose(w.p, front.p, atol=1e-6)
        # two wall bands: stone ground storey, plastered upper storeys
        gw = Wall(w.p, w.q, z0, zg + GROUND_H)
        uw = Wall(w.p, w.q, zg + GROUND_H, z1)
        ops_g, ops_u = [], []
        n = max(1, round(w.L / 3.0))
        pitch = w.L / n
        door_u = w.L / 2 if isf else None
        for k in range(n):
            uc = pitch * (k + .5)
            ww = min(1.0, pitch - 1.2) if w.L < 3.4 else min(1.15, pitch - 1.4)
            if not (isf and abs(uc - door_u) < 1.6):
                ops_g.append(Opening(uc - ww / 2, vg + .95, ww, 1.45))
            elif isf:
                ops_g.append(Opening(uc - .72, vg, 1.44, 2.55))   # the entrance itself
            wu = min(1.25, pitch - 1.2)
            for f in (1, 2):
                # vv is relative to the upper wall (uw starts at zg + GROUND_H);
                # the balcony slab sits at uw-local v = 1.02
                if isf and f == 1 and abs(uc - door_u) < 1.2:
                    ops_u.append(Opening(uc - wu / 2, 1.07, wu, 2.10))   # french door onto the balcony
                    continue
                vv = f * (EAVE - GROUND_H) / 2.0 - (1.75 if f == 1 else 1.35 + .18)
                ops_u.append(Opening(uc - wu / 2, vv, wu, 1.75 if f == 1 else 1.35))
        if not ops_g:
            m.wall("plastic", gw, (), STONE)
        else:
            m.wall("plastic", gw, ops_g, STONE)
        for o in ops_g:
            if o.h > 2:                              # the entrance - no window here
                continue
            if lod == 0:
                window(m, gw, o.u, o.v, o.w, o.h, 0, "old", r)
            # stone surround
            m.block("plastic", gw, o.u - .09, o.v - .10, o.w + .18, .10, .0, .05, STONE_D)
        m.wall("plaster", uw, ops_u, wc)
        for o in ops_u:
            window(m, uw, o.u, o.v, o.w, o.h, 0, "old", r)
            if o.v + o.h + .24 <= uw.H - .02:                                  # lintel only if it fits
                m.block("plastic", uw, o.u - .07, o.v + o.h + .12, o.w + .14, .12, .0, .045, PLASTER2)
            m.block("plastic", uw, o.u - .10, o.v - .09, o.w + .20, .09, .0, .07, "#c9c4b6")       # sill
        if lod == 0:
            # corner boards, plinth, timber eaves band
            for ue in (0, w.L - .14):
                m.block("wood", w, ue, vg + GROUND_H, .14, w.H - vg - GROUND_H - .25, .0, .05, WOOD)
            m.block("plastic", w, 0, vg - .05, w.L, .30, .0, .08, STONE_D)
            m.block("wood", w, 0, w.H - .30, w.L, .30, .0, .10, WOOD_D)
            m.block("wood", w, 0, w.H - .62, w.L, .10, .0, .06, WOOD)

    # the street facade: door, balcony over it, plaque
    if front is not None and front.L > 3:
        uc, vgf = front.L / 2, vg
        museum_door(m, front, uc, vgf, 0)
        plaque(m, front, uc + 1.5, vgf + 1.9)
        if lod == 0:
            # wooden balcony (teske) in front of the first-floor french door
            _teske(m, front, uc, vgf + GROUND_H + .12, 6.2, 1.05)
            # posts down to the ground at the balcony ends
            for s_ in (-1, 1):
                p = front.at(uc + s_ * 2.9, 0, .92)
                m.tube("wood", [(p[0], p[1], z0 + vg + .0), (p[0], p[1], z0 + vg + GROUND_H + .12)], .07, 8, WOOD)

    # hipped tile roof with a chimney
    pitched_roof(m, _Shim(ring, holes, rc), z1, 0, r, kind="hipped", pitch=33, overhang=.55, color=rc, chimneys=1)