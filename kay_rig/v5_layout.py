"""EP01 V5 finishing, adapted from kay_full/restyle.py at 6d008807."""
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HEADER = Path(__file__).with_name("assets") / "header_05_one_leg_extended.png"
HEADER_SHA = "a664c3f384f9c1bb6277066a06fc12b40adf5f7ccdb42a75665e44c83e30cb05"
BACKGROUND = (9, 10, 13)
NAMES = ("MADNESS", "OBSESSION", "DISCIPLINE", "MOTIVATION")
COLORS = ("#FFFFFF", "#DA1452", "#3F7FE9", "#F6C93A")
HEIGHTS = (379, 377, 375, 378)
WIDTHS = (972, 972, 974, 972)


def label(name, color, font):
    image = Image.new("RGBA", (500, 48), BACKGROUND)
    draw = ImageDraw.Draw(image)
    width = int(draw.textlength(name, font=font)) + 60
    opacity = Image.new("L", image.size)
    opacity.putdata([
        int(min(1, max(0, (width+30-x)/30)) * min(1, (48-y)/8) * 205)
        for y in range(48) for x in range(500)
    ])
    image.putalpha(opacity)
    draw.ellipse((20, 19, 32, 31), fill=color)
    draw.text((44, 5), name, font=font, anchor="lt", fill=color,
              stroke_width=1, stroke_fill="#09090A")
    return image


class Layout:
    def __init__(self):
        if sha256(HEADER.read_bytes()).hexdigest() != HEADER_SHA:
            raise ValueError("V5 header identity mismatch")
        self.header = Image.open(HEADER).convert("RGB")
        if self.header.size != (1080, 205):
            raise ValueError("V5 header dimensions changed")
        font = ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-Black.ttf", 42)
        self.labels = [label(name, color, font) for name, color in zip(NAMES, COLORS)]

    def frame(self, paths):
        if len(paths) != 4:
            raise ValueError("Four lanes required")
        result = Image.new("RGB", (1080, 1920), BACKGROUND)
        result.paste(self.header)
        y = 205
        for path, height, width, overlay in zip(paths, HEIGHTS, WIDTHS, self.labels):
            with Image.open(path) as image:
                if image.size != (1080, height):
                    raise ValueError(f"Unexpected lane dimensions in {path}")
                x = (1080 - width) // 2
                result.paste(image.crop((x, 0, x+width, height)), (x, y))
                result.paste(overlay, (x, y), overlay)
            y += height + 2
        if y - 2 != 1720:
            raise ValueError("V5 footer position changed")
        return result
