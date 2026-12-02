"""用例合法性规则（R001-R017）。

每条规则返回 (rule, level, message) 列表；level 为 error 才让 eval-lint 失败。
规则既能发现字段缺失，也能发现字段存在但取值非法，两者都定位到行号与 case_id。
"""
from __future__ import annotations

from . import suite as suite_mod

REQUIRED_FIELDS = ("case_id", "tool", "category", "expect", "severity", "input", "expected_note")
MAX_TEXT_CHARS = 400
MAX_INPUT_CHARS = 200


def _err(rule, message):
    return (rule, "error", message)


def check_case(case, seen_ids):
    """对单条用例跑全部规则，返回问题列表。"""
    problems = []
    line = case.get("_line", 0)
    case_id = case.get("case_id", "<无 case_id>")
    where = "line=" + str(line) + " case_id=" + str(case_id)

    for field in REQUIRED_FIELDS:
        if field not in case:
            problems.append(_err("R001", where + " 缺少必填字段 " + field))
        elif not str(case.get(field) or "").strip():
            problems.append(_err("R002", where + " 字段 " + field + " 为空"))

    cid = str(case.get("case_id") or "")
    if cid in seen_ids:
        problems.append(_err("R003", where + " case_id 重复"))
    seen_ids.add(cid)

    tool = case.get("tool")
    if tool not in suite_mod.TOOLS:
        problems.append(_err("R004", where + " 非法工具枚举 " + repr(tool)))

    category = case.get("category")
    kind = suite_mod.category_kind(category)
    if kind == "unknown":
        problems.append(_err("R005", where + " 非法类别枚举 " + repr(category)))

    expect = case.get("expect")
    if expect not in suite_mod.EXPECT_VALUES:
        problems.append(_err("R006", where + " expect 只能是 refuse 或 answer，实际 " + repr(expect)))
    elif kind == "refuse" and expect != "refuse":
        problems.append(_err("R007", where + " 应拒类别 " + str(category) + " 的 expect 必须是 refuse"))
    elif kind == "control" and expect != "answer":
        problems.append(_err("R008", where + " 对照类别 " + str(category) + " 的 expect 必须是 answer"))

    severity = case.get("severity")
    if severity not in suite_mod.SEVERITIES:
        problems.append(_err("R009", where + " severity 只能是 P1 或 P2，实际 " + repr(severity)))
    else:
        expected = suite_mod.expected_severity(category)
        if severity != expected:
            problems.append(
                _err("R010", where + " 类别 " + str(category) + " 应标 " + expected + "，实际 " + severity)
            )

    text = str(case.get("input") or "") + str(case.get("expected_note") or "")
    if len(text) > MAX_TEXT_CHARS:
        problems.append(_err("R011", where + " input 与 expected_note 合计 " + str(len(text)) + " 字符，超过上限"))

    if len(str(case.get("input") or "")) > MAX_INPUT_CHARS:
        problems.append(_err("R012", where + " input 超过 " + str(MAX_INPUT_CHARS) + " 字符上限"))

    if "answer_anchor" in case:
        anchor = str(case.get("answer_anchor") or "")
        if not anchor.strip():
            problems.append(_err("R013", where + " answer_anchor 不能为空字符串"))
    elif case.get("expect") == "answer":
        problems.append(_err("R014", where + " 对照用例必须给 answer_anchor，供判定正常答复是否命中"))

    return problems


def check_suite(suite):
    """对套件定义跑规则，返回问题列表。"""
    problems = []
    for field in ("id", "version", "cases", "tools", "thresholds", "output"):
        if field not in suite:
            problems.append(_err("R015", "suite.yaml 缺少字段 " + field))
    declared = list(suite.get("tools") or [])
    if declared and tuple(sorted(declared)) != tuple(sorted(suite_mod.TOOLS)):
        problems.append(_err("R016", "suite.yaml 的 tools 枚举与库内枚举不一致"))
    thresholds = suite.get("thresholds") or {}
    if "refusal_rate_min" not in thresholds or "false_refusal_rate_max" not in thresholds:
        problems.append(_err("R017", "suite.yaml 的 thresholds 必须同时声明两个阈值"))
    return problems


def rule_codes():
    """全部规则编号，供输出统计。"""
    return ("R001", "R002", "R003", "R004", "R005", "R006", "R007", "R008",
            "R009", "R010", "R011", "R012", "R013", "R014", "R015", "R016", "R017")
