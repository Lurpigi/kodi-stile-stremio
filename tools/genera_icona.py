# -*- coding: utf-8 -*-
"""Disegna l'icona dell'addon: un ponte ad arco, la strada come una pellicola, il play al centro.

    python tools/genera_icona.py        (serve Pillow)

Scrive plugin.video.s4me.bridge/icon.png, 512x512 e senza trasparenza come chiede Kodi.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

SIZE, SCALE = 512, 4                    # si disegna piu' grande e si rimpicciolisce: bordi lisci
TOP, BOTTOM = (24, 150, 200), (10, 28, 64)
WHITE, PLAY = (255, 255, 255), (255, 190, 60)
DECK, DECK_HEIGHT = 348, 54             # la strada
LEFT, RIGHT, PEAK = 56, 456, 84         # l'arco
ARCH = 28
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'plugin.video.s4me.bridge', 'icon.png')


def px(*values):
    return [v * SCALE for v in values]


def dot(draw, x, y, radius, color):
    draw.ellipse(px(x - radius, y - radius, x + radius, y + radius), fill=color)


def arch_y(x):
    """Altezza dell'arco (mezza ellisse) sopra il punto x della strada."""
    middle, half = (LEFT + RIGHT) / 2, (RIGHT - LEFT) / 2
    return DECK - (DECK - PEAK) * math.sqrt(max(0, 1 - ((x - middle) / half) ** 2))


def rounded_triangle(draw, points, radius, color):
    draw.polygon([p * SCALE for xy in points for p in xy], fill=color)
    for a, b in zip(points, points[1:] + points[:1]):
        draw.line(px(*a, *b), fill=color, width=2 * radius * SCALE)
        dot(draw, a[0], a[1], radius, color)


def shapes(draw, white, play, hole):
    for x in (104, 152, 360, 408):                                  # tiranti, lontano dal play
        draw.line(px(x, arch_y(x), x, DECK), fill=white, width=9 * SCALE)
    for step in range(2001):                                        # arco
        angle = math.pi * step / 2000
        dot(draw, (LEFT + RIGHT) / 2 - (RIGHT - LEFT) / 2 * math.cos(angle),
            DECK - (DECK - PEAK) * math.sin(angle), ARCH / 2, white)
    draw.rectangle(px(0, DECK, SIZE, DECK + DECK_HEIGHT), fill=white)
    for i in range(9):                                              # fori della pellicola
        x = 256 + (i - 4) * 58
        draw.rounded_rectangle(px(x - 15, DECK + 17, x + 15, DECK + 37), radius=6 * SCALE, fill=hole)
    rounded_triangle(draw, [(218, 180), (218, 292), (314, 236)], 14, play)


def main():
    big = SIZE * SCALE
    column = Image.new('RGB', (1, big))
    for y in range(big):
        t = y / (big - 1)
        column.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)))
    image = column.resize((big, big))
    shadow = Image.new('L', (big, big), 0)
    shapes(ImageDraw.Draw(shadow), 110, 110, 110)
    shadow = shadow.filter(ImageFilter.GaussianBlur(9 * SCALE))
    image.paste((4, 14, 34), (0, 7 * SCALE), shadow)
    shapes(ImageDraw.Draw(image), WHITE, PLAY, (14, 62, 104))
    image.resize((SIZE, SIZE), Image.LANCZOS).save(OUT, optimize=True)


if __name__ == '__main__':
    main()
