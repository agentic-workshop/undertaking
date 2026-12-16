"""Cut the 16-pixel order button into two 20-tile strips."""
import sys

plates = []
for active in (False, True):
    def colour(x, y):
        x = min(x-2, 152-x)
        if x < 0 or y > 14:
            return 0
        inset = [4, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 4][y]
        if x < inset:
            return 0
        if y == 14:
            return 1
        if active:
            if y == 0 or x == inset:
                return 3
            if y == 13:
                return 1
            if x == 3 and y in (6,7,8):
                return 0
            return 2
        if (y == 1 or y == 13) and x in (3, 4):
            return 2
        if x == inset or y == 0:
            return 1
        if x <= 2 and y in (6,7,8):
            return 2
        return 0
    for half in (0, 1):
        pixels = []
        for column in range(20):
            for y in range(8*half, 8*half+8):
                for bit in range(2):
                    pixels.append(sum(((colour(8*column+x,y) >> bit)&1) << (7-x) for x in range(8)))
        plates.append(pixels)

with open(sys.argv[1], 'w') as f:
    print('static const uint8_t plates[4][320]={',file=f)
    for plate in plates:
        print('    {'+','.join(map(str, plate))+'},',file=f)
    print('};',file=f)
