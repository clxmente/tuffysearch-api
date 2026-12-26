"""Worked examples. Each expected number can be checked by hand."""

import json
from pathlib import Path

import pytest

from metrics import dcg, ndcg, recall, reciprocal_rank

GRADES = {"CPSC 335": 3, "CPSC 535": 1}


def test_perfect_order_scores_one():
    assert ndcg(["CPSC 335", "CPSC 535"], GRADES) == 1.0


def test_swapping_the_top_two_costs_points():
    # A grade of 3 is worth 2^3 - 1 = 7, and a grade of 1 is worth 2^1 - 1 = 1.
    # Position 1 divides by log2(2) = 1. Position 2 divides by log2(3) = 1.585.
    # Swapped: 1/1 + 7/1.585 = 5.416. Perfect: 7/1 + 1/1.585 = 7.631.
    assert dcg([1, 3]) == pytest.approx(5.416, abs=0.001)
    assert dcg([3, 1]) == pytest.approx(7.631, abs=0.001)
    assert ndcg(["CPSC 535", "CPSC 335"], GRADES) == pytest.approx(0.710, abs=0.001)


def test_recall_ignores_order_but_reciprocal_rank_does_not():
    swapped = ["CPSC 535", "CPSC 335"]
    assert recall(swapped, GRADES) == 1.0
    assert reciprocal_rank(swapped, GRADES) == 0.5


def test_courses_below_the_cutoff_do_not_count():
    ranked = ["MATH 335", "CPSC 335"]
    assert recall(ranked, GRADES, k=1) == 0.0
    assert reciprocal_rank(ranked, GRADES, k=1) == 0.0
    assert ndcg(ranked, GRADES, k=1) == 0.0


def test_every_graded_course_is_in_the_catalog_exactly_once():
    root = Path(__file__).parent
    catalog = json.loads(
        (root.parent / "data" / "processed_2025-2026_catalog.json").read_text()
    )
    codes = [course["course_code"] for course in catalog]
    for query in json.loads((root / "queries.json").read_text()):
        for code, grade in query["grades"].items():
            assert codes.count(code) == 1, code
            assert grade in (1, 2, 3)
