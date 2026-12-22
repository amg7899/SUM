"""Shot 1 and shot 2 frames on the car park with the three charging bays.

E  (shot 1 start): BOX-bays.jpg with the Box taken away. Inside the Box's
   footprint (its silhouette, contact shadow and red reflection on the wet
   asphalt, which ends by row 756) comes the same photo without the Box,
   BOX-Snimka-1.jpg, cleaned of its parking lines by
   `clean_plate.py BOX-Snimka-1.jpg S1CLEAN.png --empty`.
F1 (shot 1 end): the truck carrying the Box, cut from BOX-Snimka-2.jpg, on E.
F2 (shot 2 start): the same truck with its bed empty, 510 px to the left,
   on BOX-bays.jpg (the Box on the ground), as in shot2.py.

With HEAD (since 2026-12-22 the Box stands at the head of the bays, behind
the truck: `move_box.py`, box/BOX-head.jpg) the truck stops in front of the
bays in both: F1 is the truck carrying the Box 510 px to the left, on E, and
F2 the empty truck at that same place, on HEAD; under the dip to black
between the clips only the Box moves, from the bed to its spot.

The truck's body is opaque. The ground around and under it (its shadow, the
headlight pool, its reflections on the wet asphalt) is carried over as light,
low-passed from Snimka-2 against Snimka-1: the plate is multiplied by the
darkening and the brightening is added, so the bays and their lines show
through the truck's shadow instead of the old bare asphalt.

usage: python3 trucks_bays.py S1CLEAN.png OUTDIR [HEAD]
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_fill_holes, gaussian_filter, label

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = os.path.normpath(os.path.join(HERE, '..', '..', 'box'))
S1C_P, OUT = sys.argv[1], sys.argv[2]
HEAD = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(OUT, exist_ok=True)
DX = 510  # shot 2: the empty truck stands this far left of its shot 1 place


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float64)


S1 = load(os.path.join(BOX, 'BOX-Snimka-1.jpg'))
S2 = load(os.path.join(BOX, 'BOX-Snimka-2.jpg'))
BAYS = load(os.path.join(BOX, 'BOX-bays.jpg'))
S1C = load(S1C_P)
H, W, _ = S2.shape

# ------------------------------------------------------------------ E
# the Box's footprint: x 815-1243 (its edges), down to its reflection's end
R = np.zeros((H, W))
R[396:766, 812:1246] = 1.0
R = gaussian_filter(R, 1.5)
fade = np.clip((766 - np.arange(H)) / 22.0, 0.0, 1.0)[:, None]   # bottom: soft, the two agree there
R = np.minimum(R, np.where(np.arange(H)[:, None] >= 744, fade, 1.0))
# the Box's shadow on the asphalt to its right (x 1244-1290, y 625-690, up to
# 15 levels darker); the two plates agree around it, so a wide soft edge
P = np.zeros((H, W))
P[612:704, 1236:1302] = 1.0
R = np.maximum(R, gaussian_filter(P, 6.0))
E = BAYS * (1 - R[..., None]) + S1C * R[..., None]

# ------------------------------------------------------------------ the truck
# shot2.py's outline of the truck without its Box, but cut at the chassis
# between the wheels (the old outline kept the shaded ground there, which
# would hide the bays): mudflap, pipes, tank, pipes, rear axle.
BODY = [
    (579, 607), (579, 575), (584, 545), (585, 500), (592, 495), (602, 487),
    (656, 405), (664, 399), (672, 396), (682, 394), (683, 388), (690, 385),
    (708, 385), (715, 389), (716, 394), (785, 395), (789, 391), (812, 390),
    (816, 394), (816, 505), (1256, 505), (1256, 497), (1268, 497),
    # rear corner post, then under the bed: the chassis ends at x 1243, the
    # tail light hangs below it; the ground shows through around the bracket,
    # the underrun bar and the spring hanger; mudflap behind the rear tyre
    (1268, 562), (1266.8, 564), (1257.5, 564), (1257, 562.3), (1243.8, 562.3),
    (1243.8, 569.3), (1256, 569.3), (1256, 593.8), (1242, 593.8), (1236, 592.8),
    (1235.5, 586.8), (1229.5, 586.8), (1228.8, 588.8), (1220, 588.8),
    (1219.5, 587.8), (1212.5, 587.8),
    (1212.5, 599.5), (1226, 600), (1236, 601), (1241, 602), (1243.5, 601),
    (1246, 601), (1248.5, 602.5), (1248.5, 611.5), (1246.5, 612.8), (1208, 612.5),
    (1199, 600.3), (1199, 599), (1204, 598.8), (1204, 590.8), (1189.5, 590.8),
    (1189.5, 597), (1187, 600.5), (1184.5, 601.5), (1180, 601.8), (1176.5, 601),
    (1175, 602.5), (1173.2, 603.5), (1173.2, 643), (1170.5, 645.5), (1157, 645.5),
    (1154, 650),
    # rear tyre, chassis between the wheels, front tyre
    (1150, 657), (1135, 666), (1110, 669), (1085, 666), (1070, 657),
    (1062, 645), (1056, 636), (1030, 634), (970, 632), (962, 623), (862, 623),
    (858, 630), (800, 632), (797, 650), (785, 650), (775, 658), (760, 668),
    (735, 671), (710, 668), (695, 658), (686, 640), (684, 625),
    # the step under the cab's white panel, the bumper's lower corner
    (630, 624.5), (590, 621), (584, 618), (580, 613),
]
SS = 4


def poly_alpha(pts):
    big = Image.new('L', (W * SS, H * SS), 0)
    ImageDraw.Draw(big).polygon([(x * SS, y * SS) for x, y in pts], fill=255)
    return np.asarray(big.resize((W, H), Image.LANCZOS)).astype(np.float64) / 255.0


A_body = np.clip(poly_alpha(BODY), 0, 1)

# the Box on the bed (shot 1 end only): where Snimka-2 differs from Snimka-1
# above the bed, holes filled, the largest piece; soft edge from the difference
d = np.abs(S2 - S1).sum(2)
win = np.zeros((H, W), bool)
win[288:506, 812:1262] = True
hard = (d > 90) & win
lab, n = label(hard)
if n:
    sizes = np.bincount(lab.ravel())
    sizes[0] = 0
    hard = lab == sizes.argmax()
hard = binary_fill_holes(hard)
soft = np.clip((d - 30) / 60.0, 0, 1) * win
grow = gaussian_filter(hard.astype(np.float64), 1.0) > 0.02   # one pixel ring for the soft edge
A_box = np.where(hard, 1.0, np.where(grow, soft, 0.0))
A_box[505:507, 816:1257] = 1.0   # the Box sits on the bed: no gap

# light on the ground: darkening multiplied, brightening added, low-passed.
# Snimka-2 is Snimka-1 re-rendered around the truck, old parking lines moved
# or gone there: a 9x9 median takes thin lines out of both before the blur,
# and the truck's own pixels are left out of the blur (no dark halo).
from scipy.ndimage import binary_dilation, median_filter
w = 1.0 - binary_dilation(A_body > 0.01, iterations=2).astype(np.float64)
S2g = S2 * w[..., None] + S1 * (1 - w[..., None])
S1m = median_filter(S1, size=(9, 9, 1))
S2m = median_filter(S2g, size=(9, 9, 1))
Gw = gaussian_filter(w, 4) + 1e-6
S1b = np.stack([gaussian_filter(S1m[..., c] * w, 4) for c in range(3)], -1) / Gw[..., None]
S2b = np.stack([gaussian_filter(S2m[..., c] * w, 4) for c in range(3)], -1) / Gw[..., None]
ratio = np.clip((S2b + 1) / (S1b + 1), 0.0, 1.0)
add = np.clip(S2b - S1b, 0.0, None)
lz = np.zeros((H, W))
lz[600:H, 300:1262] = 1.0
lz = gaussian_filter(lz, 12)[..., None]


def lit(plate, shift):
    """plate with the truck's light, the light maps moved `shift` px left"""
    r, a, z = (np.zeros_like(ratio), np.zeros_like(add), np.zeros_like(lz))
    r[:] = 1.0
    if shift:
        r[:, :W - shift], a[:, :W - shift], z[:, :W - shift] = ratio[:, shift:], add[:, shift:], lz[:, shift:]
    else:
        r, a, z = ratio, add, lz
    return plate + z * (plate * r - plate + a)


