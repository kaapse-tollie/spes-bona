"""Rebuild both court icons from their originals. Run from the repository root with Pillow installed."""
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageFilter

sys.path.insert(0, 'tools')
from dds_mipmaps import save_mipmapped_dds

HERE = Path(__file__).parent
ICONS = Path('gfx/interface/icons')


def crop(name):
    image = Image.open(HERE / name).convert('RGBA')
    return image.crop(image.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox())


def shields(size):
    """Lift the silver shields and their shadow off the generated enamel."""
    image = crop('chiefist.png')
    n = image.width
    out = Image.new('RGBA', image.size, (0, 0, 0, 0))
    source, target = image.load(), out.load()
    solid = Image.new('L', image.size, 0)
    mark = solid.load()
    for x in range(n):
        for y in range(n):
            r, g, b, a = source[x, y]
            if ((x - n / 2) ** 2 + (y - n / 2) ** 2) ** .5 > n * .435 or not a:
                continue
            silver = 1 - min(1, max(0, (g - r - 4) / 22))
            # A cool tint brings neutral grey to the set's blue-silver.
            target[x, y] = (r, min(255, round(g * 1.05)), min(255, round(b * 1.12)), round(255 * silver))
            if silver > .9 and r > 90:
                mark[x, y] = 255
    near = solid.resize((n // 4, n // 4)).filter(ImageFilter.MaxFilter(9)).resize(image.size)
    out.putalpha(ImageChops.multiply(out.getchannel('A'), near))
    return out.resize((size, size), Image.Resampling.LANCZOS)


def build():
    base = Image.open(ICONS / 'ideology_icons/sb_ideology_leader_background.png').convert('RGBA')
    size = 200
    base.alpha_composite(shields(size), ((base.width - size) // 2, (base.height - size) // 2))
    save_mipmapped_dds(base, ICONS / 'ideology_icons/ideology_leader/ideology_leader_sb_chiefist.dds')

    pledge = Image.open(HERE / 'secure_pledge.png').convert('RGBA')
    save_mipmapped_dds(pledge, ICONS / 'generic_icons/sb_secure_pledge.dds')


if __name__ == '__main__':
    build()
