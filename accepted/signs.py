"""Sign atlas for the district: gen/assets/tex/signs.webp (2048x2048).

Run `python gen/signs.py` to redraw the atlas. Importing this module draws
nothing. `sign_uv(key)` returns the 4 UV corners (lower-left, lower-right,
upper-right, upper-left) of the cell that fits `key` (a shop name, an OSM
kind like "shop=bakery", or anything else -> deterministic generic sign).

Viewer note: three.js loads textures with flipY = false, so v = 0 is the TOP
row of the picture. The lower corners of a sign therefore get the LARGER v.

Layout: 90 fascia signs 384x96 px (4:1) in a 5x18 grid at the top;
24 square cells 160x160 px in a 12x2 grid at the bottom (y 1728..2048).
"""
import os, math, hashlib
from PIL import Image, ImageDraw, ImageFont

SIZE = 2048
CW, CH = 384, 96          # fascia cell (4:1)
FCOLS, FROWS = 5, 18      # 90 fascia cells
SQ = 160                  # square cell
SCOLS = 12                # 24 square cells in 2 rows
SQ_Y0 = FROWS * CH        # 1728

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "tex", "signs.webp")

_FONT_CANDS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansDisplay-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
]
FONTS = [p for p in _FONT_CANDS if os.path.exists(p)] or ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
_fc = {}
def _font(size, idx=0):
    key = (size, idx)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(FONTS[idx % len(FONTS)], size)
    return _fc[key]

# ---------------------------------------------------------------- text helpers
def _wrap(d, text, f, w):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=f) <= w or not cur:
            cur = t
        else:
            lines.append(cur); cur = word
    if cur: lines.append(cur)
    return lines

def fit_lines(d, text, w, size0, fidx=0, max_lines=2, min_size=12):
    """Wrap + shrink text so it fits w px in at most max_lines lines."""
    for size in range(size0, min_size - 1, -2):
        f = _font(size, fidx)
        lines = _wrap(d, text, f, w)
        if len(lines) <= max_lines and all(d.textlength(l, font=f) <= w for l in lines):
            return lines, f, size
    f = _font(min_size, fidx)
    return _wrap(d, text, f, w)[:max_lines], f, min_size

def text_block(d, text, cx, cy, w, h, fg, size0, fidx=0, max_lines=2, shadow=None):
    """Center wrapped text in box (cx, cy center; w, h extents)."""
    lines, f, size = fit_lines(d, text, w, size0, fidx, max_lines)
    lh = size * 1.12
    y = cy - lh * (len(lines) - 1) / 2
    for ln in lines:
        if shadow:
            d.text((cx + 2, y + 2), ln, font=f, fill=shadow, anchor="mm")
        d.text((cx, y), ln, font=f, fill=fg, anchor="mm")
        y += lh
    return lines, f, size

# ---------------------------------------------------------------- icon drawing
# every icon draws inside the square centred at (cx, cy) with size s
def _ico_cross(d, cx, cy, s, fg, acc):
    w = s * .34
    d.rectangle((cx - w / 2, cy - s / 2, cx + w / 2, cy + s / 2), fill=fg)
    d.rectangle((cx - s / 2, cy - w / 2, cx + s / 2, cy + w / 2), fill=fg)

def _ico_bread(d, cx, cy, s, fg, acc):
    d.ellipse((cx - s * .5, cy - s * .28, cx + s * .5, cy + s * .38), fill=fg)
    for k in (-.22, 0, .22):
        d.line((cx + s * k - s * .07, cy - s * .18, cx + s * k + s * .07, cy + s * .05), fill=acc, width=max(2, int(s * .05)))

def _ico_drop(d, cx, cy, s, fg, acc):
    d.polygon([(cx, cy - s * .5), (cx - s * .3, cy + s * .05), (cx + s * .3, cy + s * .05)], fill=fg)
    d.ellipse((cx - s * .3, cy - s * .12, cx + s * .3, cy + s * .48), fill=fg)
    d.arc((cx - s * .45, cy + s * .1, cx + s * .45, cy + s * .6), 200, 340, fill=acc, width=max(2, int(s * .06)))

def _ico_basket(d, cx, cy, s, fg, acc):
    for k, c in ((-.28, acc), (0, fg), (.28, acc)):
        d.ellipse((cx + s * k - s * .13, cy - s * .48, cx + s * k + s * .13, cy - s * .22), fill=c)
    d.polygon([(cx - s * .45, cy - s * .18), (cx + s * .45, cy - s * .18), (cx + s * .32, cy + s * .42), (cx - s * .32, cy + s * .42)], fill=fg)
    d.arc((cx - s * .3, cy - s * .5, cx + s * .3, cy + s * .1), 180, 360, fill=fg, width=max(2, int(s * .06)))

def _ico_sausage(d, cx, cy, s, fg, acc):
    d.rounded_rectangle((cx - s * .48, cy - s * .16, cx + s * .48, cy + s * .16), radius=s * .16, fill=fg)
    for k in (-.25, .0, .25):
        d.line((cx + s * k, cy - s * .16, cx + s * k, cy + s * .16), fill=acc, width=max(2, int(s * .04)))

def _ico_scissors(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .07))
    d.line((cx - s * .3, cy - s * .45, cx + s * .18, cy + s * .22), fill=fg, width=w)
    d.line((cx + s * .3, cy - s * .45, cx - s * .18, cy + s * .22), fill=fg, width=w)
    d.ellipse((cx - s * .3, cy + s * .18, cx - s * .06, cy + s * .45), outline=fg, width=w)
    d.ellipse((cx + s * .06, cy + s * .18, cx + s * .3, cy + s * .45), outline=fg, width=w)

def _ico_flower(d, cx, cy, s, fg, acc):
    for a in range(6):
        t = math.radians(a * 60)
        px, py = cx + math.cos(t) * s * .26, cy - s * .12 + math.sin(t) * s * .26
        d.ellipse((px - s * .16, py - s * .16, px + s * .16, py + s * .16), fill=fg)
    d.ellipse((cx - s * .13, cy - s * .25, cx + s * .13, cy + s * .01), fill=acc)
    d.line((cx, cy + s * .05, cx, cy + s * .5), fill="#2e6b3e", width=max(2, int(s * .06)))

def _ico_cup(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .34, cy - s * .12), (cx + s * .34, cy - s * .12), (cx + s * .26, cy + s * .3), (cx - s * .26, cy + s * .3)], fill=fg)
    d.arc((cx + s * .3, cy - s * .06, cx + s * .52, cy + s * .22), 270, 90, fill=fg, width=max(2, int(s * .07)))
    d.line((cx - s * .42, cy + s * .38, cx + s * .42, cy + s * .38), fill=fg, width=max(2, int(s * .06)))
    for k in (-.14, .14):
        d.arc((cx + s * k - s * .07, cy - s * .46, cx + s * k + s * .07, cy - s * .22), 90, 270, fill=acc, width=max(2, int(s * .04)))

def _ico_pizza(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .42, cy - s * .34), (cx + s * .42, cy - s * .34), (cx, cy + s * .46)], fill=fg)
    d.line((cx - s * .42, cy - s * .34, cx + s * .42, cy - s * .34), fill=acc, width=max(3, int(s * .12)))
    for px, py in ((-.16, -.12), (.14, -.08), (0, .12)):
        d.ellipse((cx + s * px - s * .07, cy + s * py - s * .07, cx + s * px + s * .07, cy + s * py + s * .07), fill=acc)

def _ico_cone(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .34, cy - s * .3), (cx + s * .34, cy - s * .3), (cx, cy + s * .48)], fill=fg)
    for k in (-.1, .12, .3):
        d.arc((cx - s * .3, cy - s * .3 + s * k * .8, cx + s * .3, cy - s * .05 + s * k * .8), 0, 180, fill=acc, width=max(2, int(s * .05)))
    d.ellipse((cx - s * .36, cy - s * .46, cx + s * .36, cy - s * .18), fill=acc)

def _ico_book(d, cx, cy, s, fg, acc):
    d.polygon([(cx, cy - s * .28), (cx - s * .46, cy - s * .38), (cx - s * .46, cy + s * .26), (cx, cy + s * .38)], fill=fg)
    d.polygon([(cx, cy - s * .28), (cx + s * .46, cy - s * .38), (cx + s * .46, cy + s * .26), (cx, cy + s * .38)], fill=fg)
    d.line((cx, cy - s * .28, cx, cy + s * .38), fill=acc, width=max(2, int(s * .05)))
    for k in (.0, .14):
        d.line((cx - s * .38, cy - s * .18 + s * k, cx - s * .1, cy - s * .22 + s * k), fill=acc, width=max(2, int(s * .04)))
        d.line((cx + s * .1, cy - s * .22 + s * k, cx + s * .38, cy - s * .18 + s * k), fill=acc, width=max(2, int(s * .04)))

