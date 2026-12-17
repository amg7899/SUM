"""Final frame with the three charging bays.

The image model painted the bays inside the mask, but in the left corner it
also began a fourth bay (a green wedge and its line). This takes the bays from
the model's result and everything else from the clean plate, and gives the
wedge left of the third bay's outer line back its original asphalt from the
clean plate (nothing is drawn).

usage: python3 bays_composite.py PLATE.jpg RAW.webp MASK.png OUT.jpg
"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

plate_p, raw_p, mask_p, out_p = sys.argv[1:5]
base = np.asarray(Image.open(plate_p).convert('RGB')).astype(np.float64)
raw = np.asarray(Image.open(raw_p).convert('RGB')).astype(np.float64)
mask = np.asarray(Image.open(mask_p).convert('L')) > 127
H, W = mask.shape
lum = raw.mean(2)


def ridge_fit(xs, guess, win):
    """Fit y = a + b x to the bright line near guess(x) (centre of mass of the top of the profile)."""
    pts = []
    for x in xs:
        g = int(round(guess(x)))
        y0, y1 = max(0, g - win), min(H, g + win + 1)
        col = lum[y0:y1, x]
        w = np.clip(col - (col.max() - 25), 0, None)
        if col.max() - np.median(col) < 40 or w.sum() == 0:
            continue
        pts.append((x, y0 + (w * np.arange(y1 - y0)).sum() / w.sum()))
    pts = np.array(pts)
    b, a = np.polyfit(pts[:, 0], pts[:, 1], 1)
    res = pts[:, 1] - (a + b * pts[:, 0])
    return a, b, len(pts), float(np.abs(res).max())


# the third bay's outer (left) line runs from about (210,610) down to the frame edge at about (0,665)
a, b, n, r = ridge_fit(range(4, 196), lambda x: 665 - x * 55 / 210, 9)
print(f'outer line: y = {a:.2f} + {b:.4f} x  ({n} columns, max residual {r:.2f}px)')

# half width of the line (perpendicular), measured where it is clean
hw = []
for x in range(40, 180, 4):
    yc = a + b * x
    ys = np.arange(int(yc) - 8, int(yc) + 9)
    col = lum[ys, x]
    thr = (col.max() + np.median(np.r_[col[:3], col[-3:]])) / 2
    hw.append((col > thr).sum() / 2 * np.cos(np.arctan(b)))
hw = float(np.median(hw))
print(f'line half width {hw:.2f}px')

# wedge: everything above the outer line's upper edge (the line extended across the frame);
# the edge sits 1px outside the paint so the line keeps its own anti-aliased edge
yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
dist = (a + b * xx - yy) * np.cos(np.arctan(b))   # >0 above the line, in px
wedge = gaussian_filter((dist > hw + 1.0).astype(np.float64), 0.8)

alpha = gaussian_filter(mask.astype(np.float64), 1.2) * (1.0 - wedge)
alpha = alpha[..., None]
out = base * (1 - alpha) + raw * alpha
Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(out_p, quality=95, subsampling=0)
print('saved', out_p)
