"""Make the one-page set: all dice on one A4 page, close to real size.

python make_sheet.py            numbered dice
python make_sheet.py --blank    dice without numbers
"""

import argparse
from dataclasses import replace

from paper_dice import drawing
from paper_dice.dice import build_dice
from paper_dice.nets import make_net, rotate_to_fit

SCALE = 0.45  # size relative to the large templates; 0.45 is about 20 mm per die

TAB_DEPTH = 5.5  # mm
TAB_RATIO = 0.42  # maximum tab depth, relative to the length of its edge

# The page has two columns, filled from top to bottom.
COLUMN_CENTRES = (57, 153)
COLUMN_WIDTH = 92
COLUMN_TOP, COLUMN_BOTTOM = 264, 25
LABEL_HEIGHT = 6  # space for the name above each net

STYLE = drawing.Style(
    cut_width=0.18,
    fold_width=0.15,
    dash=(1, 0.8),
    tab_letter=2.3,
    edge_letter=1.7,
    edge_letter_inset=1.15,
    letter_row=7,
    number_scale=SCALE,
)
# The d20 has the smallest faces, so its numbers and letters need more care.
D20_STYLE = replace(STYLE, number_scale=SCALE * 0.92, letters_near_corners=True)


def draw_column(pdf, items, centre_x, blank):
    """Draw (label, die) pairs below each other, evenly spread."""
    nets = []
    for label, die in items:
        net = make_net(die.solid, die.folds, TAB_DEPTH, TAB_RATIO)
        net, height = rotate_to_fit(net, COLUMN_WIDTH)
        nets.append((label, die, net, height))

    used = sum(LABEL_HEIGHT + height for *_, height in nets)
    gap = (COLUMN_TOP - COLUMN_BOTTOM - used) / len(nets)
    if gap < 0:
        raise ValueError("the dice do not fit on the page; use a smaller SCALE")

    y = COLUMN_TOP
    for label, die, net, height in nets:
        drawing.draw_text(pdf, centre_x - 45, y - 4, label, 4, drawing.BOLD)
        y -= LABEL_HEIGHT + height
        style = D20_STYLE if die.name == "d20" else STYLE
        drawing.draw_net(pdf, die, net.moved(1, complex(centre_x, y)), style, blank)
        y -= gap


def draw_header(pdf):
    left = drawing.MARGIN
    drawing.draw_text(pdf, left, 279, "D&D paper dice, real size", 6, drawing.BOLD)
    drawing.draw_text(pdf, left, 273.5, 'Print at 100% / "Actual size".', 3)
    drawing.draw_text(
        pdf,
        left,
        269.5,
        "Cut the solid lines, score and fold the dashed lines away from you, "
        "glue each tab behind the edge with the same letter.",
        3,
    )


def main():
    parser = argparse.ArgumentParser(description="Make the one-page dice set.")
    parser.add_argument("--blank", action="store_true", help="leave out the numbers")
    blank = parser.parse_args().blank

    dice = build_dice()
    for die in dice.values():
        die.solid = die.solid.scaled(SCALE)

    d100_label = "d10 (for the d100)" if blank else "d100"
    columns = (
        [("d6", dice["d6"]), ("d8", dice["d8"]), ("d4", dice["d4"])],
        [
            ("d10", dice["d10"]),
            (d100_label, dice["d100"]),
            ("d12", dice["d12"]),
            ("d20", dice["d20"]),
        ],
    )

    filename = f"dnd-paper-dice-one-page{'-blank' if blank else ''}.pdf"
    pdf = drawing.open_pdf(filename, "DnD paper dice - one page, real size")
    drawing.start_page(pdf)
    draw_header(pdf)
    for centre_x, items in zip(COLUMN_CENTRES, columns):
        draw_column(pdf, items, centre_x, blank)
    drawing.draw_ruler(pdf, 22, "This line must measure 50 mm.", 3)
    drawing.draw_free_notice(pdf)
    pdf.save()
    print(f"Saved pdf/{filename}")


if __name__ == "__main__":
    main()
