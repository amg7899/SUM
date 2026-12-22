"""Put the car from a Nano Banana edit back onto the exact frame it was made on.

Nano Banana redraws the whole picture, so its pixels outside the car differ
slightly from the frame it was given (here about 3 levels, plus the chat's
WebP compression). Shot 3 starts on that frame exactly (shot 2's last frame),
so its end frame should be the same frame with only the car added: then Veo
sees one unchanged scene and the cut from shot 2 is seamless.

Only what the edit changed is taken over: the car (where the edit differs by
more than 14 levels, holes filled, the largest piece, grown 3 px) and, softly,
its shadow and red reflections on the wet ground (4-12 levels, from a ramp);
the rest of the masked area, which the edit redrew almost unchanged, stays the
base. The matte fades out 6 px inside the mask's edge, so there is no seam.

usage: python3 car_composite.py BASE.png EDIT.(png|webp) MASK.png OUT.png
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, binary_erosion, binary_fill_holes, gaussian_filter, label

BASE, EDIT, MASK, OUT = sys.argv[1:5]
base = np.asarray(Image.open(BASE).convert('RGB')).astype(np.float64)
H, W, _ = base.shape
ed = Image.open(EDIT).convert('RGB')
if ed.size != (W, H):
    ed = ed.resize((W, H), Image.LANCZOS)
edit = np.asarray(ed).astype(np.float64)
mask = np.asarray(Image.open(MASK).convert('L').resize((W, H), Image.NEAREST)) > 127

d = gaussian_filter(np.abs(edit - base).mean(2), 1.5)
core = (d > 14) & mask
lab, n = label(core)
sizes = np.bincount(lab.ravel())
sizes[0] = 0
core = binary_fill_holes(lab == sizes.argmax())
core = binary_dilation(core, iterations=3)
ys, xs = np.where(core)
zone = np.zeros((H, W), bool)                      # around and below the car
zone[max(ys.min() - 20, 0):min(ys.max() + 170, H), max(xs.min() - 30, 0):min(xs.max() + 30, W)] = True
soft = np.clip((d - 4) / 8.0, 0, 1) * zone
alpha = np.maximum(gaussian_filter(core.astype(np.float64), 1.2), gaussian_filter(soft, 2.0))
inner = gaussian_filter(binary_erosion(mask, iterations=6).astype(np.float64), 3.0)
edge_x0 = mask[:, 0]                               # the mask runs off the left edge: no fade there
inner[:, :12] = np.maximum(inner[:, :12], (mask[:, :12] & edge_x0[:, None]).astype(np.float64) * inner[:, 12:13])
alpha = np.clip(alpha, 0, 1) * inner
out = edit * alpha[..., None] + base * (1 - alpha[..., None])
Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(OUT)
print(f'car {xs.min()}-{xs.max()} x {ys.min()}-{ys.max()}; matte covers {int((alpha > 0.5).sum())} px')
