"""Make the large templates: one die per A4 page.

python make_dice.py            numbered dice
python make_dice.py --blank    dice without numbers
"""

import argparse

from paper_dice import drawing
from paper_dice.dice import build_dice
from paper_dice.nets import make_net, rotate_to_fit

TAB_DEPTH = 9  # mm
TAB_RATIO = 0.36  # maximum tab depth, relative to the length of its edge

# The space for the net, between the instructions and the ruler.
NET_MAX_WIDTH, NET_MAX_HEIGHT = 188, 192
NET_CENTRE_Y = 125

STYLE = drawing.Style(
    cut_width=0.25,
    fold_width=0.2,
    dash=(1.6, 1.2),
    tab_letter=3.4,
    edge_letter=2.5,
    edge_letter_inset=2.1,
    letter_row=15,
)

SUBTITLES = {"d100": "percentile die, 10 faces"}  # the others: "N faces"

NOTES = {
    "d4": "Read the number standing upright at the top point; "
    "it is the same on all three visible sides.",
    "d6": "Opposite faces add up to 7.",
    "d8": "Opposite faces add up to 9. Bonus: needed for a full D&D set.",
    "d10": "Numbered 0-9; a 0 counts as 10. Opposite faces add up to 9.",
    "d12": "Opposite faces add up to 13.",
    "d20": "Opposite faces add up to 21.",
    "d100": "Roll with the d10: tens from this one, units from the d10. "
    "00 and 0 together = 100.",
}
BLANK_NOTE = "Blank faces: write or draw your own."
BLANK_D10_NOTE = BLANK_NOTE + " Print this page twice if you also want a d100."

INSTRUCTIONS = (
    "1. Cut along the solid outline, keeping the grey tabs.",
    (
        "2. Score the dashed lines, then fold them all away from you "
        "(print stays outside)."
    ),
    (
        "3. Glue each tab behind the edge with the same letter. "
        "Leave the last face until the end."
    ),
)


def draw_page(pdf, die, blank):
    drawing.start_page(pdf)
    draw_header(pdf, die, blank)

    net = make_net(die.solid, die.folds, TAB_DEPTH, TAB_RATIO)
    net, height = rotate_to_fit(net, NET_MAX_WIDTH, NET_MAX_HEIGHT)
    bottom_middle = complex(drawing.PAGE_WIDTH / 2, NET_CENTRE_Y - height / 2)
    net = net.moved(1, bottom_middle)

    drawing.draw_preview(pdf, die, net, centre=178 + 267j, size=30, blank=blank)
    drawing.draw_net(pdf, die, net, STYLE, blank)
    drawing.draw_ruler(
        pdf, 22, 'This line is 50 mm when printed at 100% / "Actual size".', 3.2
    )
    drawing.draw_free_notice(pdf)
    pdf.showPage()


def draw_header(pdf, die, blank):
    left = drawing.MARGIN
    subtitle = SUBTITLES.get(die.name, f"{len(die.solid.faces)} faces")
    note = NOTES[die.name]
    if blank:
        note = BLANK_D10_NOTE if die.name == "d10" else BLANK_NOTE

    drawing.draw_text(pdf, left, 267, die.name, 15, drawing.BOLD)
    drawing.draw_text(pdf, left, 258.5, subtitle, 4.6)
    drawing.draw_text(pdf, left, 252.5, note, 3.5)
    for line, text in enumerate(INSTRUCTIONS):
        drawing.draw_text(pdf, left, 244 - 5 * line, text, 3.5)


def main():
    parser = argparse.ArgumentParser(description="Make the large dice templates.")
    parser.add_argument("--blank", action="store_true", help="leave out the numbers")
    blank = parser.parse_args().blank

    dice = build_dice()
    if blank:
        del dice["d100"]  # without numbers it is the same as the d10

    filename = f"dnd-paper-dice-A4{'-blank' if blank else ''}.pdf"
    pdf = drawing.open_pdf(filename, "DnD paper dice - A4 templates")
    for die in dice.values():
        draw_page(pdf, die, blank)
    pdf.save()
    print(f"Saved pdf/{filename}")


if __name__ == "__main__":
    main()
