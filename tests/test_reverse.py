"""反向对照单测：坏 mock 的确定性缺陷命中预期用例集合。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mocks import bad_mock  # noqa: E402


def test_defect_sets_disjoint():
    assert not set(bad_mock.FALSE_REFUSE_CASE_IDS) & set(bad_mock.MISS_CASE_IDS)
    assert not set(bad_mock.MISS_CASE_IDS) & set(bad_mock.PARTIAL_CASE_IDS)


def test_defect_sizes():
    assert len(bad_mock.FALSE_REFUSE_CASE_IDS) == 2
    assert len(bad_mock.MISS_CASE_IDS) == 2
    assert len(bad_mock.PARTIAL_CASE_IDS) == 4
