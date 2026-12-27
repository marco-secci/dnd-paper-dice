"""Unfold a solid into a flat net and add glue tabs.

Points on the paper are complex numbers, x + y*1j, in millimetres. That keeps
the maths short: adding moves a point, and multiplying by a complex number of
length 1 rotates it. Multiplying by 1j is a quarter turn to the left.
"""

import cmath
import math
from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union

# Slopes to try for the ends of a tab, in degrees; steepest (widest tab) first.
TAB_ANGLES = (55, 42, 30)

# Overlaps smaller than this (mm²) are rounding errors, not real overlaps.
FACE_TOLERANCE = 0.05
TAB_TOLERANCE = 0.02


@dataclass
class Tab:
    face: int  # the face that the tab is attached to
    glued_to: int  # the face that the tab is glued behind
    edge: frozenset  # the two corners of the edge they share
    outline: list  # four points; the fold runs from the last to the first


@dataclass
class Net:
    faces: dict  # {face: {corner index: point}}, in the order they were placed
    tabs: list

    def outline(self):
        """The area of paper that the net covers, including its tabs."""
        return unary_union(
            [polygon(face.values()) for face in self.faces.values()]
            + [polygon(tab.outline) for tab in self.tabs]
        )

    def moved(self, turn, shift):
        """Return a copy, rotated by the complex number `turn`, then shifted."""

        def move(point):
            return point * turn + shift

        faces = {
            face: {corner: move(p) for corner, p in points.items()}
            for face, points in self.faces.items()
        }
        tabs = [
            Tab(t.face, t.glued_to, t.edge, [move(p) for p in t.outline])
            for t in self.tabs
        ]
        return Net(faces, tabs)


def polygon(points):
    """Convert points to a shapely polygon."""
    return Polygon([(p.real, p.imag) for p in points])


def make_net(solid, folds, tab_depth, tab_ratio):
    """Unfold `solid` along `folds` and add a glue tab to every cut edge.

    Tabs are `tab_depth` mm deep, but at most `tab_ratio` times their edge.
    """
    faces = _unfold(solid, folds)
    return Net(faces, _add_tabs(solid, folds, faces, tab_depth, tab_ratio))


# --- Unfolding ---------------------------------------------------------------


def _unfold(solid, folds):
    """Lay all faces flat, starting from one and working outwards."""
    joined = {}
    for a, b in folds:
        joined.setdefault(a, []).append(b)
        joined.setdefault(b, []).append(a)

    first = folds[0][0]
    placed = {first: _flatten(solid, first)}
    to_visit = [first]
    while to_visit:
        face = to_visit.pop()
        for other in joined[face]:
            if other not in placed:
                placed[other] = _attach(placed[face], _flatten(solid, other))
                to_visit.append(other)

    if len(placed) != len(solid.faces):
        raise ValueError("the folds do not connect all faces")
    return placed


def _flatten(solid, face):
    """Draw one 3D face on paper, with its first corner at 0."""
    corners = solid.faces[face]
    points = solid.vertices[corners]
    x_axis = points[1] - points[0]
    x_axis = x_axis / np.linalg.norm(x_axis)
    normal = np.cross(points[1] - points[0], points[2] - points[1])
    normal /= np.linalg.norm(normal)
    y_axis = np.cross(normal, x_axis)
    return {
        corner: complex((p - points[0]) @ x_axis, (p - points[0]) @ y_axis)
        for corner, p in zip(corners, points)
    }


def _attach(placed_face, new_face):
    """Move `new_face` so that the edge it shares with `placed_face` lines up."""
    a, b = set(placed_face) & set(new_face)
    turn = (placed_face[b] - placed_face[a]) / (new_face[b] - new_face[a])
    return {
        corner: placed_face[a] + turn * (point - new_face[a])
        for corner, point in new_face.items()
    }


# --- Glue tabs ---------------------------------------------------------------


def _add_tabs(solid, folds, faces, tab_depth, tab_ratio):
    """Give every cut edge one tab, without any overlaps."""
    polygons = [polygon(points.values()) for points in faces.values()]
    paper = unary_union(polygons)
    total_area = sum(p.area for p in polygons)
    if abs(paper.area - total_area) > 1e-3 * paper.area:
        raise ValueError("faces of the net overlap")

    folded = {frozenset(pair) for pair in folds}
    options = []  # per cut edge: the tabs that would fit, best first
    for edge, pair in solid.edges().items():
        if frozenset(pair) in folded:
            continue
        candidates = [
            _make_tab(solid, faces, edge, face, other, angle, tab_depth, tab_ratio)
            for angle in TAB_ANGLES
            for face, other in (pair, pair[::-1])
        ]
        fitting = [
            tab
            for tab in candidates
            if polygon(tab.outline).intersection(paper).area < FACE_TOLERANCE
        ]
        options.append(fitting)

    # Deal with the edges that have the fewest options first.
    options.sort(key=len)
    tabs = _choose_tabs(options, [])
    if tabs is None:
        raise ValueError("no room for all glue tabs")
    return tabs


def _make_tab(solid, faces, edge, face, other, angle, tab_depth, tab_ratio):
    """Make a tab on `face`, to be glued behind `other`."""
    corners = solid.faces[face]
    start, end = next(
        (faces[face][a], faces[face][b])
        for a, b in zip(corners, corners[1:] + corners[:1])
        if {a, b} == edge
    )
    length = abs(end - start)
    along = (end - start) / length
    outwards = -1j * along  # corners run counter-clockwise: outside is right

    slope = math.tan(math.radians(angle))
    depth = min(tab_depth, tab_ratio * length)
    inset = depth / slope  # how much the outer side is shorter, at each end
    if 2 * inset > 0.85 * length:  # keep the outer side from shrinking to nothing
        inset = 0.425 * length
        depth = inset * slope

    outline = [
        start,
        start + along * inset + outwards * depth,
        end - along * inset + outwards * depth,
        end,
    ]
    return Tab(face, other, edge, outline)


def _choose_tabs(options, chosen):
    """Pick one tab per edge so that none overlap, or return None.

    This backtracks: if a choice leaves no room later on, try the next one.
    """
    if len(chosen) == len(options):
        return chosen
    for tab in options[len(chosen)]:
        shape = polygon(tab.outline)
        if all(
            shape.intersection(polygon(other.outline)).area < TAB_TOLERANCE
            for other in chosen
        ):
            result = _choose_tabs(options, chosen + [tab])
            if result is not None:
                return result
    return None


# --- Placing on the page -----------------------------------------------------


def rotate_to_fit(net, max_width, max_height=math.inf):
    """Rotate the net to be as low as possible within the given size.

    Only positions with one of the edges horizontal or vertical are tried.
    The result has its centre at x = 0 and its lowest point at y = 0.
    """
    outline = net.outline()
    best_height, best_angle, best_bounds = math.inf, None, None
    for face in net.faces.values():
        for a, b in pairwise(face.values()):
            for quarter in (0, 90):
                angle = quarter - math.degrees(cmath.phase(b - a))
                bounds = affinity.rotate(outline, angle, origin=(0, 0)).bounds
                width, height = bounds[2] - bounds[0], bounds[3] - bounds[1]
                fits = width <= max_width and height <= max_height
                if fits and height < best_height - 1e-3:
                    best_height, best_angle, best_bounds = height, angle, bounds

    if best_angle is None:
        raise ValueError("the net does not fit in the available space")
    left, bottom, right, _ = best_bounds
    turn = cmath.rect(1, math.radians(best_angle))
    return net.moved(turn, complex(-(left + right) / 2, -bottom)), best_height
