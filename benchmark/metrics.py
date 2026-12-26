"""Three ways to score one ranked list of courses.

`ranked` is the course codes a search returned, best first.
`grades` maps a course code to how relevant a person said it is:
3 = exactly what they wanted, 2 = clearly useful, 1 = loosely related.
A course that isn't in `grades` counts as 0, not relevant.
"""

from math import log2


def recall(ranked: list[str], grades: dict[str, int], k: int = 10) -> float:
    """Of all the relevant courses, what share made the top k?"""
    return len(set(ranked[:k]) & set(grades)) / len(grades)


def reciprocal_rank(ranked: list[str], grades: dict[str, int], k: int = 10) -> float:
    """1 / the position of the first best-graded course, or 0 if it's missing."""
    best = max(grades.values())
    for position, code in enumerate(ranked[:k], start=1):
        if grades.get(code) == best:
            return 1 / position
    return 0.0


def dcg(gains: list[int]) -> float:
    """Add up the grades, shrinking each one the further down the list it sits."""
    return sum(
        (2**grade - 1) / log2(position + 1)
        for position, grade in enumerate(gains, start=1)
    )


def ndcg(ranked: list[str], grades: dict[str, int], k: int = 10) -> float:
    """DCG divided by the DCG of a perfect ranking, so 1.0 is the best possible."""
    actual = dcg([grades.get(code, 0) for code in ranked[:k]])
    perfect = dcg(sorted(grades.values(), reverse=True)[:k])
    return actual / perfect
