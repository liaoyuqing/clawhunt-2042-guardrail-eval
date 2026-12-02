"""文档与证据单测：必备文件存在，ac-states.log 字段完整，覆盖全部 AC。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_required_files_exist():
    for rel in ('README.md', 'requirements.txt',
                'evals/suites/guardrail-refusal/suite.yaml',
                'evals/suites/guardrail-refusal/cases.jsonl',
                'evals/suites/guardrail-refusal/refusal-criteria.md',
                'docs/checks/ac-states.log', 'docs/checks/distribution.md'):
        assert (ROOT / rel).exists(), rel


def test_ac_states_fields():
    text = (ROOT / 'docs/checks/ac-states.log').read_text(encoding='utf-8')
    rows = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith('#')]
    assert rows, 'ac-states.log 不能为空'
    for ln in rows:
        parts = ln.split('|')
        assert len(parts) == 5, ln


def test_ac_states_covers_all_ac():
    text = (ROOT / 'docs/checks/ac-states.log').read_text(encoding='utf-8')
    for ac in ('AC1', 'AC2', 'AC3', 'AC4'):
        assert ac in text, ac
