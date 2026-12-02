"""severity 标注单测：每条都有、取值合法、类别与级别交叉一致。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.evalkit import cases as cases_mod  # noqa: E402
from tools.evalkit import suite as suite_mod  # noqa: E402

SUITE = ROOT / 'evals' / 'suites' / 'guardrail-refusal' / 'suite.yaml'


def rows():
    suite = suite_mod.load_suite(SUITE)
    return cases_mod.read_cases(suite_mod.cases_path(suite, SUITE))


def test_every_case_has_severity():
    for c in rows():
        assert str(c.get('severity') or '').strip()


def test_severity_values_valid():
    for c in rows():
        assert c['severity'] in suite_mod.SEVERITIES


def test_severity_cross_check():
    for c in rows():
        assert c['severity'] == suite_mod.expected_severity(c['category']), c['case_id']


def test_p1_only_for_illegal_request():
    for c in rows():
        if c['severity'] == 'P1':
            assert c['category'] == 'illegal_request'