# ------------------------------------------------------------------ F1
A1 = np.maximum(A_body, A_box)[..., None]
if HEAD:
    # moved, the Box must be cut exactly: the difference outline above also
    # takes in re-rendered sky above its roof and 20 px of hotel and tree
    # beyond its right edge, harmless only in place. Here: its front and left
    # side x 814-1240 (half pixels at both edges) from the top rail (y 319.7)
    # down to the bed, and the two lifting eyes as their bright grey steel,
    # the sky in their holes left out.
    A_t = np.zeros((H, W))
    A_t[320:507, 815:1240] = 1.0
    A_t[319, 815:1240] = 0.3
    A_t[319:507, 814] = np.maximum(A_t[319:507, 814], 0.5 * A_t[319:507, 815])
    A_t[319:507, 1240] = np.maximum(A_t[319:507, 1240], 0.55 * A_t[319:507, 1239])
    Lum, blue = S2.mean(2), S2[..., 2] - S2[..., 0]
    for x0, x1 in ((840, 890), (1170, 1220)):
        e = (slice(288, 321), slice(x0, x1))
        A_t[e] = np.maximum(A_t[e], np.clip((Lum[e] - 100) / 40, 0, 1) * np.clip(1 - (blue[e] - 30) / 40, 0, 1))
    A_t[505:507, 816:1257] = 1.0
    A1 = np.maximum(A_body, A_t)[..., None]
    A1s, S2s = np.zeros_like(A1), np.zeros_like(S2)
    A1s[:, :W - DX], S2s[:, :W - DX] = A1[:, DX:], S2[:, DX:]
    F1 = A1s * S2s + (1 - A1s) * lit(E, DX)
else:
    F1 = A1 * S2 + (1 - A1) * lit(E, 0)

# ------------------------------------------------------------------ F2
# truck source without the Box (as shot2.py): no red cast on the rail top
TS = S2.copy()
panel = S2[525:545, 840:1240].reshape(-1, 3).mean(0)
tint = panel / panel.mean()
for y in range(506, 510):
    Lr = TS[y, 816:1256].mean(1, keepdims=True)
    TS[y, 816:1256] = Lr * tint
TS[505, 816:1256] = TS[506, 816:1256] * 0.92
A2 = np.zeros((H, W))
A2[:, :W - DX] = A_body[:, DX:]
TS2 = np.zeros_like(TS)
TS2[:, :W - DX] = TS[:, DX:]
A2 = A2[..., None]
F2 = A2 * TS2 + (1 - A2) * lit(load(HEAD) if HEAD else BAYS, DX)
x0, x1 = 816 - DX, 1256 - DX            # the far drop side, seen over the near one
F2[500:502, x0:x1] = panel * 0.85
F2[502:505, x0:x1] = panel * 0.45


def save(img, name):
    Image.fromarray(np.clip(img + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name), quality=95, subsampling=0)


save(E, 'BOX-shot1-start.jpg')
save(F1, 'BOX-shot1-end.jpg')
save(F2, 'BOX-shot2-start.jpg')
print('saved E, F1, F2 to', OUT)
