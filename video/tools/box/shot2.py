"""Box shot 2 frames: the Box already on the ground, the empty truck drives away.

Start frame: the plate of BOX-Snimka-3 (the Box on the ground), the guests at
the entrance removed with the same fill as in BOX-Snimka-2, and the truck of
BOX-Snimka-2 with its Box taken off the bed, moved left so that it stands just
ahead of the Box. End frame: the same plate without the truck.

Usage: python3 shot2.py OUTDIR [DX]
Reads video/box/BOX-Snimka-1/2/3.jpg (path from this file), writes
OUTDIR/BOX-Klip2-Snimka-1.png (start), BOX-Klip2-Snimka-2.png (end) and zooms.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = os.path.normpath(os.path.join(HERE, '..', '..', 'box'))
OUT = sys.argv[1]
DX = int(sys.argv[2]) if len(sys.argv) > 2 else 510  # shift of the truck to the left
os.makedirs(OUT, exist_ok=True)


def load(n):
    return np.asarray(Image.open(os.path.join(BOX, f'BOX-Snimka-{n}.jpg')).convert('RGB')).astype(np.float64)


S1, S2, S3 = load(1), load(2), load(3)
H, W, _ = S2.shape
D = S2 - S1
diff = np.abs(D).sum(2)

# 1. Plate: Snimka-3 with the two guests removed (Snimka-2 holds the fill; the
#    rectangle lies right of the truck, where Snimka-1 and Snimka-2 share pixels).
P = S3.copy()
P[428:541, 1287:1369] = S2[428:541, 1287:1369]
for i, w in enumerate((0.25, 0.5, 0.75)):  # soft left edge of the copied fill
    x = 1287 + i
    P[428:541, x] = (1 - w) * S3[428:541, x] + w * S2[428:541, x]


# 2. The truck in Snimka-2 coordinates, without its Box: one outline traced on
#    4x zooms (cab with beacon and headboard post, drop sides, chassis, wheels,
#    rear lamp and underride bar; the shaded ground under the chassis is kept,
#    so the truck stands on its own shadow). Above the drop sides the Box goes.
OUTLINE = [
    (579, 607), (579, 575), (584, 545), (585, 500), (592, 495), (602, 487),
    (656, 405), (664, 399), (672, 396), (682, 394), (683, 388), (690, 385),
    (708, 385), (715, 389), (716, 394), (785, 395), (789, 391), (812, 390),
    (816, 394), (816, 505), (1256, 505), (1256, 497), (1268, 497), (1268, 564),
    (1262, 566), (1258, 594), (1250, 614), (1196, 614), (1180, 601), (1160, 601),
    (1160, 640), (1150, 657), (1135, 666), (1110, 669), (1085, 666), (1070, 657),
    (1062, 645), (1040, 656), (800, 658), (785, 650), (775, 658), (760, 668),
    (735, 671), (710, 668), (695, 658), (688, 640), (688, 619), (630, 621),
    (590, 621),
]
SS = 4  # supersampled outline for a clean anti-aliased edge
big = Image.new('L', (W * SS, H * SS), 0)
ImageDraw.Draw(big).polygon([(x * SS, y * SS) for x, y in OUTLINE], fill=255)
A = np.asarray(big.resize((W, H), Image.LANCZOS)).astype(np.float64) / 255.0
A = np.clip(A, 0.0, 1.0)
# the shaded ground between the wheels fades into the asphalt instead of ending
# on the outline's straight bottom edge
ramp = np.clip((660 - np.arange(644, 661)) / 16.0, 0.0, 1.0)[:, None]
A[644:661, 790:1058] = np.minimum(A[644:661, 790:1058], ramp)

# Truck source: Snimka-2 with the Box's traces taken off the truck.
TS = S2.copy()
panel = S2[525:545, 840:1240].reshape(-1, 3).mean(0)          # drop side panel colour
tint = panel / panel.mean()
for y in range(506, 510):                                      # rail top: no red cast
    L = TS[y, 816:1256].mean(1, keepdims=True)
    TS[y, 816:1256] = L * tint
TS[505, 816:1256] = TS[506, 816:1256] * 0.92                   # top edge was half Box
# ground under the chassis: the parking line seen through the gap stays where it
# is when the truck leaves, so it goes
ya, yb = 632, 653
for y in range(ya + 1, yb):
    t = (y - ya) / (yb - ya)
    interp = (1 - t) * TS[ya, 785:1062] + t * TS[yb, 785:1062]
    row = TS[y, 785:1062]
    bright = row.mean(1) > interp.mean(1) + 8
    row[bright] = interp[bright]
    TS[y, 785:1062] = row

# 3. Light the truck throws on the wet asphalt (headlight pool, cab reflection,
#    contact shadows), moved with it: the smooth part of the change only (the
#    first frame's edit also re-rendered the asphalt grain around the truck),
#    below the kerb and left of the truck's rear. The Box left no reflection
#    (no change below row 700 under the bed).
lz = np.zeros((H, W))
lz[600:H, 300:1262] = 1.0
lz = np.asarray(Image.fromarray((lz * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float64) / 255.0
Ds = np.stack([np.asarray(Image.fromarray(np.clip(D[..., c] + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(np.float64) - 128 for c in range(3)], -1)
T = Ds * lz[..., None] * (1.0 - A[..., None])

# 4. Composite with the shift.
F = P.copy()
xs = slice(DX, W)
xd = slice(0, W - DX)
a = A[:, xs][..., None]
F[:, xd] = a * TS[:, xs] + (1.0 - a) * (P[:, xd] + T[:, xs])

# 5. The far drop side, seen over the near one now that the bed is empty:
#    a thin top rail and its shaded inner face.
x0, x1 = 816 - DX, 1256 - DX
F[500:502, x0:x1] = panel * 0.85   # far rail, top edge
F[502:505, x0:x1] = panel * 0.45   # its inner face, in shade

for name, img in (('BOX-Klip2-Snimka-1', F), ('BOX-Klip2-Snimka-2', P)):
    Image.fromarray(np.clip(img, 0, 255).round().astype(np.uint8)).save(os.path.join(OUT, name + '.png'))

im = Image.fromarray(np.clip(F, 0, 255).round().astype(np.uint8))
im.crop((0, 340, 900, 900)).save(os.path.join(OUT, 'klip2_truck_zoom.png'))
im.crop((700, 360, 1420, 720)).save(os.path.join(OUT, 'klip2_gap_zoom.png'))
print('DX', DX, 'truck right edge at', 1268 - DX)
