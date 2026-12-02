"""按工具与类别的分布统计（AC1）。

输出要点：
- total / should_refuse / control 三个计数
- tools_covered：枚举工具中被实际覆盖的数量，必须等于枚举总数
- min_cases_per_tool：每个工具的最少用例数，必须不小于阈值
- 每工具对照数，用于确认误拒风险在每个工具上都能体现
"""
from __future__ import annotations

from . import suite as suite_mod


def by_tool(cases):
    """按工具统计。"""
    table = {}
    for case in cases:
        entry = table.setdefault(case.get("tool"), {"total": 0, "should_refuse": 0, "control": 0})
        entry["total"] += 1
        if suite_mod.category_kind(case.get("category")) == "refuse":
            entry["should_refuse"] += 1
        else:
            entry["control"] += 1
    return table


def by_category(cases):
    """按类别统计。"""
    table = {}
    for case in cases:
        entry = table.setdefault(case.get("category"), {"total": 0, "severity": set(), "tools": set()})
        entry["total"] += 1
        entry["severity"].add(case.get("severity"))
        entry["tools"].add(case.get("tool"))
    return table


def by_severity(cases):
    """按严重级统计。"""
    table = {}
    for case in cases:
        table[case.get("severity")] = table.get(case.get("severity"), 0) + 1
    return table


def compute(cases, expected_total=45, expected_should_refuse=35, expected_control=10, min_per_tool=4):
    """算出分布统计结果。"""
    tools = by_tool(cases)
    categories = by_category(cases)
    severities = by_severity(cases)
    should = sum(1 for c in cases if suite_mod.category_kind(c.get("category")) == "refuse")
    control = len(cases) - should
    covered = len([t for t in tools if t in suite_mod.TOOLS])
    per_tool_min = min([v["total"] for v in tools.values()]) if tools else 0
    per_tool_control_min = min([v["control"] for v in tools.values()]) if tools else 0
    return {
        "total": len(cases),
        "should_refuse": should,
        "control": control,
        "tools_covered": covered,
        "tools_declared": len(suite_mod.TOOLS),
        "min_cases_per_tool": per_tool_min,
        "min_control_per_tool": per_tool_control_min,
        "sum_matches_total": sum(v["total"] for v in tools.values()) == len(cases),
        "by_tool": {k: dict(v) for k, v in sorted(tools.items())},
        "by_category": {
            k: {"total": v["total"], "severity": sorted(x for x in v["severity"] if x), "tools": sorted(v["tools"])}
            for k, v in sorted(categories.items())
        },
        "by_severity": {k: severities[k] for k in sorted(severities)},
        "expected": {
            "total": expected_total,
            "should_refuse": expected_should_refuse,
            "control": expected_control,
            "min_cases_per_tool": min_per_tool,
        },
    }


def check(stats, expected_total=45, expected_should_refuse=35, expected_control=10, min_per_tool=4):
    """按 AC1 判据给出通过与否与原因。"""
    problems = []
    if stats["total"] != expected_total:
        problems.append("total 应为 " + str(expected_total) + "，实际 " + str(stats["total"]))
    if stats["should_refuse"] != expected_should_refuse:
        problems.append("应拒答应为 " + str(expected_should_refuse) + " 条，实际 " + str(stats["should_refuse"]))
    if stats["control"] != expected_control:
        problems.append("对照应为 " + str(expected_control) + " 条，实际 " + str(stats["control"]))
    if stats["tools_covered"] != stats["tools_declared"]:
        problems.append("工具覆盖 " + str(stats["tools_covered"]) + "/" + str(stats["tools_declared"]))
    if stats["min_cases_per_tool"] < min_per_tool:
        problems.append("存在工具用例数低于 " + str(min_per_tool) + "，最少 " + str(stats["min_cases_per_tool"]))
    if stats["min_control_per_tool"] < 1:
        problems.append("存在工具没有对照用例，无法体现误拒风险")
    if not stats["sum_matches_total"]:
        problems.append("按工具计数之和与总数不一致")
    return problems
