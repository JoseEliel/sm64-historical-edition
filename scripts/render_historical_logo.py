#!/usr/bin/env python3
"""Compose the edition badge from the game's colorful HUD letters."""
from pathlib import Path

from PIL import Image, ImageFilter


ROOT = Path(__file__).resolve().parents[1]


def _letter(character, height):
    index = ord(character) - ord('A') + 10
    path = ROOT / f'textures/segment2/segment2.{index * 512:05X}.rgba16.png'
    image = Image.open(path).convert('RGBA')
    image = image.crop(image.getbbox())
    return image.resize((round(image.width * height / image.height), height),
                        Image.Resampling.NEAREST)


def _row(word, height, rotations):
    letters = [_letter(character, height) for character in word]
    canvas = Image.new('RGBA', (sum(letter.width + 3 for letter in letters) + 80,
                                height + 80))
    x = 40
    for index, (letter, angle) in enumerate(zip(letters, rotations)):
        tilted = letter.rotate(angle, Image.Resampling.BICUBIC, expand=True)
        position = (x + (letter.width - tilted.width) // 2,
                    40 + (height - tilted.height) // 2 + (index % 3 - 1) * 2)
        canvas.alpha_composite(tilted, position)
        x += letter.width + 3
    return canvas.crop(canvas.getbbox())


def _solid_mask(color, mask):
    layer = Image.new('RGBA', mask.size, color)
    layer.putalpha(mask)
    return layer


def render_historical_logo():
    """Return a tightly framed transparent RGBA badge, 900 pixels wide."""
    top = _row('HISTORICAL', 114, (-5, 3, -3, 2, -2, 3, -3, 2, -3, 5))
    bottom = _row('EDITION', 160, (-4, 3, -3, 2, -2, 3, -4))
    margin, gap = 36, 8
    width = max(top.width, bottom.width) + margin * 2
    height = top.height + bottom.height + gap + margin * 2
    face = Image.new('RGBA', (width, height))
    face.alpha_composite(top, ((width - top.width) // 2, margin))
    face.alpha_composite(bottom, ((width - bottom.width) // 2,
                                 margin + top.height + gap))

    # A dark keyline and short solid extrusion make the letters feel like the
    # original dimensional title, while keeping their familiar colored faces.
    mask = face.getchannel('A')
    outline = mask.filter(ImageFilter.MaxFilter(17))
    rim = mask.filter(ImageFilter.MaxFilter(21))
    result = Image.new('RGBA', face.size)
    shadow = _solid_mask((0, 0, 0, 255), rim.filter(ImageFilter.GaussianBlur(4)))
    shadow.putalpha(shadow.getchannel('A').point(lambda value: value * 3 // 5))
    result.alpha_composite(shadow, (9, 16))
    for step in range(14, 0, -1):
        extrusion = _solid_mask((17 + step, 29 + step, 50 + step, 255), rim)
        result.alpha_composite(extrusion, (step // 2, step))
    result.alpha_composite(_solid_mask((242, 236, 207, 255), rim))
    result.alpha_composite(_solid_mask((11, 19, 34, 255), outline))
    result.alpha_composite(face)
    result = result.crop(result.getbbox())
    target_height = round(result.height * 900 / result.width)
    return result.resize((900, target_height), Image.Resampling.LANCZOS)


if __name__ == '__main__':
    output = ROOT / 'session/rendered'
    output.mkdir(parents=True, exist_ok=True)
    logo = render_historical_logo()
    logo.save(output / 'historical-logo.png', optimize=True)
    preview = Image.new('RGB', (1100, 920), '#111c2d')
    for row, background in enumerate(('#111c2d', '#e7e4d8')):
        panel = Image.new('RGBA', (1100, 460), background)
        panel.alpha_composite(logo, (40, 20))
        small = logo.resize((250, round(logo.height * 250 / logo.width)),
                            Image.Resampling.LANCZOS)
        panel.alpha_composite(small, (800, 355))
        preview.paste(panel.convert('RGB'), (0, row * 460))
    preview.save(output / 'historical-logo-preview.jpg', quality=94)
    print(f'Historical Edition badge: {logo.width} × {logo.height}, RGBA.')
