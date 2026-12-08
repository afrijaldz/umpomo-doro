#!/usr/bin/env python3
"""Draws the app icon and the button images into assets/.

Run it only when an icon changes; the PNGs it writes are committed, so the app
itself needs no Pillow. Needs Pillow: python3 tools/make_icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent.parent / "assets"

# Must match BG in pomodoro.py. Button images paint the area outside their circle
# in this colour and leave the circle transparent, so the label behind the image
# decides the button colour and the edge stays smooth on any colour.
BG = (0x1C, 0x1C, 0x22)
WHITE = (255, 255, 255, 255)

SCALE = 4  # draw 4x larger, then shrink, for smooth edges


def finish(image, size, name):
    # Shrink in premultiplied alpha so edges do not get a dark fringe.
    small = image.convert("RGBa").resize((size, size), Image.LANCZOS).convert("RGBA")
    small.save(ASSETS / name)


def button(size, name, draw_icon):
    s = size * SCALE
    image = Image.new("RGBA", (s, s), BG + (255,))
    draw = ImageDraw.Draw(image)
    draw.ellipse((0, 0, s - 1, s - 1), fill=BG + (0,))
    draw_icon(draw, s)
    finish(image, size, name)


def play(draw, s):
    draw.polygon([(s * 0.40, s * 0.30), (s * 0.40, s * 0.70), (s * 0.72, s * 0.50)], fill=WHITE)


def pause(draw, s):
    w = s * 0.09
    for x in (s * 0.38, s * 0.62 - w):
        draw.rounded_rectangle((x, s * 0.31, x + w, s * 0.69), radius=w * 0.3, fill=WHITE)


def reset(draw, s):
    width = round(s * 0.075)
    box = (s * 0.29, s * 0.29, s * 0.71, s * 0.71)
    draw.arc(box, start=-60, end=230, fill=WHITE, width=width)
    # Arrow head at the start of the arc (top right), pointing along the turn.
    draw.polygon([(s * 0.60, s * 0.22), (s * 0.76, s * 0.34), (s * 0.58, s * 0.42)], fill=WHITE)


def skip(draw, s):
    draw.polygon([(s * 0.33, s * 0.32), (s * 0.33, s * 0.68), (s * 0.60, s * 0.50)], fill=WHITE)
    draw.rounded_rectangle((s * 0.61, s * 0.32, s * 0.68, s * 0.68), radius=s * 0.02, fill=WHITE)


def pin(draw, s):
    draw.rounded_rectangle((s * 0.38, s * 0.24, s * 0.62, s * 0.32), radius=s * 0.03, fill=WHITE)
    draw.polygon([(s * 0.42, s * 0.32), (s * 0.58, s * 0.32), (s * 0.62, s * 0.52), (s * 0.38, s * 0.52)], fill=WHITE)
    draw.rounded_rectangle((s * 0.30, s * 0.51, s * 0.70, s * 0.57), radius=s * 0.03, fill=WHITE)
    draw.line((s * 0.50, s * 0.56, s * 0.50, s * 0.77), fill=WHITE, width=round(s * 0.05))


def folder(draw, s):
    draw.rounded_rectangle((s * 0.27, s * 0.31, s * 0.48, s * 0.42), radius=s * 0.03, fill=WHITE)
    draw.rounded_rectangle((s * 0.27, s * 0.36, s * 0.73, s * 0.69), radius=s * 0.04, fill=WHITE)


def minus(draw, s):
    draw.rounded_rectangle((s * 0.30, s * 0.46, s * 0.70, s * 0.54), radius=s * 0.04, fill=WHITE)


def plus(draw, s):
    minus(draw, s)
    draw.rounded_rectangle((s * 0.46, s * 0.30, s * 0.54, s * 0.70), radius=s * 0.04, fill=WHITE)


def app_icon():
    s = 1024 * SCALE
    image = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    # Vertical coral gradient inside a rounded square.
    gradient = Image.new("RGBA", (1, s))
    top, bottom = (255, 128, 104), (226, 62, 78)
    for y in range(s):
        t = y / (s - 1)
        gradient.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,))
    gradient = gradient.resize((s, s))
    mask = Image.new("L", (s, s), 0)
    margin = s * 0.06
    ImageDraw.Draw(mask).rounded_rectangle((margin, margin, s - margin, s - margin), radius=s * 0.22, fill=255)
    image.paste(gradient, (0, 0), mask)

    ring = (s * 0.24, s * 0.26, s * 0.76, s * 0.78)
    width = round(s * 0.075)
    # The faint full ring goes on its own layer so it blends with the gradient.
    track = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(track).arc(ring, start=0, end=360, fill=(255, 255, 255, 90), width=width)
    image = Image.alpha_composite(image, track)

    draw = ImageDraw.Draw(image)
    draw.arc(ring, start=-90, end=180, fill=WHITE, width=width)
    # Rounded ends of the progress arc.
    r = width / 2
    for cx, cy in ((s * 0.50, s * 0.26 + r), (s * 0.24 + r, s * 0.52)):
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE)
    # Small leaf on top, a nod to the tomato.
    draw.ellipse((s * 0.47, s * 0.12, s * 0.62, s * 0.21), fill=(92, 201, 120, 255))
    draw.ellipse((s * 0.47, s * 0.49, s * 0.53, s * 0.55), fill=WHITE)

    for size in (1024, 256, 128):
        finish(image, size, f"icon-{size}.png")


def main():
    ASSETS.mkdir(exist_ok=True)
    button(52, "play.png", play)
    button(52, "pause.png", pause)
    button(36, "reset.png", reset)
    button(36, "skip.png", skip)
    button(28, "pin.png", pin)
    button(28, "folder.png", folder)
    button(22, "minus.png", minus)
    button(22, "plus.png", plus)
    app_icon()


if __name__ == "__main__":
    main()
