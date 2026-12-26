"""Makes ../turntable.gif from the frames that render.py wrote. Needs Pillow."""
import glob
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
files = sorted(glob.glob(os.path.join(HERE, 'frames', '*.png')))[::2]      # 24 -> 12 frames per second
frames = [Image.open(f).convert('RGB').resize((640, 360), Image.LANCZOS) for f in files]

# One palette for every frame, so that the background does not flicker
sheet = Image.new('RGB', (640, 360 * 8))
for i in range(8):
    sheet.paste(frames[i * len(frames) // 8], (0, 360 * i))
# Half the colors follow the smooth background; the other half cover the small, vivid parts
colors = []
for method in (Image.Quantize.MEDIANCUT, Image.Quantize.MAXCOVERAGE):
    colors += sheet.quantize(128, method=method).getpalette()[:128 * 3]
palette = Image.new('P', (1, 1))
palette.putpalette(colors)
out = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
path = os.path.join(HERE, '..', 'turntable.gif')
out[0].save(path, save_all=True, append_images=out[1:], duration=83, loop=0, optimize=False)
print(len(out), 'frames,', round(os.path.getsize(path) / 1e6, 2), 'MB')
