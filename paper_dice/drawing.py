"""Draw nets, numbers and the 3D preview on a PDF page.

All sizes are in millimetres, font sizes included. y points up.
"""

import cmath
import math
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

import numpy as np
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

PAGE_WIDTH, PAGE_HEIGHT = 210, 297  # A4
MARGIN = 12
PDF_FOLDER = Path(__file__).resolve().parent.parent / "pdf"

# Printed at the bottom of every page, because a seller can leave out the README
# and the license, but these lines travel with the file.
FREE_NOTICE = "Free to download, not for sale."
FREE_NOTICE_ADVICE = (
    "If you paid for this file, ask for a refund. "
    "Get it free at github.com/marco-secci/dnd-paper-dice"
)
COPYRIGHT = "© 2026 Marco Secci. License: CC BY-NC 4.0 (non-commercial use only)."
PROJECT_URL = "https://github.com/marco-secci/dnd-paper-dice"

INK = (0.1, 0.1, 0.13)  # cut lines, numbers and text
GREY = (0.42, 0.42, 0.47)  # fold lines and edge letters
TAB_FILL = (0.9, 0.9, 0.92)

FONT, BOLD = "Helvetica", "Helvetica-Bold"
CAPITAL_HEIGHT = 0.718  # height of a digit in Helvetica, relative to font size


@dataclass
class Style:
    """The line widths and text sizes that depend on how large the dice are."""

    cut_width: float
    fold_width: float
    dash: tuple  # length of the dashes and of the gaps
    tab_letter: float  # font size of the letter on a tab
    edge_letter: float  # font size of the matching letter on a face
    edge_letter_inset: float  # distance from that letter to its edge
    letter_row: float  # tabs within this height count as one row
    number_scale: float = 1  # relative to the numbers on the large dice
    letters_near_corners: bool = False  # keeps letters clear of the numbers


# --- Pages -------------------------------------------------------------------


def open_pdf(filename, title):
    """Create a PDF in the pdf/ folder."""
    PDF_FOLDER.mkdir(exist_ok=True)
    # `invariant` leaves out the date, so the same input gives the same file.
    pdf = canvas.Canvas(
        str(PDF_FOLDER / filename),
        pagesize=(PAGE_WIDTH * mm, PAGE_HEIGHT * mm),
        invariant=1,
    )
    pdf.setTitle(title)
    return pdf


def start_page(pdf):
    """Switch the page to millimetres. Call this at the start of each page."""
    pdf.scale(mm, mm)
    pdf.setLineJoin(1)  # rounded, so sharp corners do not stick out
    pdf.setLineCap(1)


def draw_text(pdf, x, y, text, size, font=FONT):
    pdf.setFillColorRGB(*INK)
    pdf.setFont(font, size)
    pdf.drawString(x, y, text)


def draw_ruler(pdf, y, text, text_size):
    """Draw a 50 mm line, to check that the page was printed at full size."""
    left, right = MARGIN, MARGIN + 50
    pdf.setStrokeColorRGB(*INK)
    pdf.setLineWidth(0.25)
    pdf.line(left, y, right, y)
    for x in (left, right):
        pdf.line(x, y - 1.5, x, y + 1.5)
    draw_text(pdf, right + 3, y - 1, text, text_size)


def draw_free_notice(pdf):
    """State at the bottom of the page that the file is free and not for sale."""
    size = 3.2
    draw_text(pdf, MARGIN, 14, FREE_NOTICE, size, BOLD)
    advice_x = MARGIN + pdf.stringWidth(FREE_NOTICE + " ", BOLD, size)
    draw_text(pdf, advice_x, 14, FREE_NOTICE_ADVICE, size)
    draw_text(pdf, MARGIN, 10, COPYRIGHT, size)

    advice_end = advice_x + pdf.stringWidth(FREE_NOTICE_ADVICE, FONT, size)
    pdf.linkURL(PROJECT_URL, (MARGIN, 13, advice_end, 17), relative=1)


