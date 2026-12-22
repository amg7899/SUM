"""Soften a frame Veo made before it goes back into Veo as a start or end frame.

Veo sharpens what it is given: the composites for shots 1 and 2 had a
fine-detail energy (std of the image minus its 1.5 px Gaussian blur, luma) of
about 7-7.6 and came out at 17-18. Shot 3's first run was given shot 2's last
frame as it is (18.4) and came out at 37: harsh grain on the asphalt, crunchy
edges on the Box, a visible jump from shot 2. A Gaussian blur of 0.9 px brings
a Veo frame back to about 7.5, the level of the composites, so Veo returns it
at shot 2's look.

usage: python3 soften_for_veo.py IN.png OUT.png [SIGMA=0.9]
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

src, dst = sys.argv[1], sys.argv[2]
sigma = float(sys.argv[3]) if len(sys.argv) > 3 else 0.9
a = np.asarray(Image.open(src).convert('RGB')).astype(np.float64)
b = gaussian_filter(a, (sigma, sigma, 0))
Image.fromarray(np.clip(b + 0.5, 0, 255).astype(np.uint8)).save(dst)
L = lambda x: x.mean(2)
hf = lambda x: float((L(x) - gaussian_filter(L(x), 1.5)).std())
print(f'{dst}: fine detail {hf(a):.2f} -> {hf(b):.2f}')
