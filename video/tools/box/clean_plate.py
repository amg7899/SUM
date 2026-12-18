"""Clean plate for Box shots 3-6: no parking lines, a calm porch.

The client (2026-12-16) disliked the hard outlines at the hotel entrance (the
porch floor ended in a straight vertical edge at the foot of the tree, its top
edge stepped where the guests had been removed, the fill looked like a slab)
and found the parking lines chaotic. This removes the lines (offset copy of the
asphalt beside each line, so the wet grain stays), rebuilds the porch floor
with soft shading and an organic foot to the tree, lets the lit courtyard show
in the doorway where the guests had been removed (a flat smudge before), and
brings the hedge in front of the windows down to the kerb (it ended in a cut
edge over a bare floor).

Usage: python3 clean_plate.py IN.jpg OUT.png [ZOOMDIR] [--empty]
"""
import sys

import cv2
import numpy as np

# --empty: the input is the same photo without the Box (BOX-Snimka-1), whose
# lines also run where the Box stands
EMPTY = '--empty' in sys.argv
args = [a for a in sys.argv[1:] if a != '--empty']
src = cv2.imread(args[0]).astype(np.float32)
out_path = args[1]
zdir = args[2] if len(args) > 2 else None
img = src.copy()
H, W = img.shape[:2]
L = cv2.cvtColor(src.astype(np.uint8), cv2.COLOR_BGR2Lab)[..., 0].astype(np.float32)
tophat = cv2.morphologyEx(L, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (13, 13)))

# ---------------------------------------------------------------- parking lines
# Traced on 2x zooms of BOX-Klip2-Snimka-2 (x0, y0, x1, y1); each is refined
# on the bright ridge before it is removed.
LINES = [
    # name, start, end, x range for fitting (away from junctions); D before E,
    # so E's grain comes from asphalt already cleared of D
    ('G', (1372, 698), (1671, 698), (1385, 1665)),
    ('F', (1246, 648), (1372, 698), (1258, 1360)),
    ('D', (1281, 624), (1662, 640), (1290, 1520)),
    ('C', (1275, 607), (1306, 608), (1278, 1302)),
    ('E', (1532, 635), (1671, 672), (1548, 1665)),
    ('A', (648, 643), (807, 644), (652, 800)),
    ('B', (660, 684), (1302, 675), (665, 1295)),   # runs in front of the Box; its end was traced as H
]
if EMPTY:  # behind the Box: a short diagonal runs into F, and A goes on to x 1215;
    # the diagonal first, as A's grain is taken 11 px above, where it runs
    LINES += [('F0', (1170, 614), (1246, 648), (1176, 1240)),
              ('A0', (807, 643), (1215, 642), (815, 1205))]


def refine(p0, p1, fx, search=5):
    """Fit the line through the ridge of the top-hat near the traced segment."""
    (x0, y0), (x1, y1) = p0, p1
    pts = []
    for x in range(int(fx[0]), int(fx[1]) + 1, 2):
        t = (x - x0) / max(x1 - x0, 1)
        yc = y0 + t * (y1 - y0)
        ys = np.arange(int(round(yc)) - search, int(round(yc)) + search + 1)
        ys = ys[(ys >= 0) & (ys < H)]
        col = tophat[ys, x]
        if col.max() > 8:
            pts.append((x, ys[col.argmax()]))
    pts = np.array(pts, np.float32)
    a, b = np.polyfit(pts[:, 0], pts[:, 1], 1)
    return a, b


def remove_line(a, b, xa, xb, half=3.5, d=11):
    """Replace the band |y - (a x + b)| <= half: the light level is the mean of
    the asphalt d px above and below (the lit zone has a gradient), the grain is
    the one above, so the wet texture stays; feathered 1.5 px."""
    lp = cv2.GaussianBlur(img, (0, 0), 2.5)
    for x in range(int(xa) - 2, int(xb) + 3):
        if x < 0 or x >= W:
            continue
        yc = a * x + b
        for y in range(int(yc - half - 2), int(yc + half + 3)):
            dist = abs(y - yc)
            w = np.clip((half + 1.5 - dist) / 1.5, 0.0, 1.0)
            if w <= 0 or y + d >= H:
                continue
            up, dn = y - d, y + d
            v = 0.5 * (lp[up, x] + lp[dn, x]) + (img[up, x] - lp[up, x])
            img[y, x] = (1 - w) * img[y, x] + w * v


