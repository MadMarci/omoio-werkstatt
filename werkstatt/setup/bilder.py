"""Malt das Bild links im Setup (seite.bmp) aus unserem Symbol.
Aufruf: python3 werkstatt/setup/bilder.py"""
import os
from PIL import Image

hier = os.path.dirname(os.path.abspath(__file__))
B, H = 328, 628  # doppelt so groß wie im Fenster, für scharfe Bildschirme
oben, unten = (58, 20, 14), (16, 18, 26)
bild = Image.new("RGB", (B, H))
for y in range(H):
    t = y / (H - 1)
    bild.paste(tuple(round(a + (b - a) * t) for a, b in zip(oben, unten)), (0, y, B, y + 1))
symbol = Image.open(os.path.join(hier, "..", "symbol", "werkstatt-1024.png")).convert("RGBA").resize((200, 200), Image.LANCZOS)
bild.paste(symbol, ((B - 200) // 2, 130), symbol)
bild.save(os.path.join(hier, "seite.bmp"))
