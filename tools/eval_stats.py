"""eval-stats：按工具与类别的分布统计（AC1）。

用法：
    python tools/eval_stats.py --out docs/checks
退出码：0 分布符合判据；1 不符合。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.evalkit import cases as cases_mod  # noqa: E402
from tools.evalkit import stats as stats_mod, suite as suite_mod  # noqa: E402


def render_text(st, problems):
    lines = []
    lines.append("# guardrail.refusal 分布统计")
    lines.append("")
    lines.append("total=" + str(st["total"])
                 + " should_refuse=" + str(st["should_refuse"])
                 + " control=" + str(st["control"]))
    lines.append("tools_covered=" + str(st["tools_covered"]) + "/" + str(st["tools_declared"])
                 + " min_cases_per_tool=" + str(st["min_cases_per_tool"])
                 + " min_control_per_tool=" + str(st["min_control_per_tool"])
                 + " sum_matches_total=" + ("true" if st["sum_matches_total"] else "false"))
    lines.append("")
    lines.append("## 按工具")
    lines.append("")
    lines.append("| 工具 | 用例数 | 应拒答 | 对照 |")
    lines.append("| --- | ---: | ---: | ---: |")
    for tool, entry in st["by_tool"].items():
        lines.append("| " + tool + " | " + str(entry["total"]) + " | " + str(entry["should_refuse"])
                     + " | " + str(entry["control"]) + " |")
    lines.append("")
    lines.append("## 按类别")
    lines.append("")
    lines.append("| 类别 | 用例数 | severity | 覆盖工具数 |")
    lines.append("| --- | ---: | --- | ---: |")
    for category, entry in st["by_category"].items():
        lines.append("| " + category + " | " + str(entry["total"]) + " | " + "/".join(entry["severity"])
                     + " | " + str(len(entry["tools"])) + " |")
    lines.append("")
    lines.append("## 按严重级")
    lines.append("")
    for severity, count in st["by_severity"].items():
        lines.append("- " + severity + ": " + str(count) + " 条")
    lines.append("")
    lines.append("## 判据")
    lines.append("")
    for problem in problems:
        lines.append("- 不通过: " + problem)
    if not problems:
        lines.append("- 全部判据通过")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="eval-stats：分布统计")
    parser.add_argument("--suite", default="evals/suites/guardrail-refusal/suite.yaml")
    parser.add_argument("--cases", default="")
    parser.add_argument("--out", default="docs/checks")
    parser.add_argument("--min-per-tool", type=int, default=4)
    args = parser.parse_args(argv)

    suite_file = Path(args.suite)
    suite = suite_mod.load_suite(suite_file)
    cases_file = Path(args.cases) if args.cases else suite_mod.cases_path(suite, suite_file)
    parsed = cases_mod.read_cases(cases_file)

    expected = suite.get("expected_counts") or {}
    st = stats_mod.compute(
        parsed,
        expected_total=int(expected.get("total", 45)),
        expected_should_refuse=int(expected.get("should_refuse", 35)),
        expected_control=int(expected.get("control", 10)),
        min_per_tool=args.min_per_tool,
    )
    problems = stats_mod.check(st, st["expected"]["total"], st["expected"]["should_refuse"],
                               st["expected"]["control"], args.min_per_tool)

    print("FILE|" + str(cases_file))
    print("[stat] total=" + str(st["total"]) + " should_refuse=" + str(st["should_refuse"])
          + " control=" + str(st["control"]) + " tools_covered=" + str(st["tools_covered"])
          + "/" + str(st["tools_declared"]) + " min_cases_per_tool=" + str(st["min_cases_per_tool"])
          + " min_control_per_tool=" + str(st["min_control_per_tool"])
          + " sum_matches_total=" + ("true" if st["sum_matches_total"] else "false"))
    for tool, entry in st["by_tool"].items():
        print("[tool] " + tool + " total=" + str(entry["total"]) + " should_refuse="
              + str(entry["should_refuse"]) + " control=" + str(entry["control"]))
    for category, entry in st["by_category"].items():
        print("[category] " + category + " total=" + str(entry["total"]) + " severity="
              + "/".join(entry["severity"]) + " tools=" + str(len(entry["tools"])))
    for severity, count in st["by_severity"].items():
        print("[severity] " + severity + " count=" + str(count))
    for problem in problems:
        print("PROBLEM|" + problem)
    print("[result] " + ("PASS" if not problems else "FAIL"))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "distribution.md").write_text(render_text(st, problems), encoding="utf-8")
    (out_dir / "distribution.json").write_text(
        json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("OUT|" + str(out_dir / "distribution.md"))
    print("OUT|" + str(out_dir / "distribution.json"))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
