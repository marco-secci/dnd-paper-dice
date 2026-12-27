"""3D solids: corners, faces, and which faces touch each other."""

import math
from dataclasses import dataclass

import numpy as np
from scipy.spatial import ConvexHull


@dataclass
class Solid:
    """A convex solid centred on the origin. Lengths are in millimetres."""

    vertices: np.ndarray  # one row (x, y, z) per corner
    faces: list  # per face: its corner indices, counter-clockwise from outside
    normals: np.ndarray  # per face: unit vector pointing outwards

    def scaled(self, factor):
        """Return a copy that is `factor` times as large."""
        return Solid(self.vertices * factor, self.faces, self.normals)

    def edges(self):
        """Map each edge, a frozenset of two corners, to the two faces it joins."""
        edges = {}
        for face, corners in enumerate(self.faces):
            for a, b in zip(corners, corners[1:] + corners[:1]):
                edges.setdefault(frozenset((a, b)), []).append(face)
        return edges

    def neighbours(self):
        """Map each face to the set of faces it shares an edge with."""
        neighbours = {face: set() for face in range(len(self.faces))}
        for a, b in self.edges().values():
            neighbours[a].add(b)
            neighbours[b].add(a)
        return neighbours

    def opposite_faces(self):
        """For each face, return the face that points the other way."""
        return [int(np.argmin(self.normals @ normal)) for normal in self.normals]


def solid_from_points(points, face_distance):
    """Build the solid whose corners are `points`.

    It is scaled so that opposite faces are `face_distance` mm apart.
    """
    vertices = np.array(points, float)
    hull = ConvexHull(vertices)

    # ConvexHull splits every face into triangles. Triangles that lie in the
    # same plane belong to the same face, so group them by plane equation.
    corners_by_plane = {}
    for triangle, equation in zip(hull.simplices, hull.equations):
        plane = tuple(np.round(equation, 5) + 0.0)  # + 0.0 turns -0.0 into 0.0
        corners_by_plane.setdefault(plane, set()).update(triangle)

    faces, normals = [], []
    for plane, corners in corners_by_plane.items():
        normal = np.array(plane[:3])
        faces.append(_sort_around(vertices, list(corners), normal))
        normals.append(normal)

    # The last number of a plane equation is minus its distance to the origin.
    centre_to_face = -max(plane[3] for plane in corners_by_plane)
    scale = face_distance / (2 * centre_to_face)
    return Solid(vertices * scale, faces, np.array(normals))


def _sort_around(vertices, corners, normal):
    """Sort a face's corners counter-clockwise, as seen from outside."""
    centre = vertices[corners].mean(0)
    x_axis = vertices[corners[0]] - centre
    x_axis /= np.linalg.norm(x_axis)
    y_axis = np.cross(normal, x_axis)

    def angle(corner):
        offset = vertices[corner] - centre
        return math.atan2(offset @ y_axis, offset @ x_axis)

    return sorted(corners, key=angle)
