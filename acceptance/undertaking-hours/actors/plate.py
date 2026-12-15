#!/usr/bin/env python3
"""Print the exported two-bit cuts on the mine's dark palette."""
import argparse
from pathlib import Path
import re

from PIL import Image, ImageDraw


def rows(text, name, columns):
    body = text.split(name, 1)[1].split("{", 1)[1].split("};")[0]
    fields = [int(match, 0) for match in re.findall(r"0x[0-9a-f]+|\d+", body, re.I)]
    assert len(fields) % columns == 0
    return [fields[i:i+columns] for i in range(0, len(fields), columns)]


def rgb(word):
    return tuple(((word >> shift) & 31) * 8 for shift in (0, 5, 10))


def palette(text):
    body = text.split("mine_obj_palettes", 1)[1].split("{", 1)[1].split("};")[0]
    return [rgb(int(color, 0)) for color in re.findall(r"0x[0-9a-f]+|\d+", body, re.I)]


def place(page, point, data, colors, flip=0, scale=2):
    x0, y0 = point
    pen = ImageDraw.Draw(page)
    for y in range(8):
        lo, hi = data[(7-y if flip&2 else y)*2:][:2]
        for x in range(8):
            bit = x if flip&1 else 7-x
            shade = (lo >> bit & 1) | ((hi >> bit & 1) << 1)
            if shade:
                x1, y1 = x0+x*scale, y0+y*scale
                pen.rectangle((x1,y1,x1+scale-1,y1+scale-1),fill=colors[shade])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("generated", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = (args.generated / "hours_actors.h").read_text()
    cuts = rows(data, "hours_actor_cuts", 16)
    overview = rows(data, "hours_actor_tiles", 16)
    pieces = rows(data, "hours_actor_pieces", 3)
    patterns = rows((args.generated / "obj" / "zoom_patterns_c.c").read_text(), "patterns[]", 16)
    colors = palette((args.generated / "obj" / "art_assets.c").read_text())

    page = Image.new("RGB", (480, 355), "#161221")
    pen = ImageDraw.Draw(page)
    pen.text((10,8), "HOUSE OF HOURS    /    MINE CREATURES", fill="#ffd796")
    pen.text((10,27), "1x overview", fill="#bbb0bd")
    pen.text((126,27), "3x field", fill="#bbb0bd")
    pen.text((357,27), "Crowd cuts", fill="#bbb0bd")
    for i, (name, cut) in enumerate(zip(("Bell mite", "Flintback", "Giant fungus", "Giant ooze"), cuts)):
        large = i>=2
        y = 49+i*75
        pen.line((8,y+72,470,y+72),fill="#5a425a")
        pen.text((10,y+2), name, fill="#ffd796")
        palette_id, *poses = cut
        tint = colors[palette_id*4:palette_id*4+4]
        for pose in range(3 if large else 2):
            start, first, count, narrow, narrow_count = poses[pose*5:pose*5+5]
            for n in range(4 if large else 1):
                place(page, (9+34*pose+(n%2)*16,y+27+(n//2)*16), overview[start+n], tint)
            for j, (begin, size) in enumerate(((first, count), (narrow, narrow_count))):
                if not size:
                    continue
                x0 = (12 if large else 28)+pose*(73 if j==0 else 37)+(115 if j==0 else 345)
                for packed,x,py in pieces[begin:begin+size]:
                    assert (packed >> 11) & 7 == palette_id
                    place(page,(x0+x*2,y+py*2),patterns[packed&2047],tint,packed>>14)
    page.save(args.output)


if __name__ == "__main__":
    main()