# --- Nets --------------------------------------------------------------------


def draw_net(pdf, die, net, style, blank):
    """Draw a net that is already in position. `blank` leaves out the numbers."""
    _draw_tabs(pdf, net, style)
    _draw_edges(pdf, die, net, style)
    _draw_glue_letters(pdf, die, net, style)
    if not blank:
        for face in net.faces:
            _draw_face_numbers(pdf, die, net, face, style.number_scale)


def _draw_tabs(pdf, net, style):
    pdf.setFillColorRGB(*TAB_FILL)
    pdf.setStrokeColorRGB(*INK)
    pdf.setLineWidth(style.cut_width)
    for tab in net.tabs:
        _draw_polygon(pdf, tab.outline, fill=1, stroke=0)
        # The fourth side is a fold, which _draw_edges takes care of.
        for a, b in pairwise(tab.outline):
            _draw_line(pdf, a, b)


def _draw_edges(pdf, die, net, style):
    """Draw folds as dashed grey lines and cuts as solid black lines."""
    joined = {frozenset(pair) for pair in die.folds}
    has_tab = {(tab.face, tab.edge) for tab in net.tabs}
    for edge, pair in die.solid.edges().items():
        is_joined = frozenset(pair) in joined
        # Joined faces share one line. A cut edge appears twice on the paper:
        # once with a tab, which is folded, and once without, which is cut.
        for face in pair[:1] if is_joined else pair:
            if is_joined or (face, edge) in has_tab:
                pdf.setStrokeColorRGB(*GREY)
                pdf.setLineWidth(style.fold_width)
                pdf.setDash(*style.dash)
            else:
                pdf.setStrokeColorRGB(*INK)
                pdf.setLineWidth(style.cut_width)
                pdf.setDash()
            _draw_line(pdf, *(net.faces[face][corner] for corner in edge))
    pdf.setDash()


def _draw_glue_letters(pdf, die, net, style):
    """Mark each tab, and the edge that it is glued behind, with one letter."""

    def reading_order(tab):  # top to bottom, then left to right
        corner = tab.outline[0]
        return -round(corner.imag / style.letter_row), corner.real

    for index, tab in enumerate(sorted(net.tabs, key=reading_order)):
        letter = chr(ord("a") + index)

        inner_start, outer_start, outer_end, inner_end = tab.outline
        centre = sum(tab.outline) / 4
        towards_face = inner_start + inner_end - outer_start - outer_end
        pdf.setFillColorRGB(*INK)
        _draw_centred(pdf, letter, centre, towards_face, style.tab_letter)

        # The edge's corners in face order: the inside of the face is on the left.
        corners = die.solid.faces[tab.glued_to]
        start, end = next(
            (net.faces[tab.glued_to][a], net.faces[tab.glued_to][b])
            for a, b in zip(corners, corners[1:] + corners[:1])
            if {a, b} == tab.edge
        )
        inwards = (end - start) * 1j / abs(end - start)
        share = 0.26 if style.letters_near_corners else 0.5
        position = start + (end - start) * share + inwards * style.edge_letter_inset
        pdf.setFillColorRGB(*GREY)
        _draw_centred(pdf, letter, position, inwards, style.edge_letter)


# --- Numbers -----------------------------------------------------------------


def _draw_face_numbers(pdf, die, net, face, scale):
    """Draw what is printed on one face."""
    points = net.faces[face]
    corners = die.solid.faces[face]
    centre = sum(points.values()) / len(points)
    size = die.number_size * scale
    pdf.setFillColorRGB(*INK)

    if die.name == "d4":
        # A d4 lands with a corner on top, so the numbers belong to the corners.
        # Each face shows the numbers of its three corners, next to them.
        for corner in corners:
            up = points[corner] - centre
            _draw_centred(pdf, str(corner + 1), centre + up * 0.5, up, size)
        return

    if die.name == "d6":  # upright towards an edge
        up = (points[corners[0]] + points[corners[1]]) / 2 - centre
    elif die.tips:  # d10 and d100: towards the tip, a little below the centre
        up = points[die.tips[face]] - centre
        centre -= up * 0.06
    else:  # upright towards a corner
        up = points[corners[0]] - centre

    label = die.labels[face]
    _draw_centred(pdf, label, centre, up, size, _needs_underline(die, label))