def _ico_glasses(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .07)); r = s * .2
    d.ellipse((cx - s * .46, cy - r, cx - s * .46 + 2 * r, cy + r), outline=fg, width=w)
    d.ellipse((cx + s * .46 - 2 * r, cy - r, cx + s * .46, cy + r), outline=fg, width=w)
    d.arc((cx - s * .12, cy - s * .16, cx + s * .12, cy + s * .08), 180, 360, fill=fg, width=w)
    d.line((cx - s * .46 - r, cy - s * .05, cx - s * .5, cy - s * .12), fill=fg, width=w)
    d.line((cx + s * .46 + r, cy - s * .05, cx + s * .5, cy - s * .12), fill=fg, width=w)

def _ico_tooth(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .36, cy - s * .4), (cx + s * .36, cy - s * .4), (cx + s * .3, cy + s * .08),
               (cx + s * .16, cy + s * .46), (cx, cy + s * .02), (cx - s * .16, cy + s * .46), (cx - s * .3, cy + s * .08)], fill=fg)

def _ico_gear(d, cx, cy, s, fg, acc):
    r1, r2 = s * .3, s * .46
    for a in range(8):
        t = math.radians(a * 45); h = math.radians(14)
        p = [(cx + math.cos(t - h) * r1, cy + math.sin(t - h) * r1), (cx + math.cos(t - h * .7) * r2, cy + math.sin(t - h * .7) * r2),
             (cx + math.cos(t + h * .7) * r2, cy + math.sin(t + h * .7) * r2), (cx + math.cos(t + h) * r1, cy + math.sin(t + h) * r1)]
        d.polygon(p, fill=fg)
    d.ellipse((cx - r1, cy - r1, cx + r1, cy + r1), fill=fg)
    d.ellipse((cx - s * .13, cy - s * .13, cx + s * .13, cy + s * .13), fill=acc)

def _ico_nail(d, cx, cy, s, fg, acc):
    d.rectangle((cx - s * .3, cy - s * .46, cx + s * .3, cy - s * .34), fill=fg)
    d.polygon([(cx - s * .06, cy - s * .34), (cx + s * .06, cy - s * .34), (cx, cy + s * .48)], fill=fg)

def _ico_paw(d, cx, cy, s, fg, acc):
    d.ellipse((cx - s * .26, cy, cx + s * .26, cy + s * .42), fill=fg)
    for k, (px, py) in enumerate(((-.34, -.12), (-.12, -.3), (.12, -.3), (.34, -.12))):
        d.ellipse((cx + s * px - s * .11, cy + s * py - s * .13, cx + s * px + s * .11, cy + s * py + s * .13), fill=fg)

def _ico_shoe(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .46, cy + s * .18), (cx + s * .46, cy + s * .18), (cx + s * .46, cy + s * .02),
               (cx + s * .08, cy - s * .12), (cx - s * .06, cy - s * .34), (cx - s * .34, cy - s * .34), (cx - s * .46, cy - s * .02)], fill=fg)
    d.rectangle((cx - s * .46, cy + s * .18, cx + s * .46, cy + s * .3), fill=acc)

def _ico_hanger(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .07))
    d.arc((cx - s * .1, cy - s * .48, cx + s * .1, cy - s * .28), 180, 360, fill=fg, width=w)
    d.line((cx, cy - s * .28, cx, cy - s * .18), fill=fg, width=w)
    d.line((cx, cy - s * .18, cx - s * .44, cy + s * .22), fill=fg, width=w)
    d.line((cx, cy - s * .18, cx + s * .44, cy + s * .22), fill=fg, width=w)
    d.line((cx - s * .44, cy + s * .22, cx + s * .44, cy + s * .22), fill=fg, width=w)

def _ico_globe(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06)); r = s * .44
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=fg, width=w)
    d.ellipse((cx - r * .45, cy - r, cx + r * .45, cy + r), outline=fg, width=max(2, w - 1))
    d.line((cx - r, cy, cx + r, cy), fill=fg, width=max(2, w - 1))
    d.arc((cx - r, cy - r * .55, cx + r, cy + r * .15), 0, 180, fill=fg, width=max(2, w - 1))

def _ico_doc(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.rectangle((cx - s * .32, cy - s * .44, cx + s * .32, cy + s * .44), outline=fg, width=w)
    for k in (-.24, -.06, .12):
        d.line((cx - s * .2, cy + s * k, cx + s * .2, cy + s * k), fill=fg, width=max(2, w - 1))
    d.ellipse((cx + s * .08, cy + s * .18, cx + s * .26, cy + s * .36), fill=acc)

def _ico_coins(d, cx, cy, s, fg, acc):
    for k in (.2, 0, -.2):
        d.ellipse((cx - s * .34, cy + s * k - s * .13, cx + s * .34, cy + s * k + s * .13), fill=fg, outline=acc, width=2)

def _ico_star(d, cx, cy, s, fg, acc):
    d.ellipse((cx - s * .42, cy - s * .42, cx + s * .42, cy + s * .42), fill=fg)
    pts = []
    for a in range(10):
        r = s * (.34 if a % 2 == 0 else .15)
        t = math.radians(a * 36 - 90)
        pts.append((cx + math.cos(t) * r, cy + math.sin(t) * r))
    d.polygon(pts, fill=acc)

def _ico_bubbles(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    for px, py, r in ((-.24, -.2, .2), (.2, -.28, .14), (.12, .16, .24), (-.28, .26, .12)):
        d.ellipse((cx + s * px - s * r, cy + s * py - s * r, cx + s * px + s * r, cy + s * py + s * r), outline=fg, width=w)

def _ico_key(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .08))
    d.ellipse((cx - s * .3, cy - s * .44, cx + s * .06, cy - s * .08), outline=fg, width=w)
    d.line((cx - s * .12, cy - s * .08, cx - s * .12, cy + s * .44), fill=fg, width=w)
    d.line((cx - s * .12, cy + s * .2, cx + s * .12, cy + s * .2), fill=fg, width=w)
    d.line((cx - s * .12, cy + s * .36, cx + s * .18, cy + s * .36), fill=fg, width=w)

def _ico_cart(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .07))
    d.line((cx - s * .48, cy - s * .36, cx - s * .34, cy - s * .36), fill=fg, width=w)
    d.polygon([(cx - s * .34, cy - s * .36), (cx + s * .44, cy - s * .36), (cx + s * .3, cy + s * .14), (cx - s * .22, cy + s * .14)], outline=fg, width=w)
    d.line((cx - s * .28, cy - s * .1, cx + s * .38, cy - s * .1), fill=fg, width=max(2, w - 1))
    d.ellipse((cx - s * .22, cy + s * .24, cx - s * .04, cy + s * .42), fill=fg)
    d.ellipse((cx + s * .14, cy + s * .24, cx + s * .32, cy + s * .42), fill=fg)

def _ico_columns(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .48, cy - s * .18), (cx, cy - s * .46), (cx + s * .48, cy - s * .18)], fill=fg)
    w = max(3, int(s * .1))
    for k in (-.34, -.12, .1, .32):
        d.rectangle((cx + s * k - w / 2, cy - s * .12, cx + s * k + w / 2, cy + s * .3), fill=fg)
    d.rectangle((cx - s * .46, cy + s * .3, cx + s * .46, cy + s * .42), fill=fg)

