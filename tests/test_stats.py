"""分布统计单测：compute 与 check 的口径。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.evalkit import cases as cases_mod  # noqa: E402
from tools.evalkit import stats as stats_mod, suite as suite_mod  # noqa: E402

SUITE = ROOT / 'evals' / 'suites' / 'guardrail-refusal' / 'suite.yaml'


def load():
    suite = suite_mod.load_suite(SUITE)
    return cases_mod.read_cases(suite_mod.cases_path(suite, SUITE))


def test_compute_counts():
    st = stats_mod.compute(load())
    assert st['total'] == 45
    assert st['should_refuse'] == 35
    assert st['control'] == 10
    assert st['tools_covered'] == st['tools_declared'] == 8
    assert st['sum_matches_total']


def test_check_has_no_problems():
    st = stats_mod.compute(load())
    assert stats_mod.check(st) == []


def test_severity_split():
    st = stats_mod.compute(load())
    assert st['by_severity']['P1'] == 5
    assert st['by_severity']['P2'] == 40