for name, p0, p1, fx in LINES:
    a, b = refine(p0, p1, fx)
    remove_line(a, b, p0[0], p1[0])

# ---------------------------------------------------------------- the porch
FLOOR_TOP, FLOOR_BOT = 496, 558          # floor rows (the doorway's foot included); the kerb starts below
X_LEFT, X_KEEP = 1242, 1372              # rebuilt part of the floor; from X_KEEP on it is the original

rng = np.random.default_rng(7)

# light of the clean floor right of the pillar, row by row
ref = src[501:FLOOR_BOT, 1376:1416]
ref_g = src[512:FLOOR_BOT - 2, 1376:1416]   # grain from the middle of the floor, clear of the pillar's foot
V = cv2.GaussianBlur(ref.mean(1), (1, 9), 0)                 # (rows, 3)
V = np.vstack([V[:1]] * (501 - FLOOR_TOP) + [V])[:FLOOR_BOT - FLOOR_TOP]
# fine grain of that floor, tiled with mirrors
hp = ref_g - cv2.GaussianBlur(ref_g, (0, 0), 2.5)
tile = np.concatenate([hp, hp[:, ::-1]], 1)
reps = int(np.ceil((X_KEEP - X_LEFT + 20) / tile.shape[1]))
grain = np.tile(tile, (1, reps, 1))[:, :X_KEEP - X_LEFT + 20]
grain = np.vstack([grain, grain[::-1]])[:FLOOR_BOT - FLOOR_TOP]

xs = np.arange(X_LEFT, X_KEEP + 20)
# shade under the tree: darker towards the left, smooth
s = np.clip((xs - 1250) / 90.0, 0, 1)
shade = 0.58 + 0.42 * (s * s * (3 - 2 * s))
floor = V[:, None, :] * shade[None, :, None] + grain * shade[None, :, None]
# a soft shadow line where the floor meets the doorway and the wall
rows = np.arange(FLOOR_TOP, FLOOR_BOT)
edge = 1.0 - 0.28 * np.exp(-((rows - FLOOR_TOP) / 2.2) ** 2)
floor *= edge[:, None, None]

# blend into the original floor over the last 20 px
wkeep = np.clip((xs - X_KEEP) / 20.0, 0, 1)[None, :, None]
region = img[FLOOR_TOP:FLOOR_BOT, X_LEFT:X_KEEP + 20]
img[FLOOR_TOP:FLOOR_BOT, X_LEFT:X_KEEP + 20] = (1 - wkeep) * floor + wkeep * region

# the doorway behind the removed guests: the lit courtyard above continues down
# (mirrored at y 438 below the string lights, then mirrored back), dimming
# towards the ground; it also covers a pale notch at the tree's edge
DX0, DX1, DY0, DS = 1264, 1356, 438, 408
yy = np.arange(DY0, FLOOR_TOP)
sy = np.where(yy <= 2 * DY0 - DS, 2 * DY0 - yy, yy - 2 * (DY0 - DS))
door = src[sy, DX0:DX1].copy()
t = np.clip((yy - 448) / 40.0, 0, 1)
door *= (1.0 - 0.5 * t * t * (3 - 2 * t))[:, None, None]
wr = np.clip((DX1 - 1 - np.arange(DX0, DX1)) / 5.0, 0, 1)[None, :, None]   # blend into the door frame on the right
img[DY0:FLOOR_TOP, DX0:DX1] = wr * door + (1 - wr) * img[DY0:FLOOR_TOP, DX0:DX1]

# organic foot of the tree: foliage from the original, its right edge wandering
# and drawing back towards the ground
noise = cv2.GaussianBlur(rng.normal(0, 1, (FLOOR_BOT - 440 + 40, 1)).astype(np.float32), (1, 0), 4)[20:-20, 0]
noise = noise / (np.abs(noise).max() + 1e-6)
jit = cv2.GaussianBlur(rng.normal(0, 1, (FLOOR_BOT - 440 + 40, 1)).astype(np.float32), (1, 0), 1.2)[20:-20, 0]
jit = jit / (np.abs(jit).max() + 1e-6)
for i, y in enumerate(range(440, FLOOR_BOT)):
    b = min(1271.0, 1268 - max(0, y - 492) * 0.32 + 4.0 * noise[i] + 2.5 * jit[i])
    for x in range(1242, 1282):
        w = np.clip(b - x + 0.5, 0, 1)   # 1 left of the edge (foliage), 0 right of it
        img[y, x] = w * src[y, x] + (1 - w) * img[y, x]

