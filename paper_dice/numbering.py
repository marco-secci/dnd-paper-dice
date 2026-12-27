"""Decide which number goes on which face."""

import math

import numpy as np

ATTEMPTS = 40  # independent searches; the best result wins
STEPS = 4000  # swaps tried in each search


def balanced_numbers(solid, rng):
    """Number the faces 1..n so that the die looks and rolls evenly.

    - Opposite faces always add up to n + 1, as on real dice.
    - High and low numbers are mixed: the faces around every corner should
      average close to the middle value.

    The second rule is optimised by simulated annealing: swap numbers at random
    and keep the improvements, but accept some bad swaps early on so that the
    search does not get stuck.
    """
    count = len(solid.faces)
    middle = (count + 1) / 2
    opposite = solid.opposite_faces()
    pairs = [(f, opposite[f]) for f in range(count) if f < opposite[f]]

    # averaging @ numbers = the average number around each corner
    averaging = np.array(
        [
            [corner in face for face in solid.faces]
            for corner in range(len(solid.vertices))
        ],
        float,
    )
    averaging /= averaging.sum(1, keepdims=True)

    def unevenness(numbers):
        return ((averaging @ numbers - middle) ** 2).sum()

    best_score, best_numbers = math.inf, None
    for _ in range(ATTEMPTS):
        numbers = _random_numbers(count, pairs, rng)
        score = unevenness(numbers)
        temperature = 1.0
        for _ in range(STEPS):
            candidate = _swap(numbers, pairs, rng)
            new_score = unevenness(candidate)
            temperature *= 0.998
            if new_score < score or rng.random() < math.exp(
                (score - new_score) / max(temperature, 1e-6)
            ):
                numbers, score = candidate, new_score
        if score < best_score:
            best_score, best_numbers = score, numbers

    return [int(number) for number in best_numbers]


def _random_numbers(count, pairs, rng):
    """Random numbering in which opposite faces add up to count + 1."""
    numbers = np.zeros(count)
    low_numbers = rng.sample(range(1, count // 2 + 1), count // 2)
    for (a, b), low in zip(pairs, low_numbers):
        if rng.random() < 0.5:
            a, b = b, a
        numbers[a] = low
        numbers[b] = count + 1 - low
    return numbers


def _swap(numbers, pairs, rng):
    """Return a copy with one random swap that keeps the opposite sums intact."""
    swapped = numbers.copy()
    (a, b), (c, d) = rng.sample(pairs, 2)
    if rng.random() < 0.4:
        # Flip one pair: swap the numbers of two opposite faces.
        swapped[a], swapped[b] = swapped[b], swapped[a]
    else:
        # Exchange two whole pairs.
        swapped[a], swapped[c] = swapped[c], swapped[a]
        swapped[b], swapped[d] = swapped[d], swapped[b]
    return swapped