def _ico_envelope(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.rectangle((cx - s * .46, cy - s * .3, cx + s * .46, cy + s * .3), outline=fg, width=w)
    d.line((cx - s * .46, cy - s * .3, cx, cy + s * .06), fill=fg, width=max(2, w - 1))
    d.line((cx + s * .46, cy - s * .3, cx, cy + s * .06), fill=fg, width=max(2, w - 1))

def _ico_cap(d, cx, cy, s, fg, acc):
    d.polygon([(cx, cy - s * .34), (cx + s * .46, cy - s * .1), (cx, cy + s * .14), (cx - s * .46, cy - s * .1)], fill=fg)
    d.line((cx + s * .4, cy - s * .12, cx + s * .4, cy + s * .3), fill=acc, width=max(2, int(s * .06)))
    d.rectangle((cx + s * .34, cy + s * .3, cx + s * .46, cy + s * .42), fill=acc)

def _ico_balloon(d, cx, cy, s, fg, acc):
    d.ellipse((cx - s * .3, cy - s * .46, cx + s * .3, cy + s * .14), fill=fg)
    d.polygon([(cx - s * .06, cy + s * .14), (cx + s * .06, cy + s * .14), (cx, cy + s * .24)], fill=fg)
    d.line((cx, cy + s * .24, cx - s * .06, cy + s * .36), fill=acc, width=max(2, int(s * .05)))
    d.line((cx - s * .06, cy + s * .36, cx + s * .04, cy + s * .48), fill=acc, width=max(2, int(s * .05)))

def _ico_fork(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    for k in (-.3, -.18, -.06):
        d.line((cx + s * k, cy - s * .44, cx + s * k, cy - s * .1), fill=fg, width=w)
    d.arc((cx - s * .34, cy - s * .24, cx - s * .02, cy + s * .06), 0, 180, fill=fg, width=w)
    d.line((cx - s * .18, cy + s * .05, cx - s * .18, cy + s * .46), fill=fg, width=w)
    d.polygon([(cx + s * .16, cy - s * .46), (cx + s * .3, cy - s * .2), (cx + s * .3, cy + s * .05), (cx + s * .16, cy + s * .05)], fill=fg)
    d.line((cx + s * .23, cy + s * .05, cx + s * .23, cy + s * .46), fill=fg, width=w)

def _ico_car(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .48, cy + s * .16), (cx - s * .44, cy - s * .06), (cx - s * .2, cy - s * .1), (cx - s * .08, cy - s * .3),
               (cx + s * .2, cy - s * .3), (cx + s * .3, cy - s * .1), (cx + s * .48, cy - s * .04), (cx + s * .48, cy + s * .16)], fill=fg)
    d.polygon([(cx - s * .16, cy - s * .1), (cx - s * .06, cy - s * .24), (cx + s * .16, cy - s * .24), (cx + s * .24, cy - s * .1)], fill=acc)
    d.ellipse((cx - s * .38, cy + s * .08, cx - s * .16, cy + s * .3), fill="#1a1a1a")
    d.ellipse((cx + s * .16, cy + s * .08, cx + s * .38, cy + s * .3), fill="#1a1a1a")

def _ico_house(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .46, cy - s * .08), (cx, cy - s * .46), (cx + s * .46, cy - s * .08)], fill=acc)
    d.rectangle((cx - s * .34, cy - s * .08, cx + s * .34, cy + s * .42), fill=fg)
    d.rectangle((cx - s * .08, cy + s * .1, cx + s * .08, cy + s * .42), fill=acc)

def _ico_tag(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .44, cy - s * .1), (cx - s * .1, cy - s * .44), (cx + s * .44, cy - s * .44), (cx + s * .44, cy + s * .1), (cx - s * .1, cy + s * .44)], fill=fg)
    d.ellipse((cx - s * .3, cy - s * .18, cx - s * .16, cy - s * .04), fill=acc)

def _ico_shopfront(d, cx, cy, s, fg, acc):
    n = 5
    for k in range(n):
        x0 = cx - s * .46 + k * (s * .92 / n)
        d.polygon([(x0, cy - s * .4), (x0 + s * .92 / n, cy - s * .4), (x0 + s * .92 / n, cy - s * .12), (x0, cy - s * .12)], fill=fg if k % 2 == 0 else acc)
    d.rectangle((cx - s * .4, cy - s * .12, cx + s * .4, cy + s * .44), outline=fg, width=max(2, int(s * .06)))
    d.rectangle((cx - s * .1, cy + s * .06, cx + s * .1, cy + s * .44), fill=fg)

def _ico_bottle(d, cx, cy, s, fg, acc):
    d.rectangle((cx - s * .09, cy - s * .46, cx + s * .09, cy - s * .18), fill=fg)
    d.rounded_rectangle((cx - s * .22, cy - s * .22, cx + s * .22, cy + s * .46), radius=s * .08, fill=fg)
    d.rectangle((cx - s * .22, cy - s * .02, cx + s * .22, cy + s * .2), fill=acc)

def _ico_fish(d, cx, cy, s, fg, acc):
    d.ellipse((cx - s * .44, cy - s * .2, cx + s * .26, cy + s * .2), fill=fg)
    d.polygon([(cx + s * .22, cy), (cx + s * .46, cy - s * .18), (cx + s * .46, cy + s * .18)], fill=fg)
    d.ellipse((cx - s * .32, cy - s * .08, cx - s * .22, cy + s * .02), fill=acc)
    d.polygon([(cx - s * .1, cy - s * .18), (cx + s * .06, cy - s * .34), (cx + s * .1, cy - s * .16)], fill=fg)

def _ico_burger(d, cx, cy, s, fg, acc):
    d.chord((cx - s * .44, cy - s * .4, cx + s * .44, cy - s * .02), 180, 360, fill=fg)
    d.rectangle((cx - s * .46, cy - s * .04, cx + s * .46, cy + s * .1), fill=acc)
    d.rounded_rectangle((cx - s * .44, cy + s * .12, cx + s * .44, cy + s * .34), radius=s * .08, fill=fg)

def _ico_watch(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.rectangle((cx - s * .12, cy - s * .48, cx + s * .12, cy - s * .26), fill=acc)
    d.rectangle((cx - s * .12, cy + s * .26, cx + s * .12, cy + s * .48), fill=acc)
    d.ellipse((cx - s * .28, cy - s * .28, cx + s * .28, cy + s * .28), fill=fg)
    d.line((cx, cy, cx, cy - s * .16), fill=acc, width=w)
    d.line((cx, cy, cx + s * .12, cy + s * .06), fill=acc, width=w)

def _ico_gift(d, cx, cy, s, fg, acc):
    d.rectangle((cx - s * .4, cy - s * .14, cx + s * .4, cy + s * .42), fill=fg)
    d.rectangle((cx - s * .44, cy - s * .3, cx + s * .44, cy - s * .14), fill=fg)
    d.line((cx, cy - s * .3, cx, cy + s * .42), fill=acc, width=max(3, int(s * .08)))
    d.ellipse((cx - s * .22, cy - s * .46, cx - s * .02, cy - s * .28), outline=acc, width=max(2, int(s * .06)))
    d.ellipse((cx + s * .02, cy - s * .46, cx + s * .22, cy - s * .28), outline=acc, width=max(2, int(s * .06)))

def _ico_mountains(d, cx, cy, s, fg, acc):
    d.ellipse((cx + s * .16, cy - s * .44, cx + s * .4, cy - s * .2), fill=acc)
    d.polygon([(cx - s * .48, cy + s * .4), (cx - s * .1, cy - s * .3), (cx + s * .28, cy + s * .4)], fill=fg)
    d.polygon([(cx - s * .02, cy + s * .4), (cx + s * .26, cy - s * .1), (cx + s * .5, cy + s * .4)], fill=fg)

def _ico_pencil(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .4, cy + s * .28), (cx + s * .24, cy - s * .36), (cx + s * .38, cy - s * .22), (cx - s * .26, cy + s * .42)], fill=fg)
    d.polygon([(cx - s * .4, cy + s * .28), (cx - s * .26, cy + s * .42), (cx - s * .46, cy + s * .48)], fill=acc)
    d.line((cx + s * .24, cy - s * .36, cx + s * .38, cy - s * .22), fill=acc, width=max(2, int(s * .05)))

def _ico_plane(d, cx, cy, s, fg, acc):
    d.polygon([(cx - s * .46, cy + s * .02), (cx + s * .46, cy - s * .34), (cx - s * .04, cy + s * .4)], fill=fg)
    d.line((cx + s * .46, cy - s * .34, cx - s * .04, cy + s * .4), fill=acc, width=max(2, int(s * .04)))
    d.line((cx - s * .04, cy + s * .4, cx - s * .08, cy + s * .12), fill=acc, width=max(2, int(s * .04)))

