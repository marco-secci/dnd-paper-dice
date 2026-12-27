"""The definition of each die: its shape, its folds and its numbers.

The "folds" of a die are the pairs of faces that stay joined on paper. They
must connect all faces without forming a loop. Every other edge is cut and
glued. Each `_..._folds` function below describes one net layout.
"""

import itertools
import math
import random
from dataclasses import dataclass

import numpy as np

from .geometry import Solid, solid_from_points
from .numbering import balanced_numbers

FACE_DISTANCE = 45  # mm between opposite faces of the large dice
D4_EDGE = 62  # mm; a d4 has no opposite faces, so it is sized by its edge
D10_HEIGHT = 1.1  # centre to tip of the d10, relative to its radius of 1
RANDOM_SEED = 4  # change this to get different number layouts

GOLDEN = (1 + 5**0.5) / 2

# Capital size of the printed numbers on the large dice (font size in mm).
NUMBER_SIZES = {
    "d4": 13,
    "d6": 26,
    "d8": 18,
    "d10": 15,
    "d12": 17,
    "d20": 9.8,
    "d100": 12.5,
}


@dataclass
class Die:
    name: str
    solid: Solid
    folds: list  # pairs of faces that stay joined on paper
    labels: list = None  # text on each face; None for the d4 (see drawing.py)
    tips: list = None  # d10/d100: the corner that each number points to

    @property
    def number_size(self):
        return NUMBER_SIZES[self.name]


def build_dice():
    """Build the whole set and return it as {name: Die}.

    The dice share one random generator, so building them in another order, or
    leaving one out, would give different number layouts.
    """
    rng = random.Random(RANDOM_SEED)
    dice = [
        _d4(),
        _numbered_die("d6", _cube_points(), _d6_folds, rng),
        _numbered_die("d8", _octahedron_points(), _d8_folds, rng),
        _ten_sided_die("d10", "{}"),
        _numbered_die("d12", _dodecahedron_points(), _d12_folds, rng),
        _numbered_die("d20", _icosahedron_points(), _d20_folds, rng),
        _ten_sided_die("d100", "{}0"),
    ]
    return {die.name: die for die in dice}


# --- Building each die -------------------------------------------------------


def _d4():
    points = [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]
    solid = solid_from_points(points, FACE_DISTANCE)
    edge = np.linalg.norm(solid.vertices[0] - solid.vertices[1])
    # One face in the middle, the other three around it.
    return Die("d4", solid.scaled(D4_EDGE / edge), folds=[(0, 1), (0, 2), (0, 3)])


def _numbered_die(name, points, choose_folds, rng):
    """A die numbered from 1 up: d6, d8, d12 or d20."""
    solid = solid_from_points(points, FACE_DISTANCE)
    labels = [str(number) for number in balanced_numbers(solid, rng)]
    return Die(name, solid, choose_folds(solid), labels)


def _ten_sided_die(name, label_format):
    """A d10 (0-9) or d100 (00-90). Both have the same shape."""
    solid = solid_from_points(_d10_points(), FACE_DISTANCE)
    neighbours = solid.neighbours()
    opposite = solid.opposite_faces()

    # Five faces meet at the top tip (corner 0), five at the bottom (corner 1).
    top = _in_order([f for f in range(10) if 0 in solid.faces[f]], neighbours)
    bottom = _in_order([f for f in range(10) if 1 in solid.faces[f]], neighbours)

    # Each half unfolds into a fan. Join the middle faces of the two fans, and
    # start the bottom fan two faces earlier so that its middle is the join.
    top_middle = top[2]
    bottom_middle = next(f for f in bottom if f in neighbours[top_middle])
    start = (bottom.index(bottom_middle) - 2) % 5
    bottom = bottom[start:] + bottom[:start]
    folds = _chain(top) + _chain(bottom) + [(top_middle, bottom_middle)]

    # As on real dice: odd numbers on one half, opposite faces add up to 9.
    numbers = [0] * 10
    for face, number in zip(top, (1, 7, 5, 3, 9)):
        numbers[face] = number
        numbers[opposite[face]] = 9 - number

    labels = [label_format.format(number) for number in numbers]
    tips = [0 if 0 in corners else 1 for corners in solid.faces]
    return Die(name, solid, folds, labels, tips)


