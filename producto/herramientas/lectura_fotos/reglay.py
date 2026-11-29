import sys
from PIL import Image, ImageDraw
IMG = "/tmp/claude-0/-home-user-PabloRamonBenitez/6aecfee3-0e37-5370-9a32-0a87a530abec/images/"
n, x0, y0, x1, y1, z, out = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6]), sys.argv[7]
im = Image.open(IMG + n).convert("RGB").crop((x0, y0, x1, y1)); im = im.resize((int((x1 - x0) * z), int((y1 - y0) * z)), Image.LANCZOS)
c = Image.new("RGB", (im.width + 46, im.height), "white"); c.paste(im, (46, 0)); d = ImageDraw.Draw(c)
for y in range((y0 // 10) * 10, y1 + 1, 10):
    Y = (y - y0) * z
    if Y < 0: continue
    big = y % 50 == 0
    d.line([(46 - (14 if big else 6), Y), (46, Y)], fill=(220, 0, 0))
    if big: d.text((2, Y - 6), str(y), fill=(220, 0, 0)); d.line([(46, Y), (c.width, Y)], fill=(255, 120, 120))
c.save(out)