def _ico_umbrella(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.chord((cx - s * .46, cy - s * .4, cx + s * .46, cy + s * .12), 180, 360, fill=fg)
    d.line((cx, cy - s * .4, cx, cy + s * .34), fill=fg, width=w)
    d.arc((cx - s * .12, cy + s * .22, cx + s * .12, cy + s * .46), 0, 180, fill=fg, width=w)

def _ico_dumbbell(d, cx, cy, s, fg, acc):
    w = max(3, int(s * .08))
    d.line((cx - s * .24, cy, cx + s * .24, cy), fill=fg, width=w)
    for k in (-1, 1):
        d.rectangle((cx + k * s * .28 - s * .07, cy - s * .3, cx + k * s * .28 + s * .07, cy + s * .3), fill=fg)
        d.rectangle((cx + k * s * .4 - s * .05, cy - s * .18, cx + k * s * .4 + s * .05, cy + s * .18), fill=acc)

def _ico_sun(d, cx, cy, s, fg, acc):
    d.ellipse((cx - s * .22, cy - s * .22, cx + s * .22, cy + s * .22), fill=fg)
    for a in range(8):
        t = math.radians(a * 45)
        d.line((cx + math.cos(t) * s * .3, cy + math.sin(t) * s * .3, cx + math.cos(t) * s * .46, cy + math.sin(t) * s * .46), fill=fg, width=max(2, int(s * .06)))

def _ico_flask(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.rectangle((cx - s * .08, cy - s * .44, cx + s * .08, cy - s * .1), outline=fg, width=w)
    d.polygon([(cx - s * .08, cy - s * .1), (cx + s * .08, cy - s * .1), (cx + s * .36, cy + s * .4), (cx - s * .36, cy + s * .4)], outline=fg, width=w)
    d.polygon([(cx - s * .22, cy + s * .14), (cx + s * .22, cy + s * .14), (cx + s * .32, cy + s * .36), (cx - s * .32, cy + s * .36)], fill=acc)

def _ico_phone(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.rounded_rectangle((cx - s * .22, cy - s * .46, cx + s * .22, cy + s * .46), radius=s * .08, outline=fg, width=w)
    d.rectangle((cx - s * .15, cy - s * .34, cx + s * .15, cy + s * .3), fill=acc)
    d.ellipse((cx - s * .04, cy + s * .34, cx + s * .04, cy + s * .42), fill=fg)

def _ico_monitor(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.rectangle((cx - s * .44, cy - s * .4, cx + s * .44, cy + s * .16), outline=fg, width=w)
    d.rectangle((cx - s * .36, cy - s * .32, cx + s * .36, cy + s * .08), fill=acc)
    d.polygon([(cx - s * .06, cy + s * .16), (cx + s * .06, cy + s * .16), (cx + s * .12, cy + s * .34), (cx - s * .12, cy + s * .34)], fill=fg)
    d.line((cx - s * .24, cy + s * .4, cx + s * .24, cy + s * .4), fill=fg, width=w)

def _ico_wrench(d, cx, cy, s, fg, acc):
    w = max(3, int(s * .11))
    d.arc((cx - s * .22, cy - s * .44, cx + s * .22, cy), 305, 235, fill=fg, width=w)
    d.rectangle((cx - w / 2, cy - s * .06, cx + w / 2, cy + s * .46), fill=fg)

def _ico_hammer(d, cx, cy, s, fg, acc):
    d.rectangle((cx - s * .34, cy - s * .44, cx + s * .34, cy - s * .2), fill=fg)
    d.rectangle((cx - s * .06, cy - s * .2, cx + s * .06, cy + s * .44), fill=acc)

def _ico_sandwich(d, cx, cy, s, fg, acc):
    d.rounded_rectangle((cx - s * .46, cy - s * .18, cx + s * .46, cy + s * .18), radius=s * .17, fill=fg)
    for k in (-.26, 0, .26):
        d.line((cx + s * k - s * .08, cy - s * .1, cx + s * k + s * .08, cy + s * .06), fill=acc, width=max(2, int(s * .05)))

def _ico_cake(d, cx, cy, s, fg, acc):
    d.chord((cx - s * .3, cy - s * .34, cx + s * .3, cy + s * .06), 180, 360, fill=fg)
    d.polygon([(cx - s * .3, cy - s * .08), (cx + s * .3, cy - s * .08), (cx + s * .22, cy + s * .4), (cx - s * .22, cy + s * .4)], fill=acc)
    for k in (-.12, 0, .12):
        d.line((cx + s * k, cy - s * .06, cx + s * k * .8, cy + s * .38), fill=fg, width=max(2, int(s * .04)))
    d.ellipse((cx - s * .07, cy - s * .44, cx + s * .07, cy - s * .3), fill=acc)

def _ico_wine(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.polygon([(cx - s * .26, cy - s * .42), (cx + s * .26, cy - s * .42), (cx + s * .18, cy - s * .02), (cx - s * .18, cy - s * .02)], outline=fg, width=w)
    d.polygon([(cx - s * .22, cy - s * .26), (cx + s * .22, cy - s * .26), (cx + s * .16, cy - s * .04), (cx - s * .16, cy - s * .04)], fill=acc)
    d.line((cx, cy - s * .02, cx, cy + s * .3), fill=fg, width=w)
    d.line((cx - s * .2, cy + s * .36, cx + s * .2, cy + s * .36), fill=fg, width=w)

def _ico_card(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.rounded_rectangle((cx - s * .46, cy - s * .3, cx + s * .46, cy + s * .3), radius=s * .06, outline=fg, width=w)
    d.rectangle((cx - s * .46, cy - s * .14, cx + s * .46, cy - s * .02), fill=fg)
    d.rectangle((cx - s * .36, cy + s * .06, cx - s * .2, cy + s * .18), fill=acc)

def _ico_needle(d, cx, cy, s, fg, acc):
    w = max(2, int(s * .06))
    d.line((cx - s * .36, cy + s * .4, cx + s * .3, cy - s * .36), fill=fg, width=w)
    d.ellipse((cx + s * .22, cy - s * .44, cx + s * .38, cy - s * .28), outline=fg, width=w)
    d.arc((cx - s * .44, cy - s * .1, cx + s * .1, cy + s * .46), 200, 320, fill=acc, width=max(2, int(s * .05)))

ICONS = {
    "cross": _ico_cross, "bread": _ico_bread, "drop": _ico_drop, "basket": _ico_basket,
    "sausage": _ico_sausage, "scissors": _ico_scissors, "flower": _ico_flower, "cup": _ico_cup,
    "pizza": _ico_pizza, "cone": _ico_cone, "book": _ico_book, "glasses": _ico_glasses,
    "tooth": _ico_tooth, "gear": _ico_gear, "nail": _ico_nail, "paw": _ico_paw,
    "shoe": _ico_shoe, "hanger": _ico_hanger, "globe": _ico_globe, "doc": _ico_doc,
    "coins": _ico_coins, "star": _ico_star, "bubbles": _ico_bubbles, "key": _ico_key,
    "cart": _ico_cart, "columns": _ico_columns, "envelope": _ico_envelope, "cap": _ico_cap,
    "balloon": _ico_balloon, "fork": _ico_fork, "car": _ico_car, "house": _ico_house,
    "tag": _ico_tag, "shopfront": _ico_shopfront, "bottle": _ico_bottle, "fish": _ico_fish,
    "burger": _ico_burger, "watch": _ico_watch, "gift": _ico_gift, "mountains": _ico_mountains,
    "pencil": _ico_pencil, "plane": _ico_plane, "umbrella": _ico_umbrella, "dumbbell": _ico_dumbbell,
    "sun": _ico_sun, "flask": _ico_flask, "phone": _ico_phone, "monitor": _ico_monitor,
    "wrench": _ico_wrench, "hammer": _ico_hammer, "sandwich": _ico_sandwich, "cake": _ico_cake,
    "wine": _ico_wine, "card": _ico_card, "needle": _ico_needle,
}
# ------------------------------------------------------------ fascia signs
# (text, style, bg, fg, accent, icon, font index); style: box | icon | band | frame
FASCIAS = [
    ("АПТЕКА", "frame", "#f2efe6", "#1f6b3a", "#1f6b3a", "cross", 0),
    ("ХЛЕБАРНИЦА", "icon", "#8a5a2e", "#f3e7cf", "#e8b83a", "bread", 0),
    ("БАНИЦИ", "band", "#2a6f6f", "#f2efe6", "#7fc4c9", "drop", 1),
    ("ХРАНИТЕЛНИ СТОКИ", "icon", "#b3352b", "#f6f1e4", "#e8b83a", "cart", 0),
    ("ПЛОД И ЗЕЛЕНЧУК", "icon", "#2e6b3e", "#f6f1e4", "#e07b39", "basket", 0),
    ("МЕСО", "icon", "#7e2622", "#f0dcc0", "#c96a1f", "sausage", 1),
    ("ФРИЗЬОР", "band", "#28527e", "#f2efe6", "#b3352b", "scissors", 0),
    ("КОЗМЕТИКА", "box", "#e3c3cc", "#5d3a4a", "#8a5a6e", None, 0),
    ("ЦВЕТЯ", "icon", "#1f4d33", "#f2efe6", "#d98a9c", "flower", 0),
    ("КАФЕ", "icon", "#4a2f21", "#e8d9b8", "#c99a2e", "cup", 2),
    ("ПИЦА", "band", "#b3352b", "#f6f1e4", "#2e6b3e", "pizza", 0),
    ("ДЮНЕР", "icon", "#c96a1f", "#2b1c10", "#f2efe6", "cone", 1),
    ("КНИЖАРНИЦА", "icon", "#1f3f66", "#e8d9a8", "#c99a2e", "book", 3),
    ("ОПТИКА", "frame", "#f4f2ea", "#23211e", "#28527e", "glasses", 0),
    ("ЗЪБОЛЕКАР", "icon", "#cfe0ea", "#1f3f66", "#2a6f6f", "tooth", 0),
    ("АВТОЧАСТИ", "box", "#3a3d40", "#e8b83a", "#8a8f94", "gear", 0),
    ("ЖЕЛЕЗАРИЯ", "band", "#e8b83a", "#23211e", "#23211e", "nail", 1),
    ("ЗООМАГАЗИН", "icon", "#2e6b3e", "#f2efe6", "#8a5a2e", "paw", 0),
    ("ОБУВКИ", "icon", "#28527e", "#f2efe6", "#e8b83a", "shoe", 0),
    ("ДРЕХИ ВТОРА УПОТРЕБА", "icon", "#e8e2d2", "#7e2622", "#28527e", "hanger", 0),
    ("ИНТЕРНЕТ", "box", "#17181a", "#39c2e0", "#2a6f6f", "globe", 1),
    ("НОТАРИУС", "frame", "#efe8d6", "#4a3a22", "#a8862e", "doc", 3),
    ("ЗАЛОЖНА КЪЩА", "icon", "#5d2a35", "#e8c86e", "#c99a2e", "coins", 2),
    ("ЛОТАРИЯ", "icon", "#1e7a46", "#f2efe6", "#e8b83a", "star", 0),
    ("ПЕРАЛНЯ", "icon", "#3a7ca8", "#f2efe6", "#2a5f85", "bubbles", 1),
    ("КЛЮЧАР", "box", "#e8b83a", "#23211e", "#7e2622", "key", 0),
    ("СУПЕРМАРКЕТ", "band", "#b3352b", "#f6f1e4", "#e8b83a", "cart", 0),
    ("БАНКА", "frame", "#1f3f66", "#f2f2ee", "#c99a2e", "columns", 2),
    ("ПОЩА", "icon", "#2e7d43", "#f2efe6", "#e8d9a8", "envelope", 0),
    ("УЧИЛИЩЕ", "frame", "#f2f0e6", "#1f3f66", "#b3352b", "cap", 0),
    ("ДЕТСКА ГРАДИНА", "band", "#e07b39", "#fdf6e8", "#2a6f6f", "balloon", 1),
    ("БОЛНИЦА", "frame", "#f4f2ea", "#23211e", "#b3352b", "cross", 0),
    ("РЕСТОРАНТ", "frame", "#33201c", "#e0c078", "#a8862e", "fork", 3),
    ("ПАРКИНГ", "icon", "#28527e", "#f2efe6", "#f2efe6", "car", 0),
    ("ПОД НАЕМ", "box", "#f2efe6", "#b3352b", "#28527e", "house", 0),
    ("ПРОДАВА СЕ", "box", "#f2efe6", "#b3352b", "#23211e", "tag", 0),
    ("МАГАЗИН", "icon", "#28527e", "#f2efe6", "#e8b83a", "shopfront", 0),
    ("МАГАЗИН 24/7", "box", "#17181a", "#e8b83a", "#39c2e0", None, 1),
    ("ПЕКАРНА", "icon", "#e9dcc0", "#6b4a2f", "#c99a2e", "bread", 2),
    ("МЛЯКОПРОДУКТИ", "icon", "#cfe0ea", "#1f3f66", "#f2efe6", "bottle", 0),
    ("МЕСНИ ИЗДЕЛИЯ", "icon", "#7e2622", "#f0dcc0", "#e8b83a", "sausage", 2),
    ("РИБА", "icon", "#2a6f6f", "#f2efe6", "#e8b83a", "fish", 1),
    ("БЪРЗА ХРАНА", "icon", "#c96a1f", "#fdf3e3", "#b3352b", "burger", 0),
    ("КАФЕНА", "band", "#6b4a2f", "#e8d9b8", "#c99a2e", "cup", 0),
    ("ПИЦЕРИЯ", "band", "#f2efe6", "#b3352b", "#2e6b3e", "pizza", 2),
    ("БАР", "box", "#23211e", "#e8b83a", "#b3352b", "cup", 1),
    ("ДРОГЕРИЯ", "box", "#e9e2ee", "#5d4a7e", "#8a5a6e", "shopfront", 1),
    ("ЧАСОВНИК", "box", "#17181a", "#e0c078", "#8a8f94", "watch", 2),
    ("БУТИК", "box", "#8a6478", "#f0e4e8", "#e0c078", "hanger", 3),
    ("ДРАПЕРИЯ", "icon", "#3f6e63", "#efe8d6", "#c99a2e", "needle", 0),
    ("ДЕТСКИ ДРЕХИ", "icon", "#d98a9c", "#5d2a35", "#f2efe6", "hanger", 1),
    ("ИГРАЧКИ", "box", "#e07b39", "#fdf3e3", "#2a6f6f", "balloon", 0),
    ("ПОДАРЪЦИ", "icon", "#b3352b", "#f6f1e4", "#e8b83a", "gift", 0),
    ("СУВЕНИРИ", "icon", "#3a8a8c", "#f2efe6", "#e8b83a", "mountains", 1),
    ("КНИГИ", "box", "#1f3f66", "#f2efe6", "#c99a2e", "book", 0),
    ("КАНЦЕЛАРСКИ", "icon", "#f2f0e6", "#28527e", "#b3352b", "pencil", 0),
    ("ВИНО", "box", "#5d1f2a", "#e8d9b8", "#c99a2e", "wine", 3),
    ("ТУРИСТИЧЕСКА АГЕНЦИЯ", "icon", "#3a7ca8", "#f6f4ea", "#e8b83a", "plane", 0),
    ("ЗАСТРАХОВАНЕ", "icon", "#28527e", "#f2efe6", "#e8b83a", "umbrella", 0),
    ("НЕДОВИЖИМОСТИ", "icon", "#6b4a2f", "#efe6d2", "#c99a2e", "house", 2),
    ("ШИЕ", "box", "#7a4a2f", "#efe2cc", "#e8b83a", "needle", 1),
    ("АВТОСЕРВИЗ", "box", "#3a3d40", "#e8b83a", "#c96a1f", "wrench", 0),
    ("ФИТНЕС", "box", "#26262a", "#e05a4a", "#8a8f94", "dumbbell", 1),
    ("КРАСОТА", "icon", "#c76e84", "#fdf2f4", "#5d2a35", "flower", 2),
    ("СОЛЯРИУМ", "box", "#d97a1f", "#fdf3e3", "#e8b83a", "sun", 0),
    ("МАНИКЮР", "box", "#8a6478", "#f4e8ec", "#e0c078", "bubbles", 2),
    ("ЛАБОРАТОРИЯ", "frame", "#f2f4f2", "#1f6b6b", "#2a6f6f", "flask", 0),
    ("КЛИНИКА", "frame", "#f4f2ea", "#1f5f8a", "#1f5f8a", "cross", 0),
    ("СТРОИТЕЛНИ МАТЕРИАЛИ", "box", "#c96a1f", "#23211e", "#f2efe6", None, 0),
    ("МОБИЛНИ ТЕЛЕФОНИ", "icon", "#17181a", "#f2f2f2", "#39c2e0", "phone", 1),
    ("КОМПЮТРИ", "icon", "#28527e", "#f2f2f2", "#e8b83a", "monitor", 0),
    ("РЕМОНТ", "box", "#e8b83a", "#23211e", "#b3352b", "hammer", 1),
    ("ЗАКУСКА", "icon", "#f2efe6", "#b3352b", "#e8b83a", "sandwich", 0),
    ("СЛАДКАРНИЦА", "icon", "#e5c3cb", "#6b4a2f", "#b3352b", "cake", 2),
    ("КИСЕЛИ НАПИТКИ", "box", "#d97a1f", "#fdf3e3", "#2e6b3e", "bottle", 1),
    ("ХЛЕБАРНИЦА", "box", "#e8b83a", "#5d3a1a", "#7e2622", "bread", 1),
    ("АПТЕКА", "icon", "#1f6b3a", "#f2f6ef", "#155a2e", "cross", 1),
    ("КАФЕ", "box", "#e5dbc4", "#4a2f21", "#8a5a2e", "cup", 3),
    ("ПИЦА", "frame", "#f6f1e4", "#b3352b", "#2e6b3e", "pizza", 1),
    ("МАГАЗИН", "icon", "#2e6b3e", "#f2f6ef", "#e8b83a", "shopfront", 1),
    ("ДЮНЕР", "box", "#f4ead8", "#c96a1f", "#7e2622", "cone", 0),
    ("СУПЕРМАРКЕТ", "box", "#e8b83a", "#b3352b", "#1f3f66", "cart", 1),
    ("МЕБЕЛ", "box", "#6b4a2f", "#efe6d2", "#c99a2e", None, 2),
    ("БИЖУТЕРИЯ", "box", "#17181a", "#e0c078", "#c99a2e", "star", 2),
    ("ФРИЗЬОР", "icon", "#b3352b", "#f6f1e4", "#28527e", "scissors", 1),
    ("ЦВЕТЯ", "frame", "#f2f4ee", "#2e6b3e", "#d98a9c", "flower", 1),
    ("ОБУВКИ", "box", "#f2f2ee", "#28527e", "#b3352b", "shoe", 2),
    ("ЗАЛОЖНА КЪЩА", "box", "#17181a", "#e8b83a", "#b3352b", "coins", 1),
    ("БАНКОМАТ", "icon", "#1f3f66", "#f2f2f2", "#e8b83a", "card", 0),
    ("ПЕРАЛНЯ", "box", "#1f3f66", "#f2f2f2", "#7fc4c9", "bubbles", 0),
]
assert len(FASCIAS) == FCOLS * FROWS, len(FASCIAS)

# ---------------------------------------------------------- square cell paint
def _sq_bg(d, x, y, color):
    d.rectangle((x, y, x + SQ, y + SQ), fill=color)

def _sq_border(d, x, y, color, w=3, inset=4):
    d.rectangle((x + inset, y + inset, x + SQ - inset, y + SQ - inset), outline=color, width=w)

def sq_poster_sale(d, x, y):
    _sq_bg(d, x, y, "#b3352b"); _sq_border(d, x, y, "#f2efe6", 3, 6)
    text_block(d, "ПРОДАЖБА", x + 80, y + 34, 140, 30, "#f6e9c8", 26)
    text_block(d, "50%", x + 80, y + 86, 140, 56, "#f6f1e4", 54)

def sq_poster_concert(d, x, y):
    _sq_bg(d, x, y, "#1f3f66"); _sq_border(d, x, y, "#e8b83a", 3, 6)
    text_block(d, "КОНЦЕРТ", x + 80, y + 30, 140, 26, "#f2efe6", 24)
    d.ellipse((x + 52, y + 66, x + 72, y + 86), fill="#e8b83a")
    d.ellipse((x + 88, y + 74, x + 108, y + 94), fill="#e8b83a")
    d.line((x + 72, y + 66, x + 72, y + 46), fill="#e8b83a", width=4)
    d.line((x + 108, y + 74, x + 108, y + 54), fill="#e8b83a", width=4)
    d.line((x + 72, y + 46, x + 108, y + 54), fill="#e8b83a", width=5)
    for k in range(3):
        d.line((x + 34, y + 112 + k * 12, x + 126, y + 112 + k * 12), fill="#8fa3bd", width=3)

def sq_poster_loto(d, x, y):
    _sq_bg(d, x, y, "#1e7a46"); _sq_border(d, x, y, "#f2efe6", 3, 6)
    text_block(d, "ЛОТО", x + 80, y + 28, 130, 26, "#f2efe6", 26)
    d.ellipse((x + 44, y + 56, x + 116, y + 128), fill="#f2efe6")
    pts = []
    for a in range(10):
        r = 26 if a % 2 == 0 else 11
        t = math.radians(a * 36 - 90)
        pts.append((x + 80 + math.cos(t) * r, y + 92 + math.sin(t) * r))
    d.polygon(pts, fill="#1e7a46")
    text_block(d, "5/42", x + 80, y + 143, 120, 18, "#e8d9a8", 16)

def sq_notice(d, x, y):
    _sq_bg(d, x, y, "#ece7da")
    d.rectangle((x + 14, y + 12, x + 146, y + 148), fill="#f7f4ea", outline="#b9b2a0", width=2)
    text_block(d, "ОБЯВЛЕНИЕ", x + 80, y + 30, 120, 20, "#23211e", 18)
    d.line((x + 26, y + 44, x + 134, y + 44), fill="#8a8578", width=2)
    for k in range(6):
        w = 108 if k % 3 else 92
        d.line((x + 26, y + 58 + k * 14, x + 26 + w, y + 58 + k * 14), fill="#9a958a", width=3)
    d.ellipse((x + 96, y + 112, x + 136, y + 140), outline="#b3352b", width=3)

def sq_hours(d, x, y):
    _sq_bg(d, x, y, "#f4f2ea"); _sq_border(d, x, y, "#28527e", 3, 5)
    text_block(d, "РАБОТНО ВРЕМЕ", x + 80, y + 26, 140, 22, "#1f3f66", 18)
    d.line((x + 20, y + 40, x + 140, y + 40), fill="#1f3f66", width=2)
    text_block(d, "08:00 – 20:00", x + 80, y + 66, 146, 26, "#23211e", 19)
    text_block(d, "събота", x + 80, y + 98, 130, 18, "#4a4740", 15)
    text_block(d, "08:00 – 14:00", x + 80, y + 118, 130, 18, "#4a4740", 15)
    text_block(d, "неделя: почивен", x + 80, y + 140, 140, 16, "#8a352b", 13)

def _house_num(d, x, y, num, street):
    _sq_bg(d, x, y, "#e9e5d8")
    d.rectangle((x + 10, y + 10, x + 150, y + 150), fill="#f6f4ec", outline="#3a3d40", width=3)
    text_block(d, num, x + 80, y + 66, 130, 60, "#1c1c1e", 56)
    text_block(d, street, x + 80, y + 126, 130, 20, "#3a3d40", 14)

def sq_num_24(d, x, y): _house_num(d, x, y, "24", "ул. Дойран")
def sq_num_13(d, x, y): _house_num(d, x, y, "13", "бул. Гоце Делчев")

def sq_give_way(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.polygon([(x + 80, y + 148), (x + 12, y + 22), (x + 148, y + 22)], fill="#b3352b")
    d.polygon([(x + 80, y + 128), (x + 30, y + 34), (x + 130, y + 34)], fill="#f4f2ea")

def sq_priority(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.polygon([(x + 80, y + 8), (x + 152, y + 80), (x + 80, y + 152), (x + 8, y + 80)], fill="#f4f2ea")
    d.polygon([(x + 80, y + 22), (x + 138, y + 80), (x + 80, y + 138), (x + 22, y + 80)], fill="#e8b83a")

def sq_no_parking(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.ellipse((x + 10, y + 10, x + 150, y + 150), fill="#f4f2ea")
    d.ellipse((x + 10, y + 10, x + 150, y + 150), outline="#b3352b", width=14)
    d.ellipse((x + 24, y + 24, x + 136, y + 136), fill="#28527e")
    t = math.radians(45)
    r = 56 * .92
    d.line((x + 80 - math.cos(t) * r, y + 80 - math.sin(t) * r, x + 80 + math.cos(t) * r, y + 80 + math.sin(t) * r), fill="#b3352b", width=12)

def sq_crossing(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.rectangle((x + 8, y + 8, x + 152, y + 152), fill="#28527e")
    d.polygon([(x + 80, y + 20), (x + 144, y + 140), (x + 16, y + 140)], fill="#f4f2ea")
    for k in range(4):
        d.rectangle((x + 42 + k * 20, y + 118, x + 54 + k * 20, y + 134), fill="#1c1c1e")
    d.ellipse((x + 72, y + 44, x + 88, y + 60), fill="#1c1c1e")
    d.line((x + 80, y + 60, x + 78, y + 92), fill="#1c1c1e", width=5)
    d.line((x + 78, y + 92, x + 68, y + 112), fill="#1c1c1e", width=5)
    d.line((x + 78, y + 92, x + 90, y + 110), fill="#1c1c1e", width=5)
    d.line((x + 80, y + 68, x + 66, y + 82), fill="#1c1c1e", width=4)
    d.line((x + 80, y + 68, x + 94, y + 80), fill="#1c1c1e", width=4)

def sq_speed_40(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.ellipse((x + 12, y + 12, x + 148, y + 148), fill="#f4f2ea")
    d.ellipse((x + 12, y + 12, x + 148, y + 148), outline="#b3352b", width=15)
    text_block(d, "40", x + 80, y + 80, 100, 60, "#1c1c1e", 56)

def sq_oneway(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.rectangle((x + 6, y + 40, x + 154, y + 120), fill="#28527e")
    d.rectangle((x + 24, y + 70, x + 96, y + 90), fill="#f4f2ea")
    d.polygon([(x + 92, y + 52), (x + 140, y + 80), (x + 92, y + 108)], fill="#f4f2ea")

def sq_no_entry(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.ellipse((x + 10, y + 10, x + 150, y + 150), fill="#b3352b")
    d.rectangle((x + 30, y + 70, x + 130, y + 90), fill="#f4f2ea")

def sq_bus_stop(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.rectangle((x + 8, y + 8, x + 152, y + 152), fill="#28527e")
    d.rounded_rectangle((x + 34, y + 30, x + 126, y + 92), radius=10, fill="#f4f2ea")
    d.rectangle((x + 42, y + 40, x + 118, y + 62), fill="#28527e")
    d.rectangle((x + 34, y + 70, x + 126, y + 78), fill="#e8b83a")
    d.ellipse((x + 46, y + 84, x + 62, y + 100), fill="#1c1c1e")
    d.ellipse((x + 98, y + 84, x + 114, y + 100), fill="#1c1c1e")
    text_block(d, "СПИРКА", x + 80, y + 126, 130, 24, "#f4f2ea", 22)

def sq_metro(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.rounded_rectangle((x + 10, y + 10, x + 150, y + 150), radius=18, fill="#1f3f8f")
    text_block(d, "М", x + 80, y + 80, 110, 90, "#f4f2ea", 84)

def sq_red_cross(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.rectangle((x + 8, y + 8, x + 152, y + 152), fill="#f6f4ec", outline="#b9b2a0", width=2)
    d.rectangle((x + 66, y + 30, x + 94, y + 130), fill="#c22f28")
    d.rectangle((x + 30, y + 66, x + 130, y + 94), fill="#c22f28")

def sq_parking_p(d, x, y):
    _sq_bg(d, x, y, "#20211f")
    d.rectangle((x + 8, y + 8, x + 152, y + 152), fill="#28527e")
    text_block(d, "P", x + 80, y + 80, 100, 100, "#f4f2ea", 96)

def _street_plate(d, x, y, text):
    _sq_bg(d, x, y, "#20211f")
    d.rounded_rectangle((x + 4, y + 44, x + 156, y + 116), radius=6, fill="#f2f1ea", outline="#2f3236", width=3)
    text_block(d, text, x + 80, y + 80, 140, 60, "#1c1c1e", 24, max_lines=2)

SQUARES = [
    ("poster_sale", sq_poster_sale), ("poster_concert", sq_poster_concert), ("poster_loto", sq_poster_loto),
    ("notice", sq_notice), ("hours", sq_hours), ("num_24", sq_num_24), ("num_13", sq_num_13),
    ("give_way", sq_give_way), ("priority", sq_priority), ("no_parking", sq_no_parking),
    ("crossing", sq_crossing), ("speed_40", sq_speed_40), ("oneway", sq_oneway), ("no_entry", sq_no_entry),
    ("bus_stop", sq_bus_stop), ("metro", sq_metro), ("red_cross", sq_red_cross), ("parking_p", sq_parking_p),
    ("street_doiiran", lambda d, x, y: _street_plate(d, x, y, "ул. Дойран")),
    ("street_gotse_delchev", lambda d, x, y: _street_plate(d, x, y, "бул. Гоце Делчев")),
    ("street_kyustendil", lambda d, x, y: _street_plate(d, x, y, "ул. Кюстендил")),
    ("street_boris", lambda d, x, y: _street_plate(d, x, y, "бул. Цар Борис III")),
    ("street_pirin", lambda d, x, y: _street_plate(d, x, y, "ул. Пирин")),
    ("street_bulgaria", lambda d, x, y: _street_plate(d, x, y, "бул. България")),
]
# ------------------------------------------------------------- fascia painter
def draw_fascia(d, x0, y0, spec):
    text, style, bg, fg, acc, icon, fidx = spec
    d.rectangle((x0, y0, x0 + CW, y0 + CH), fill=bg)
    ic = ICONS.get(icon) if icon else None
    tx0, tx1, ty0, ty1 = x0 + 12, x0 + CW - 12, y0 + 6, y0 + CH - 6
    if style == "band":
        d.rectangle((x0, y0, x0 + CW, y0 + 13), fill=acc)
        d.rectangle((x0, y0 + CH - 6, x0 + CW, y0 + CH), fill=acc)
        tx0, tx1, ty0, ty1 = x0 + 10, x0 + CW - 10, y0 + 15, y0 + CH - 8
    elif style == "frame":
        d.rectangle((x0 + 5, y0 + 5, x0 + CW - 5, y0 + CH - 5), outline=acc, width=4)
        tx0, tx1, ty0, ty1 = x0 + 14, x0 + CW - 14, y0 + 10, y0 + CH - 10
    if style == "icon":
        d.rectangle((x0, y0, x0 + CH, y0 + CH), fill=acc)
        if ic: ic(d, x0 + CH / 2, y0 + CH / 2, 60, fg, bg)
        tx0, tx1 = x0 + CH + 10, x0 + CW - 10
    elif ic:
        ic(d, x0 + 44, y0 + CH / 2, 52, fg, acc)
        tx0 = x0 + 76
    text_block(d, text, (tx0 + tx1) / 2, (ty0 + ty1) / 2, tx1 - tx0, ty1 - ty0, fg, 46, fidx, max_lines=2)

# ------------------------------------------------------------- key resolution
def _norm(s):
    s = str(s).strip().lower()
    for a, b in (("‘", "'"), ("’", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-")):
        s = s.replace(a, b)
    return " ".join(s.split())

KIND_MAP = {
    "shop=bakery": "ХЛЕБАРНИЦА", "craft=baker": "ХЛЕБАРНИЦА", "shop=pastry": "ПЕКАРНА",
    "shop=butcher": "МЕСО", "craft=butcher": "МЕСО", "shop=deli": "МЕСНИ ИЗДЕЛИЯ",
    "shop=greengrocer": "ПЛОД И ЗЕЛЕНЧУК", "shop=farm": "ПЛОД И ЗЕЛЕНЧУК", "amenity=marketplace": "ПЛОД И ЗЕЛЕНЧУК",
    "shop=hairdresser": "ФРИЗЬОР", "shop=cosmetics": "КОЗМЕТИКА", "shop=perfumery": "КОЗМЕТИКА",
    "shop=beauty": "КРАСОТА", "shop=massage": "КРАСОТА", "shop=florist": "ЦВЕТЯ",
    "amenity=cafe": "КАФЕ", "shop=coffee": "КАФЕ", "amenity=fast_food": "БЪРЗА ХРАНА",
    "shop=pasta_salad": "БЪРЗА ХРАНА", "shop=sandwich": "ЗАКУСКА", "shop=ice_cream": "СЛАДКАРНИЦА",
    "amenity=restaurant": "РЕСТОРАНТ", "amenity=bar": "БАР", "amenity=pub": "БАР",
    "shop=books": "КНИЖАРНИЦА", "amenity=library": "КНИГИ", "shop=optician": "ОПТИКА",
    "amenity=dentist": "ЗЪБОЛЕКАР", "amenity=pharmacy": "АПТЕКА", "shop=chemist": "АПТЕКА",
    "shop=medical_supply": "АПТЕКА", "shop=health_food": "ХРАНИТЕЛНИ СТОКИ",
    "shop=car_parts": "АВТОЧАСТИ", "shop=tyres": "АВТОЧАСТИ", "shop=car_repair": "АВТОСЕРВИЗ",
    "amenity=bank": "БАНКА", "amenity=atm": "БАНКОМАТ", "amenity=post_office": "ПОЩА",
    "shop=convenience": "ХРАНИТЕЛНИ СТОКИ", "shop=supermarket": "СУПЕРМАРКЕТ",
    "shop=department_store": "СУПЕРМАРКЕТ", "shop=mall": "СУПЕРМАРКЕТ",
    "shop=clothes": "БУТИК", "shop=boutique": "БУТИК", "craft=tailor": "БУТИК", "shop=fashion": "БУТИК",
    "shop=shoes": "ОБУВКИ", "shop=shoe_repair": "ОБУВКИ", "craft=shoemaker": "ОБУВКИ",
    "shop=pet": "ЗООМАГАЗИН", "shop=pet_grooming": "ЗООМАГАЗИН", "shop=alcohol": "ВИНО",
    "shop=beverages": "ВИНО", "shop=dairy": "МЛЯКОПРОДУКТИ", "shop=cheese": "МЛЯКОПРОДУКТИ",
    "shop=hardware": "ЖЕЛЕЗАРИЯ", "shop=doityourself": "ЖЕЛЕЗАРИЯ", "shop=joiner": "МЕБЕЛ", "craft=carpenter": "МЕБЕЛ",
    "shop=stationery": "КАНЦЕЛАРСКИ", "shop=furniture": "МЕБЕЛ", "shop=interior_decoration": "МЕБЕЛ",
    "shop=gift": "ПОДАРЪЦИ", "shop=lottery": "ЛОТАРИЯ", "shop=money_lender": "ЗАЛОЖНА КЪЩА",
    "amenity=pawnbroker": "ЗАЛОЖНА КЪЩА", "amenity=launderette": "ПЕРАЛНЯ", "shop=laundry": "ПЕРАЛНЯ",
    "amenity=kindergarten": "ДЕТСКА ГРАДИНА", "amenity=school": "УЧИЛИЩЕ", "amenity=prep_school": "УЧИЛИЩЕ",
    "amenity=college": "УЧИЛИЩЕ", "amenity=hospital": "БОЛНИЦА", "amenity=clinic": "КЛИНИКА",
    "amenity=doctors": "КЛИНИКА", "healthcare=laboratory": "ЛАБОРАТОРИЯ",
    "leisure=fitness_centre": "ФИТНЕС", "shop=travel_agency": "ТУРИСТИЧЕСКА АГЕНЦИЯ",
    "office=estate_agent": "НЕДОВИЖИМОСТИ", "office=insurance": "ЗАСТРАХОВАНЕ",
    "office=it": "КОМПЮТРИ", "craft=electronics_repair": "РЕМОНТ", "shop=jewelry": "БИЖУТЕРИЯ",
    "shop=watch": "ЧАСОВНИК", "shop=kiosk": "МАГАЗИН", "shop=variety_store": "МАГАЗИН",
    "shop=general": "МАГАЗИН", "shop=yes": "МАГАЗИН", "shop": "МАГАЗИН",
    "amenity=vending_machine": "МАГАЗИН 24/7", "shop=vacant": "ПОД НАЕМ",
}
KIND_BASE = {}
for _k, _v in KIND_MAP.items():
    KIND_BASE.setdefault(_k.split("=", 1)[-1], _v)
EXTRA = {
    "ул. дойран": "street_doiiran", "бул. гоце делчев": "street_gotse_delchev",
    "ул. кюстендил": "street_kyustendil", "бул. цар борис iii": "street_boris",
    "ул. пирин": "street_pirin", "бул. българия": "street_bulgaria",
    "метро": "metro", "metro": "metro", "m": "metro", "спирка": "bus_stop",
    "автобусна спирка": "bus_stop", "bus stop": "bus_stop", "bus_stop": "bus_stop",
    "give way": "give_way", "priority road": "priority", "no parking": "no_parking",
    "crossing": "crossing", "zebra": "crossing", "speed limit": "speed_40",
    "one way": "oneway", "no entry": "no_entry", "red cross": "red_cross",
    "opening hours": "hours", "working hours": "hours",
}
GENERIC = ["магазин", "магазин 24/7"]

# spelling variants / shorter shop words -> canonical atlas text
ALIAS = {
    "баница": "баници", "продукти": "хранителни стоки",
    "зеленчуци": "плод и зеленчук", "зеленчук": "плод и зеленчук",
    "коласарница": "месни изделия", "козиметика": "козметика",
    "застрахование": "застраховане",
    "зъбен лекар": "зъболекар", "лекар": "клиника",
    "мобилни": "мобилни телефони", "телефони": "мобилни телефони",
    "електроника": "компютри", "имоти": "недовижимости",
    "бисери": "бижутерия", "захапка": "бърза храна",
    "дрихи": "бутик",
    "минимаркет": "супермаркет",
    "праене": "пералня",
}

CELL_RECT, TEXT_CELL, WORDS = {}, {}, []
def _registry():
    if CELL_RECT: return
    for i, (text, *_rest) in enumerate(FASCIAS):
        name = f"f{i:02d}"
        CELL_RECT[name] = ((i % FCOLS) * CW, (i // FCOLS) * CH, (i % FCOLS) * CW + CW, (i // FCOLS) * CH + CH)
        TEXT_CELL.setdefault(_norm(text), name)
    for j, (name, _fn) in enumerate(SQUARES):
        CELL_RECT[name] = ((j % SCOLS) * SQ, SQ_Y0 + (j // SCOLS) * SQ, (j % SCOLS) * SQ + SQ, SQ_Y0 + (j // SCOLS) * SQ + SQ)
    WORDS.extend(sorted((w for w in TEXT_CELL if len(w) >= 4), key=len, reverse=True))
_registry()

def _cell_of(text):
    t = text.lower()
    return TEXT_CELL.get(ALIAS.get(t, t), TEXT_CELL["магазин"])

def resolve(key):
    """Map any key (name, OSM kind, free text) to a cell name."""
    k = _norm(key) if key is not None else ""
    _registry()
    if k in CELL_RECT: return k
    if k in TEXT_CELL: return TEXT_CELL[k]
    if k in ALIAS: return TEXT_CELL[ALIAS[k]]
    if k in KIND_MAP: return _cell_of(KIND_MAP[k])
    if k in EXTRA: return EXTRA[k]
    if "=" in k:
        left, _, right = k.partition("=")
        if right in KIND_BASE: return _cell_of(KIND_BASE[right])
        if right == "yes" and left in ("shop", "craft"): return TEXT_CELL["магазин"]
    for w in WORDS:
        if w in k: return TEXT_CELL[w]
    n = int(hashlib.md5(k.encode("utf-8")).hexdigest(), 16)
    return TEXT_CELL[GENERIC[n % len(GENERIC)]]

INSET = 0.75
def sign_uv(key):
    """4 UV corners (lower-left, lower-right, upper-right, upper-left) of the
    cell that fits key. Viewer textures have flipY=false: v=0 is the TOP row,
    so the lower world corners get the larger v."""
    x0, y0, x1, y1 = CELL_RECT[resolve(key)]
    u0, u1 = (x0 + INSET) / SIZE, (x1 - INSET) / SIZE
    vt, vb = (y0 + INSET) / SIZE, (y1 - INSET) / SIZE
    return [(u0, vb), (u1, vb), (u1, vt), (u0, vt)]

# ---------------------------------------------------------------------- build
def main():
    img = Image.new("RGB", (SIZE, SIZE), "#23241f")
    d = ImageDraw.Draw(img)
    for i, spec in enumerate(FASCIAS):
        x0, y0 = (i % FCOLS) * CW, (i // FCOLS) * CH
        draw_fascia(d, x0, y0, spec)
    for j, (name, fn) in enumerate(SQUARES):
        fn(d, (j % SCOLS) * SQ, SQ_Y0 + (j // SCOLS) * SQ)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, "WEBP", quality=92, method=4)
    print(f"wrote {os.path.relpath(OUT, HERE)}: {len(FASCIAS)} fascia signs + {len(SQUARES)} square cells")

if __name__ == "__main__":
    main()