# --- Corner coordinates (any size; they are scaled afterwards) ---------------


def _cube_points():
    return list(itertools.product((-1, 1), repeat=3))


def _octahedron_points():
    return [
        tuple(sign * (i == axis) for i in range(3))
        for axis in range(3)
        for sign in (1, -1)
    ]


def _d10_points():
    """Two tips, plus ten corners zigzagging around the middle."""
    # With this zigzag height, the four corners of each kite-shaped face lie in
    # one plane. Any other height would bend the faces.
    cos36 = math.cos(math.pi / 5)
    zigzag = D10_HEIGHT * (1 - cos36) / (1 + cos36)
    tips = [(0, 0, D10_HEIGHT), (0, 0, -D10_HEIGHT)]
    middle = [
        (math.cos(k * math.pi / 5), math.sin(k * math.pi / 5), zigzag * (-1) ** k)
        for k in range(10)
    ]
    return tips + middle


def _dodecahedron_points():
    """The corners of a cube, plus three golden-ratio rectangles."""
    points = _cube_points()
    for a, b in itertools.product((1, -1), repeat=2):
        points += [
            (0, a / GOLDEN, b * GOLDEN),
            (a / GOLDEN, b * GOLDEN, 0),
            (a * GOLDEN, 0, b / GOLDEN),
        ]
    return points


def _icosahedron_points():
    """The corners of three golden-ratio rectangles at right angles."""
    points = []
    for a, b in itertools.product((1, -1), repeat=2):
        points += [(0, a, b * GOLDEN), (a, b * GOLDEN, 0), (a * GOLDEN, 0, b)]
    return points


# --- Net layouts -------------------------------------------------------------


def _d6_folds(solid):
    """The classic cross: a strip of four, with top and bottom on one square."""
    top, bottom, ring = _split_top_bottom(solid)
    return _chain(ring) + [(ring[1], top), (ring[1], bottom)]


def _d8_folds(solid):
    """A strip of six triangles, with the last two attached near its middle."""
    neighbours = solid.neighbours()
    top, bottom, ring = _split_top_bottom(solid)
    # Every other triangle of the strip touches the top, the rest the bottom.
    top_joint = next(f for f in ring[1:3] if top in neighbours[f])
    bottom_joint = next(f for f in ring[2:4] if bottom in neighbours[f])
    return _chain(ring) + [(top_joint, top), (bottom_joint, bottom)]


def _d12_folds(solid):
    """Two "flowers", each a pentagon with five petals, joined by two petals."""
    neighbours = solid.neighbours()
    top, bottom = 0, solid.opposite_faces()[0]
    folds = [(top, petal) for petal in neighbours[top]]
    folds += [(bottom, petal) for petal in neighbours[bottom]]
    top_petal = min(neighbours[top])
    bottom_petal = min(neighbours[top_petal] & neighbours[bottom])
    return folds + [(top_petal, bottom_petal)]


def _d20_folds(solid):
    """A strip of ten triangles, with five more along each side."""
    neighbours = solid.neighbours()
    top_corner = 0
    bottom_corner = int(np.argmin(solid.vertices @ solid.vertices[top_corner]))
    faces = range(len(solid.faces))
    top = [f for f in faces if top_corner in solid.faces[f]]
    bottom = [f for f in faces if bottom_corner in solid.faces[f]]
    ring = _in_order([f for f in faces if f not in top + bottom], neighbours)
    sides = [
        (face, next(n for n in neighbours[face] if n in ring)) for face in top + bottom
    ]
    return _chain(ring) + sides


def _split_top_bottom(solid):
    """Return a face, its opposite, and the ring of faces between them."""
    top, bottom = 0, solid.opposite_faces()[0]
    ring = [f for f in range(len(solid.faces)) if f not in (top, bottom)]
    return top, bottom, _in_order(ring, solid.neighbours())


def _in_order(faces, neighbours):
    """Order the faces of a ring so that each one touches the next."""
    ordered = [faces[0]]
    while len(ordered) < len(faces):
        ordered.append(
            next(f for f in faces if f in neighbours[ordered[-1]] and f not in ordered)
        )
    return ordered


def _chain(faces):
    """Join each face to the next one."""
    return list(itertools.pairwise(faces))
