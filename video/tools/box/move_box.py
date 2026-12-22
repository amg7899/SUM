"""Move the Box to the head of the charging bays (client, 2026-12-22).

usage: python3 tools/box/move_box.py BAYS.jpg PLATE.jpg OUT.png [XL]

BAYS  box/BOX-bays.jpg: the bays with the Box beside them (the Box's source)
PLATE box/BOX-shot1-start.jpg: the same bays plate without the Box
XL    left edge of the Box's front in OUT (default 382)

The client wants the Box at the head of the bays, in front of the low wall,
facing the cars and the camera, its chargers visible. Its real pixels are
moved there: the Box stands 0.8 m or so behind the bays' far line (y 608-609
at x 520), ground contact at y 601, so on the ground plane (horizon y 455)
it is (601-455)/(677-455) = 0.658 of its size beside the bays. Its front left
edge at x 382 puts the left charger just right of the bay 3/2 separator
(x 402 at the far line) and the Box's middle near bay 2's: a car parked in
bay 3 leaves the chargers in view and has its right side towards them.

Left of the picture's centre the Box shows its right side, not the left one
of the source: the left side strip (x 817-831) is mirrored onto the right, a
16 px quad in perspective (back edge 0.914 as far from the centre line as
the front, about 1.9 m deep at this distance), its white label patch filled
from above and below. Under the Box: a contact shadow, a soft ambient
shadow and a faint reflection on the wet ground. Lifting eyes keep the sky
in their holes (alpha from brightness).
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

BAYS, PLATE, OUT = sys.argv[1:4]
XL = float(sys.argv[4]) if len(sys.argv) > 4 else 382.0

A = np.asarray(Image.open(BAYS).convert('RGB')).astype(np.float64)
P = np.asarray(Image.open(PLATE).convert('RGB')).astype(np.float64)
H, W = P.shape[:2]
assert A.shape == P.shape

HORIZON = 455.0
FX0, FX1 = 832.0, 1241.0          # the Box's front, left and right edges in BAYS
FY0 = 426.0                       # top of the top rail
GROUND_OLD = 677.0                # ground contact in BAYS
EYE_Y0 = 404.0                    # top of the lifting eyes
GROUND_NEW = 601.0
s = (GROUND_NEW - HORIZON) / (GROUND_OLD - HORIZON)
XR = XL + (FX1 - FX0) * s         # front right edge in OUT
TOP_NEW = GROUND_NEW - (GROUND_OLD - FY0) * s
CX = W / 2.0                      # centre line (the bays' lines converge there)
DX = 16.0                         # width of the right side in OUT
r = 1.0 - DX / (CX - XR)          # back distance / front distance, as image scale
XB = XR + DX
Y_BT = HORIZON + (TOP_NEW - HORIZON) * r
Y_BB = HORIZON + (GROUND_NEW - HORIZON) * r

lum = A.mean(2)

# --- alpha of the Box in BAYS coordinates -------------------------------------
SA = np.zeros((H, W))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
inside = (np.clip(xx - FX0 + 0.5, 0, 1) * np.clip(FX1 - xx + 0.5, 0, 1)
          * np.clip(yy - FY0 + 0.5, 0, 1) * np.clip(GROUND_OLD + 1 - yy + 0.5, 0, 1))
SA = np.maximum(SA, inside)
for ex0, ex1 in ((848, 878), (1179, 1210)):        # the lifting eyes
    sl = (slice(int(EYE_Y0), int(FY0) + 1), slice(ex0, ex1))
    SA[sl] = np.maximum(SA[sl], np.clip((lum[sl] - 75.0) / 50.0, 0, 1))

# --- side: mirror the left side strip, fill its white label --------------------
side = A.copy()
strip = side[:, 817:832]
L = strip.mean(2)
for c in range(strip.shape[1]):
    bad = (L[465:497, c] > 105)
    if bad.any():
        col = strip[:, c]
        rows = np.arange(465, 497)[bad]
        above, below = col[462], col[500]
        for y in rows:
            t = (y - 462) / (500 - 462)
            col[y] = above * (1 - t) + below * t
side[:, 817:832] = strip

# --- map the front ---------------------------------------------------------------
oy, ox = np.mgrid[0:H, 0:W].astype(np.float64)
sx = FX0 + (ox - XL) / s
sy = GROUND_OLD + (oy - GROUND_NEW) / s
blurred = np.stack([gaussian_filter(A[..., c], 0.45 / s) for c in range(3)], -1)
front = np.stack([map_coordinates(blurred[..., c], [sy, sx], order=3, mode='nearest')
                  for c in range(3)], -1)
fa = map_coordinates(gaussian_filter(SA, 0.3 / s), [sy, sx], order=1, mode='constant', cval=0)
fa[(ox < XL - 2) | (ox > XR + 2) | (oy > GROUND_NEW + 2)] = 0

# --- map the right side --------------------------------------------------------
t = (ox - XR) / (XB - XR)
ytop = TOP_NEW + (Y_BT - TOP_NEW) * t
ybot = GROUND_NEW + (Y_BB - GROUND_NEW) * t
ssx = 831.5 - np.clip(t, 0, 1) * (831.5 - 817.0)
ssy = FY0 + (oy - ytop) / np.maximum(ybot - ytop, 1) * (GROUND_OLD - FY0)
sb = np.stack([gaussian_filter(side[..., c], 0.4) for c in range(3)], -1)
sidec = np.stack([map_coordinates(sb[..., c], [ssy, ssx], order=1, mode='nearest')
                  for c in range(3)], -1)
sidec *= np.array([1.06, 1.0, 0.95])                 # faces the hotel's warm light
sa = (np.clip(ox - XR + 0.5, 0, 1) * np.clip(XB - ox + 0.5, 0, 1)
      * np.clip(oy - ytop + 0.5, 0, 1) * np.clip(ybot - oy + 0.5, 0, 1))

# --- ground: contact shadow, ambient shadow, reflection ------------------------
out = P.copy()
foot = np.zeros((H, W))
x0i, x1i = int(np.floor(XL)), int(np.ceil(XB))
for x in range(x0i, x1i + 1):
    if x <= XR:
        yb = GROUND_NEW
    else:
        yb = GROUND_NEW + (Y_BB - GROUND_NEW) * (x - XR) / (XB - XR)
    foot[int(round(yb)):int(round(yb)) + 2, x] = 1.0
contact = gaussian_filter(foot, 1.2)
contact /= contact.max()
ambient = gaussian_filter(foot, 5.0)
ambient /= ambient.max()
below = oy >= GROUND_NEW - 14
shade = 1.0 - (0.50 * contact + 0.22 * ambient) * below
out *= shade[..., None]

box = front * fa[..., None] + sidec * sa[..., None] * (1 - fa[..., None])
alpha = np.clip(fa + sa * (1 - fa), 0, 1)
box *= 0.96                                          # a little further from the hotel's lights
d = oy - GROUND_NEW
refl_rows = np.clip(2 * GROUND_NEW - oy, 0, H - 1)
refl = np.stack([map_coordinates(box[..., c], [refl_rows, ox], order=1) for c in range(3)], -1)
ra = map_coordinates(alpha, [refl_rows, ox], order=1)
refl = np.stack([gaussian_filter(refl[..., c], (2.5, 1.2)) for c in range(3)], -1)
ra = gaussian_filter(ra, (2.5, 1.2))
k = 0.13 * np.exp(-np.clip(d, 0, None) / 9.0) * (d > 0)
out = out * (1 - (k * ra)[..., None]) + refl * k[..., None]   # refl is premultiplied
out = out * (1 - alpha[..., None]) + box
Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(OUT)
print(f'scale {s:.4f}; front x {XL:.0f}-{XR:.1f}, y {TOP_NEW:.1f}-{GROUND_NEW:.0f}; '
      f'right side to x {XB:.1f} (back top {Y_BT:.1f}, bottom {Y_BB:.1f})')
