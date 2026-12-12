# python3 stitch.py tiles.json out.jpg  -- joins rendered tiles into one full-size print JPG (RGB, ppi written into the file)
import json, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
spec = json.load(open(sys.argv[1]))
im = Image.new('RGB', (spec['W'], spec['H']))
for f, x, y in spec['tiles']:
    im.paste(Image.open(f).convert('RGB'), (x, y))
im.save(sys.argv[2], quality=92, dpi=(spec['PPI'], spec['PPI']), optimize=True)
