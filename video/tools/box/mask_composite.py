"""Put an image-model edit back into its base frame, inside the edit mask only.

The model also touches a few pixels outside the mask (its blend zone; for the
car it shifted the Box's left edge by 2px), so everything outside the mask is
taken from the base frame and only the masked area from the model's result,
with a 1.2px soft edge.

usage: python3 mask_composite.py BASE.jpg RAW.webp MASK.png OUT.jpg
"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

base_p, raw_p, mask_p, out_p = sys.argv[1:5]
base = np.asarray(Image.open(base_p).convert('RGB')).astype(np.float64)
raw = np.asarray(Image.open(raw_p).convert('RGB')).astype(np.float64)
mask = np.asarray(Image.open(mask_p).convert('L')) > 127
assert base.shape == raw.shape, (base.shape, raw.shape)
alpha = gaussian_filter(mask.astype(np.float64), 1.2)[..., None]
out = base * (1 - alpha) + raw * alpha
Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(out_p, quality=95, subsampling=0)
print('saved', out_p)