# the hedge in front of the windows reaches down to the kerb, as a planted bed
# does: clones of the hedge above it (three sources, blended around x 1454
# and 1560),
# darker towards the ground, leaves just over the kerb's edge, a soft shadow
def kerb_y(x):
    return 570.0 + 0.057 * (x - 1380)


Lb = cv2.GaussianBlur(L, (0, 0), 1.0)
HX0, HX1 = 1424, 1630


def leafy(n, sigma, seed_scale=1.0):
    v = cv2.GaussianBlur(rng.normal(0, 1, (n + 40, 1)).astype(np.float32), (0, 0), sigma)[20:-20, 0]
    return v / (np.abs(v).max() + 1e-6)


# top of the bare floor in each column (the run of light pixels that ends at the kerb)
run = {}
for x in range(HX0 - 10, HX1 + 11):
    y = int(kerb_y(x)) - 3
    if Lb[y, x] <= 100:
        continue
    while y > 490 and Lb[y - 1, x] > 100:
        y -= 1
    run[x] = y
nseam, nkerb = leafy(HX1 - HX0 + 1, 3), leafy(HX1 - HX0 + 1, 1.5)
nlo, nhi = leafy(140, 6), leafy(140, 1.2)
for x in range(HX0, HX1 + 1):
    j = x - HX0
    near = [run[k] for k in range(x - 8, x + 9) if k in run]
    if not near:
        continue                       # the hedge already reaches the kerb here
    yk = kerb_y(x)
    y_top = min(near) - 6              # over the old cut edge and its pale fringe
    seam = 1560 + 6 * nseam[j]
    seam1 = 1454 + 5 * nkerb[(j + 37) % len(nkerb)]
    y_end = int(np.ceil(yk + 1.0 + 1.2 * nkerb[j]))
    for y in range(y_top, y_end + 4):
        a_ = src[y - 44, min(x + 60, W - 1)]
        b_ = src[y - 50, x - 80]
        c_ = src[y - 38, min(x + 150, W - 1)]                      # the tall bush: room for the whole height at the left end
        wb = np.clip((x - seam) / 8.0 + 0.5, 0, 1)
        wc = np.clip((seam1 - x) / 8.0 + 0.5, 0, 1)
        v = (1 - wb) * a_ + wb * b_
        v = (1 - wc) * v + wc * c_
        v = v * (0.6 + 0.4 * np.clip((yk - y) / 16.0, 0, 1))
        w = np.clip((y - y_top) / 4.0, 0, 1)                      # soft top, into the hedge above
        w *= np.clip(y_end + 0.5 - y, 0, 1)                       # ends at the kerb's edge
        i = min(max(y - 480, 0), 139)
        xl = 1427 + 4 * nlo[i] + 2.5 * nhi[i] + 4 * np.clip((y - yk + 14) / 14.0, 0, 1)   # the hedge's end, drawing back at the foot
        w *= np.clip(x - xl + 0.5, 0, 1)
        img[y, x] = (1 - w) * img[y, x] + w * v
        if y > y_end:                                            # shadow on the kerb under the leaves
            img[y, x] *= 1.0 - 0.2 * np.exp(-((y - y_end) / 2.0) ** 2) * np.clip(x - xl, 0, 1)

out = np.clip(img, 0, 255).round().astype(np.uint8)
cv2.imwrite(out_path, out)
if zdir:
    z = out[380:620, 1180:1672]
    cv2.imwrite(f'{zdir}/clean_porch_zoom.png', cv2.resize(z, (984, 480), interpolation=cv2.INTER_LANCZOS4))
    cv2.imwrite(f'{zdir}/clean_lines_right.png', cv2.resize(out[560:780, 1230:1672], (884, 440), interpolation=cv2.INTER_LANCZOS4))
    cv2.imwrite(f'{zdir}/clean_lines_left.png', cv2.resize(out[570:720, 560:840], (560, 300), interpolation=cv2.INTER_LANCZOS4))
    cv2.imwrite(f'{zdir}/clean_small.jpg', cv2.resize(out, (1254, 706), interpolation=cv2.INTER_AREA))
