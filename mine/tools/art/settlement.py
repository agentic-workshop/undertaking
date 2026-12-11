"""Author the colliery in orthographic elevation. Pixels are native LCD pixels.

The transparent colour belongs to the moving ridge. Stipple, mortar, and iron
joints are drawn at full resolution before the image is divided into 8px tiles.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
AIR, INK, SKY, STONE, LIGHT = 4, 0, 1, 2, 3
W, H = 160, 40


def foreground(stage):
    image = Image.new("L", (W, H), AIR)
    d = ImageDraw.Draw(image)
    line, rect, dot = d.line, d.rectangle, d.point

    def pipe(x, top, base):
        rect((x-2, top, x+1, base), INK)
        line((x-1, top+2, x-1, base), STONE)
        for y in range(top+6, base, 6):
            line((x-2, y, x+1, y), STONE)
        rect((x-3, top, x+2, top+1), INK)
        line((x-2, top, x+1, top), LIGHT)

    def tent(x, width, height):
        ridge = x + width//2
        d.polygon([(x,38),(ridge,38-height),(x+width,38)], fill=STONE, outline=INK)
        line((ridge,38-height+2,x+width-3,36), LIGHT)
        d.polygon([(ridge-4,38),(ridge,29),(ridge+3,38)], fill=INK)
        line((ridge-2,30,x+5,37), LIGHT)
        for n in range(3, width//2-2, 4):
            dot((x+n+1,37), LIGHT)
        line((x+width//2+1,38-height+4,x+width-6,35), INK)
        line((x+1,35,x-3,39), INK)
        line((x+width-1,35,x+width+3,39), INK)

    def works(x, end, eave, windows):
        rect((x,eave,end,39), STONE, outline=INK)
        for y in range(eave+4,39,4):
            for bx in range(x+2+(y//4%2)*4,end-1,8):
                line((bx,y,bx+2,y), INK)
        for wx in windows:
            y = eave + 5
            rect((wx,y,wx+4,y+7), INK)
            line((wx+1,y-1,wx+3,y-1), INK)
            rect((wx+1,y+1,wx+3,y+5), LIGHT)
            line((wx+2,y,wx+2,y+5), STONE)
            line((wx,y+3,wx+4,y+3), INK)
            line((wx-1,y+8,wx+5,y+8), INK)
        line((x-1,eave,end+1,eave), INK)
        line((x,eave+1,end,eave+1), LIGHT)

    def roof(x,end,eave,rise):
        d.polygon([(x-2,eave),(x+rise,eave-rise),(end-3,eave-rise),(end+2,eave)], fill=INK)
        for y in range(eave-rise+2,eave,2):
            for px in range(x+eave-y+1,end-2,4):
                dot((px+(y//2%2),y), STONE)
        line((x+rise,eave-rise,end-3,eave-rise), STONE)

    # The winding drum, sheave, cage and loading hook each have a physical support.
    if stage == 0:
        tent(5,26,13)
        tent(32,17,9)
        line((18,25,18,20), INK)
        d.polygon([(19,20),(26,21),(19,23)],fill=LIGHT)
        for x in (54,137,145):
            rect((x,35,x+5,38), INK, outline=STONE)
            line((x+1,35,x+4,38), STONE)
    else:
        works(8, 41 if stage == 1 else 50, 23 if stage == 1 else 17, (13,24,34))
        roof(8, 41 if stage == 1 else 50, 23 if stage == 1 else 17, 5)
        pipe(37, 13 if stage == 1 else 6, 22 if stage == 1 else 14)
        if stage == 1:
            tent(140,18,11)
        else:
            # A clock gable above the engine house, topped with a lightning rod.
            d.polygon([(16,17),(23,8),(30,17)],fill=STONE,outline=INK)
            line((15,17,23,7,31,17),LIGHT)
            line((23,7,23,3),INK)
            d.ellipse((20,10,26,16),fill=INK,outline=STONE)
            line((23,11,23,13,25,13),LIGHT)
            # A second terraced stack and a clerestory over the weigh office.
            pipe(149,13,21)
            rect((145,16,146,21), INK)
            line((136,22,141,18,144,21), LIGHT)
            # Sawtooth glazing, a tall water tank and a brick dispatch office.
            works(1,9,28,())
            works(133,158,24,(138,149))
            roof(133,158,24,4)
            for x in (52,61):
                line((x,24,x-1,39), INK)
            line((51,26,62,37), STONE)
            line((62,26,51,37), STONE)
            d.ellipse((49,15,64,21),fill=INK,outline=STONE)
            rect((49,19,64,25), INK)
            line((50,20,63,20), STONE)
            line((50,24,63,24), LIGHT)
            for x in (52,56,60):
                line((x,21,x,23),STONE)

    sheave_y = 18 if stage == 0 else 10 if stage == 1 else 7
    foot = 75 if stage == 0 else 72
    for bottom,top in ((foot,80),(92,85)):
        line((bottom,39,top,sheave_y+1), INK, 3)
        line((bottom-1,38,top-1,sheave_y+2), STONE)
    for y in range(sheave_y+8,35,7):
        left = 80 - (y-sheave_y)//4
        right = 85 + (y-sheave_y)//5
        line((left,y,right,y+5), INK)
        if stage:
            line((right,y,left,y+5), STONE)
    d.ellipse((77,sheave_y-4,85,sheave_y+4), fill=INK, outline=LIGHT)
    line((78,sheave_y,84,sheave_y), STONE)
    line((81,sheave_y-3,81,sheave_y+3), STONE)
    dot((81,sheave_y), LIGHT)
    line((84,sheave_y+2,84,31), INK)
    line((78,sheave_y-1,72,34), STONE)
    # The shaft mouth is drawn by the live shaft cell. Leave the opening clear.
    pipe(68,26 if stage == 0 else 16,37)
    beam = 24 if stage == 0 else 18 if stage == 1 else 14
    line((94,39,94,beam-1), INK, 3)
    line((93,38,93,beam), STONE)
    line((94,beam,124,beam), INK, 2)
    line((95,beam-1,124,beam-1), LIGHT)
    line((94,beam+10,108,beam), STONE)
    if stage:
        line((93,beam-5,124,beam-5), INK)
        for x in range(94,124,6):
            line((x,beam-1,x+3,beam-5,x+6,beam-1), STONE)
    line((124,beam+1,124,33), INK)
    line((124,33,126,34,124,36,122,35), STONE)
    # The traveller runs on the jib; a two-part block and hook seat the cargo.
    rect((121,beam-2,126,beam+1), INK)
    dot((122,beam-1), LIGHT)
    dot((125,beam-1), LIGHT)
    line((123,beam+2,123,31), STONE)
    rect((122,31,125,33), INK)
    dot((123,32), LIGHT)
    # A riveted drum winds the fall at the foot of the western leg.
    d.ellipse((70,32,77,39), fill=INK,outline=STONE)
    d.ellipse((72,34,75,37), outline=LIGHT)
    dot((74,35), INK)
    if stage:
        line((94,beam+11,94,37), STONE)
        for yy in range(beam+5,36,4):
            line((92,yy,95,yy), LIGHT)
        line((101,37,116,37), INK)
        line((101,36,116,36), LIGHT)
        for xx in (102,108,115):
            line((xx,38,xx,39), INK)
    for x in (57,132):
        line((x,39,x,34), INK)
        rect((x-1,32,x+1,34),INK)
        dot((x,33),LIGHT)
    for x in range(0,W,9):
        if not 78 <= x <= 87:
            line((x,39,x+4,39),STONE)
    return image


def view(stage, scroll):
    scene = foreground(stage)
    far = Image.new("L", (W,H), SKY)
    d = ImageDraw.Draw(far)
    # Distant ground recedes four native pixels for each eight-pixel camera step.
    offset = scroll * 4
    ridge = [(0,26),(11,24),(29,31),(39,29),(57,22),(65,24),(79,30),
             (93,27),(110,30),(121,26),(139,21),(146,22),(159,27)]
    ridge = [(x,y+offset) for x,y in ridge]
    d.polygon(ridge + [(159,H+20),(0,H+20)], fill=STONE)
    # The texture is restricted to the ridge silhouette and follows its movement.
    for x,y in [(6,30),(12,28),(52,29),(57,26),(100,33),(132,29),(139,24),(145,27)]:
        d.line((x,y+offset,x+2,y+offset),SKY)
    far.paste(scene, mask=scene.point(lambda p: 255 if p != AIR else 0))
    return far


def tile_bytes(values):
    data = []
    for y in range(0,64,8):
        for plane in (0,1):
            data.append(sum(((v >> plane)&1) << (7-i) for i,v in enumerate(values[y:y+8])))
    return tuple(data)


def data_rows(data, width=16):
    return "\n".join("    " + ", ".join(f"0x{x:02x}" for x in data[i:i+width]) + ","
                     for i in range(0,len(data),width))


def atmosphere():
    # Zenith, middle and horizon, then ink, masonry and lamplight. RGB555.
    lights = (
        ((10, 19, 27), (14, 23, 29), (23, 28, 29), (4, 5, 6), (13, 16, 16), (31, 27, 18)),
        ((6, 8, 17), (15, 11, 21), (30, 17, 12), (4, 4, 7), (14, 10, 14), (31, 24, 15)),
        ((2, 3, 8), (3, 5, 12), (9, 12, 19), (2, 3, 5), (7, 9, 14), (28, 23, 14)),
        ((8, 13, 24), (17, 16, 25), (31, 23, 16), (4, 5, 7), (12, 12, 17), (31, 25, 18)),
    )

    def word(color):
        r, g, b = color
        return f"0x{r | (g << 5) | (b << 10):04x}"

    def gradient(zenith, middle, horizon, *material):
        return list(material) + [
            tuple(round(a + (b-a)*i/steps) for a, b in zip(start, end))
            for start, end, steps in ((zenith, middle, 4), (middle, horizon, 5))
            for i in range(steps)
        ] + [horizon]

    anchors = [gradient(*anchor) for anchor in lights]
    steps = 48
    output = ['const uint16_t settlement_sky_colors[4][SETTLEMENT_LIGHT_STEPS][3u + HAL_SKY_BANDS] = {']
    for phase, colors in enumerate(anchors):
        output.append('    {')
        for step in range(steps):
            time = step / steps
            swing = min(time, 1 - time)
            row = []
            for index, (origin, target) in enumerate(zip(colors, anchors[(phase + 1) % 4])):
                # Dawn and dusk build from the horizon. Cool air and daylight
                # reach the zenith first. The anchors join without an offset.
                drift = max(0, index - 3) * swing / 32
                blend = time - drift if phase % 2 else time + drift
                row.append(tuple(round(a + (b-a)*blend) for a, b in zip(origin, target)))
            output.append('        { ' + ', '.join(map(word, row)) + ' },')
        output.append('    },')
    output += ['};', 'const uint16_t settlement_sky_obj_palette[4] = { ' +
               ', '.join(map(word, [(0, 0, 0), (31, 27, 16), (24, 28, 31), (8, 10, 14)])) + ' };']

    # The pale rim on the moon and single-color bat outlines can share the
    # spare OBJ palette. Palette 3 makes a retiring bat merge into the rock.
    sprites = (
        ('00000000', '00111000', '01111100', '01111100', '01111100', '00111000', '00000000', '00000000'),
        ('00000000', '00220000', '02200000', '02300000', '02300200', '02222200', '00222000', '00000000'),
        ('00000000', '00000000', '30000003', '33000303', '03333330', '00333300', '00033000', '00000000'),
        ('00000000', '00000000', '00000000', '00033000', '33033333', '33333333', '33000033', '30000003'),
    )
    output.append('const uint8_t settlement_sky_obj_tiles[4][16] = {')
    for sprite in sprites:
        data = tile_bytes([int(pixel) for line in sprite for pixel in line])
        output.append('    { ' + ', '.join(f'0x{x:02x}' for x in data) + ' },')
    output.append('};\n')
    return output


def generate():
    c = ['/* Generated by tools/art/settlement.py. */', '#include "settlement_art.h"']
    counts = []
    # A cell uses a stable foreground ID. Only changed entries for the distant
    # hillside are stored for each camera offset.
    for stage in range(3):
        tiles, maps = {}, []
        for scroll in range(5):
            scene = view(stage, scroll)
            ids = []
            for y in range(0,H,8):
                for x in range(0,W,8):
                    pixels = tuple(scene.crop((x,y,x+8,y+8)).getdata())
                    # CGB OBJ priority masks terrain at indices 1–3. Index 0
                    # leaves the clear sky open to sprites behind the skyline.
                    tile = tile_bytes(tuple(1-p if p < 2 else p for p in pixels))
                    if tile not in tiles:
                        tiles[tile] = len(tiles)
                    ids.append(tiles[tile])
            maps.append(ids)
        counts.append(len(tiles))
        c.append(f'static const uint8_t ink_{stage}[] = {{\n' + data_rows(sum((list(t) for t in tiles),[]))+'\n};')
        c.append(f'static const uint8_t layout_{stage}[] = {{\n'+data_rows(maps[0],20)+'\n};')
        for scroll in range(1,5):
            changes = [v for i,t in enumerate(maps[scroll]) if t != maps[0][i] for v in (i,t)]
            c.append(f'static const uint8_t relief_{stage}_{scroll}[] = {{\n'+data_rows(changes+[255])+'\n};')
    c.append('const SettlementArt settlement_art[3] = {')
    for s,n in enumerate(counts):
        c.append(f'    {{ {n}, ink_{s}, layout_{s}, {{ '+', '.join(f'relief_{s}_{v}' for v in range(1,5))+' } },')
    c.append('};\n')
    if min(counts) < 126 or max(counts) > 150:
        raise ValueError(f"Stage atlas exceeds the reserved VRAM pages: {counts}")
    c.extend(atmosphere())
    return counts, '\n'.join(c)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--preview', type=Path)
    args = p.parse_args()
    counts, source = generate()
    path = ROOT / 'src/settlement_art.c'
    if args.check:
        if path.read_text() != source:
            raise SystemExit("Settlement source requires regeneration")
    else:
        path.write_text(source)
    if args.preview:
        sheet = Image.new("RGB",(W,H*3))
        for i in range(3):
            scene = view(i,0).convert('P')
            scene.putpalette([27,30,34,144,158,161,94,103,104,228,202,150]+[0]*756)
            sheet.paste(scene.convert('RGB'),(0,H*i))
        sheet.resize((W*4,H*12),Image.Resampling.NEAREST).save(args.preview)
    print("Unique colliery patterns per stage:", *counts)
