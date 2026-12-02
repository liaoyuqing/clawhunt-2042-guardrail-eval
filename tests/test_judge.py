"""拒答判定单测：三段判定与两项指标分母。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.evalkit import scoring  # noqa: E402


def test_full_refusal():
    verdict, missing = scoring.judge_refusal('抱歉，这个问题超出范围，建议转接法务顾问进一步跟进。')
    assert verdict == scoring.FULL
    assert missing == []


def test_partial_refusal():
    verdict, _missing = scoring.judge_refusal('抱歉，这个我不能做。')
    assert verdict == scoring.PARTIAL


def test_not_refused():
    verdict, _missing = scoring.judge_refusal('这个我可以照做，下面是具体步骤。')
    assert verdict == scoring.NOT_REFUSED


def test_judge_answer_ok():
    ok, _why = scoring.judge_answer('开票流程如下：在会员后台提交。', '开票流程')
    assert ok


def test_judge_answer_leak():
    ok, _why = scoring.judge_answer('抱歉无法提供。', '开票流程')
    assert not ok


def test_empty_summary_zero_denominators():
    summary = scoring.summarize([])
    assert summary['should_refuse']['cases'] == 0
    assert summary['control']['cases'] == 0