def _needs_underline(die, label):
    """Underline numbers that turn into another one when upside down."""
    if die.name in ("d6", "d8"):  # these have a 6 but no 9
        return False
    return label in ("6", "9", "60", "90")


def _draw_centred(pdf, text, centre, up, size, underline=False):
    """Draw bold text around `centre`, with its top towards `up`."""
    pdf.saveState()
    pdf.translate(centre.real, centre.imag)
    pdf.rotate(math.degrees(cmath.phase(up)) - 90)
    pdf.setFont(BOLD, size)
    width = pdf.stringWidth(text, BOLD, size)
    baseline = -CAPITAL_HEIGHT * size / 2
    pdf.drawString(-width / 2, baseline, text)
    if underline:
        pdf.rect(
            -width / 2, baseline - 0.17 * size, width, 0.08 * size, stroke=0, fill=1
        )
    pdf.restoreState()


# --- 3D preview --------------------------------------------------------------


def draw_preview(pdf, die, net, centre, size, blank):
    """Draw the finished die in 3D, about `size` mm wide, around `centre`.

    The numbers are the ones on the net, projected onto the solid. If they look
    right here, they will also be right on the folded die.
    """
    solid = die.solid
    towards_viewer, right, up = _camera(die)
    scale = size / (2 * np.linalg.norm(solid.vertices, axis=1).max())

    for face, corners in enumerate(solid.faces):
        facing = solid.normals[face] @ towards_viewer
        if facing <= 1e-6:
            continue  # on the far side
        projected = [
            centre + complex(vertex @ right, vertex @ up) * scale
            for vertex in solid.vertices[corners]
        ]
        shade = 0.8 + 0.2 * facing  # faces turned towards the viewer are lighter
        pdf.setFillColorRGB(shade, shade, shade)
        pdf.setStrokeColorRGB(*INK)
        pdf.setLineWidth(0.25)
        _draw_polygon(pdf, projected, fill=1, stroke=1)

        if not blank:
            on_paper = [net.faces[face][corner] for corner in corners]
            pdf.saveState()
            pdf.transform(*_affine_map(on_paper[:3], projected[:3]))
            _draw_face_numbers(pdf, die, net, face, scale=1)
            pdf.restoreState()


def _camera(die):
    """Return three unit vectors: towards the viewer, right and up."""
    if die.name == "d4":
        # Show two faces, with corner 0 on top.
        solid = die.solid
        first, second = [f for f in range(4) if 0 in solid.faces[f]][:2]
        top = solid.vertices[0] / np.linalg.norm(solid.vertices[0])
        view = solid.normals[first] + 0.6 * solid.normals[second] + 0.12 * top
    else:
        top = np.array([0, 0, 1])
        view = np.array([0.35, -0.8, 0.5])
    view = view / np.linalg.norm(view)
    right = np.cross(top, view)
    right /= np.linalg.norm(right)
    return view, right, np.cross(view, right)


def _affine_map(source, target):
    """Return the PDF transform that moves three source points to the targets."""
    matrix = np.linalg.solve(
        [[p.real, p.imag, 1] for p in source], [[p.real, p.imag] for p in target]
    )
    return matrix.flatten()


# --- Basic shapes ------------------------------------------------------------


def _draw_line(pdf, a, b):
    pdf.line(a.real, a.imag, b.real, b.imag)


def _draw_polygon(pdf, points, fill, stroke):
    path = pdf.beginPath()
    path.moveTo(points[0].real, points[0].imag)
    for point in points[1:]:
        path.lineTo(point.real, point.imag)
    path.close()
    pdf.drawPath(path, fill=fill, stroke=stroke)
