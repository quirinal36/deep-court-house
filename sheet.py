"""Lays several pictures from out/ on one sheet:  python sheet.py out/sheet.png a.png b.png ..."""
import sys
from PIL import Image
pics = [Image.open(p).convert('RGB') for p in sys.argv[2:]]
n = len(pics); cols = 1 if n == 1 else 2 if n <= 4 else 3
w = 960 if cols < 3 else 660
pics = [p.resize((w, round(p.height * w / p.width))) for p in pics]
h = max(p.height for p in pics)
s = Image.new('RGB', (w * cols, h * -(-n // cols)))
for i, p in enumerate(pics): s.paste(p, (i % cols * w, i // cols * h))
s.save(sys.argv[1])
