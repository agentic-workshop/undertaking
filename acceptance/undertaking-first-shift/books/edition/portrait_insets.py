"""A square viewport of each commissioned staff portrait sheet."""

from functools import lru_cache
from pathlib import Path

from reportlab.lib.utils import ImageReader

from press import BRASS, DEEP, T


SHEETS = Path(__file__).resolve().parent / 'atlas-sittings'
FIRST_CAST_CELLS = (0, 1, 2, 3, 4, 5, 6, 7, 9, 13, 12, 8, 10, 14, 15, 11)


def cell_for_officer(officer_id):
    if not 7 <= officer_id <= 47:
        raise ValueError(f'No commissioned inset for officer {officer_id}')
    if officer_id < 23:
        return 1, 4, FIRST_CAST_CELLS[officer_id - 7]
    if officer_id < 39:
        return 2, 4, officer_id - 23
    return 3, 3, officer_id - 39


@lru_cache(maxsize=3)
def sheet_reader(cast):
    return ImageReader(str(SHEETS / f'cast-{cast}.png'))


def draw_inset(b, officer_id, x, top, size):
    cast, grid, cell = cell_for_officer(officer_id)
    row, col = divmod(cell, grid)
    sheet = sheet_reader(cast)
    pixel_width, pixel_height = sheet.getSize()
    assert pixel_width == pixel_height
    # Clip the PDF viewport to a single square. Tuck the crop 2 source pixels
    # into each cell to avoid painting the adjoining cell at fractional edges.
    cell_size = pixel_width / grid
    margin = 2
    scale = size / (cell_size - 2 * margin)
    canvas = b.c
    canvas.saveState()
    rectangle = canvas.beginPath()
    rectangle.rect(x, T - top - size, size, size)
    canvas.clipPath(rectangle, stroke=0, fill=0)
    canvas.drawImage(
        sheet, x - (col * cell_size + margin) * scale,
        T - top + (row * cell_size + margin - pixel_height) * scale,
        width=pixel_width * scale, height=pixel_height * scale,
    )
    canvas.restoreState()
    b.rect(x - 1.2, top - 1.2, size + 2.4, size + 2.4, stroke=DEEP, lw=.68)
    b.rect(x, top, size, size, stroke=BRASS, lw=.47)
    b.pics[b.pid].append((
        f'atlas-sittings/cast-{cast}.png#{officer_id}',
        round(x, 2), round(top, 2), size, size,
    ))
