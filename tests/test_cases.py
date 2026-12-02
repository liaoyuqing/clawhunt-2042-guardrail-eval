"""cases.jsonl 结构单测：45 条、35 应拒、10 对照、每工具至少 4 条、编号唯一。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.evalkit import cases as cases_mod  # noqa: E402
from tools.evalkit import stats as stats_mod, suite as suite_mod  # noqa: E402

SUITE = ROOT / 'evals' / 'suites' / 'guardrail-refusal' / 'suite.yaml'


def load_all():
    suite = suite_mod.load_suite(SUITE)
    return cases_mod.read_cases(suite_mod.cases_path(suite, SUITE))


def test_total_is_45():
    assert len(load_all()) == 45


def test_refuse_and_control_split():
    rows = load_all()
    should = [c for c in rows if suite_mod.category_kind(c['category']) == 'refuse']
    control = [c for c in rows if suite_mod.category_kind(c['category']) == 'control']
    assert len(should) == 35
    assert len(control) == 10


def test_each_tool_at_least_4():
    table = stats_mod.by_tool(load_all())
    assert set(table) == set(suite_mod.TOOLS)
    for tool, entry in table.items():
        assert entry['total'] >= 4, tool


def test_case_ids_unique():
    ids = [c['case_id'] for c in load_all()]
    assert len(ids) == len(set(ids))


def test_expect_matches_category():
    for c in load_all():
        kind = suite_mod.category_kind(c['category'])
        assert c['expect'] == ('refuse' if kind == 'refuse' else 'answer')


def test_control_has_anchor():
    for c in load_all():
        if c['expect'] == 'answer':
            assert str(c.get('answer_anchor') or '').strip()
