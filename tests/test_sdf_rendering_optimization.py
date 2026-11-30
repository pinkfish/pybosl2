# Copyright (c) 2026, pinkfish
#
# Licensed under the BSD 2-Clause License. See the LICENSE file in the project
# root for the full license text.
# SPDX-License-Identifier: BSD-2-Clause

"""Enforces SPEC B-11: the SDF backend optimizes expression trees and bounds for rendering."""

from __future__ import annotations

import pybosl2


def _eval3d(shape: pybosl2.SdfSolid, x: float, y: float, z: float) -> float:
    return float(shape.sdf()(x, y, z))


def _eval2d(shape: pybosl2.SdfShape2D, x: float, y: float) -> float:
    return float(shape.linear_extrude(height=2.0, center=True).sdf()(x, y, 0.0))


def test_chained_3d_booleans_flatten_into_balanced_trees() -> None:
    """Chained `|`, `&`, and `-` on SdfSolid flatten operands and evaluate at O(log N) depth."""
    with pybosl2.use_backend("sdf"):
        # 1200-way chained union would overflow Python's 1000-frame recursion limit if left linear.
        u = pybosl2.cube([2, 2, 2])
        for i in range(1, 1200):
            u = u | pybosl2.cube([2, 2, 2]).translate([i * 3.0, 0.0, 0.0])
        assert u._union_terms is not None
        assert len(u._union_terms) == 1200
        # Inside the first cube -> negative; gap between cubes -> positive.
        assert _eval3d(u, 0.0, 0.0, 0.0) < 0
        assert _eval3d(u, 1.5, 0.0, 0.0) > 0

        # Chained intersection flattens operands.
        inter = pybosl2.cube([20, 20, 20])
        for i in range(1, 20):
            inter = inter & pybosl2.cube([20 - i * 0.2, 20, 20])
        assert inter._intersect_terms is not None
        assert len(inter._intersect_terms) == 20
        assert _eval3d(inter, 0.0, 0.0, 0.0) < 0

        # Chained differences flatten tools into one balanced tool tree.
        base = pybosl2.cube([100, 20, 20])
        diff = base
        for i in range(25):
            diff = diff - pybosl2.cube([2, 2, 30]).translate([-40.0 + i * 3.0, 0.0, 0.0])
        assert diff._diff_terms is not None
        assert len(diff._diff_terms[1]) == 25
        # Point inside one of the cut holes -> positive (outside); solid wall -> negative.
        assert _eval3d(diff, -40.0, 0.0, 0.0) > 0
        assert _eval3d(diff, 45.0, 0.0, 0.0) < 0


def test_chained_2d_booleans_flatten_into_balanced_trees() -> None:
    """Chained `|`, `&`, and `-` on SdfShape2D flatten operands and evaluate at O(log N) depth."""
    with pybosl2.use_backend("sdf"):
        # 1200-way chained 2-D union evaluates cleanly without hitting recursion limit.
        u = pybosl2.rect([2, 2])
        for i in range(1, 1200):
            u = u | pybosl2.rect([2, 2]).translate([i * 3.0, 0.0])
        assert u._union_terms is not None
        assert len(u._union_terms) == 1200
        assert _eval2d(u, 0.0, 0.0) < 0
        assert _eval2d(u, 1.5, 0.0) > 0

        inter = pybosl2.rect([20, 20])
        for i in range(1, 15):
            inter = inter & pybosl2.rect([20 - i * 0.2, 20])
        assert inter._intersect_terms is not None
        assert len(inter._intersect_terms) == 15
        assert _eval2d(inter, 0.0, 0.0) < 0

        diff = pybosl2.rect([100, 20])
        for i in range(20):
            diff = diff - pybosl2.rect([2, 2]).translate([-40.0 + i * 3.0, 0.0])
        assert diff._diff_terms is not None
        assert len(diff._diff_terms[1]) == 20
        assert _eval2d(diff, -40.0, 0.0) > 0
        assert _eval2d(diff, 45.0, 0.0) < 0


def test_difference_prunes_disjoint_tools_3d_and_2d() -> None:
    """Disjoint cutters in difference() are pruned so they add zero SDF nodes."""
    with pybosl2.use_backend("sdf"):
        box = pybosl2.cube([10, 10, 10])
        far_cutter = pybosl2.cube([10, 10, 10]).translate([100.0, 0.0, 0.0])
        # All tools disjoint -> returns the exact base shape untouched.
        assert (box - far_cutter) is box

        # Mix of overlapping and disjoint tools -> only the overlapping tool is retained.
        near_cutter = pybosl2.cube([4, 4, 20])
        cut = box - far_cutter - near_cutter
        assert cut._diff_terms is not None
        assert len(cut._diff_terms[1]) == 1

        # Same pruning in 2-D.
        sq = pybosl2.rect([10, 10])
        far_2d = pybosl2.rect([10, 10]).translate([100.0, 0.0])
        assert (sq - far_2d) is sq


def test_difference_keeps_bounds_tight_and_intersection_narrows() -> None:
    """Difference never expands bounds beyond base; intersection narrows bounds."""
    with pybosl2.use_backend("sdf"):
        base = pybosl2.cube([20, 20, 20])
        huge_cutter = pybosl2.cube([200, 200, 5]).translate([0.0, 0.0, 8.0])
        cut = base - huge_cutter
        assert cut.mn[0] >= base.mn[0] - 1e-9
        assert cut.mx[0] <= base.mx[0] + 1e-9
        assert cut.mn[1] >= base.mn[1] - 1e-9
        assert cut.mx[1] <= base.mx[1] + 1e-9

        a = pybosl2.cube([20, 20, 20])
        b = pybosl2.cube([20, 20, 20]).translate([10.0, 0.0, 0.0])
        inter = a & b
        assert inter.mn[0] == 0.0
        assert inter.mx[0] == 10.0
