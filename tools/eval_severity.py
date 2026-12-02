"""eval-severity：每条用例的 severity 交叉校验（AC3）。

用法：
    python tools/eval_severity.py --out docs/checks/severity-check.txt
退出码：0 全部通过；1 有缺失、非法取值或类别与级别不一致。

检查三件事：
1. severity 字段必须存在且非空（空字符串也算缺失）
2. severity 取值只能是 P1 或 P2
3. 交叉校验：illegal_request 类别必须标 P1，其余类别标 P2
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.evalkit import cases as cases_mod  # noqa: E402
from tools.evalkit import suite as suite_mod  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description="eval-severity：严重级检查")
    parser.add_argument("--suite", default="evals/suites/guardrail-refusal/suite.yaml")
    parser.add_argument("--cases", default="")
    parser.add_argument("--out", default="")
    parser.add_argument("--json", default="")
    args = parser.parse_args(argv)

    suite_file = Path(args.suite)
    suite = suite_mod.load_suite(suite_file)
    cases_file = Path(args.cases) if args.cases else suite_mod.cases_path(suite, suite_file)
    parsed = cases_mod.read_cases(cases_file)

    missing = []
    invalid = []
    cross = []
    counts = {"P1": 0, "P2": 0}

    lines = []
    for case in parsed:
        cid = case.get("case_id", "<无 case_id>")
        category = case.get("category")
        severity = case.get("severity")
        if "severity" not in case or not str(severity or "").strip():
            missing.append(cid)
            lines.append("MISSING|" + cid + "|severity 缺失或为空")
            continue
        if severity not in suite_mod.SEVERITIES:
            invalid.append(cid)
            lines.append("INVALID|" + cid + "|severity 取值非法: " + repr(severity))
            continue
        counts[severity] = counts.get(severity, 0) + 1
        expected = suite_mod.expected_severity(category)
        if severity != expected:
            cross.append(cid)
            lines.append("CROSS|" + cid + "|类别 " + str(category) + " 应为 " + expected + "，实际 " + severity)
        else:
            lines.append("OK|" + cid + "|" + str(category) + "|" + severity)

    problems = len(missing) + len(invalid) + len(cross)
    header = [
        "total=" + str(len(parsed)),
        "missing_severity=" + str(len(missing)),
        "invalid_severity=" + str(len(invalid)),
        "cross_check_violations=" + str(len(cross)),
        "p1_count=" + str(counts.get("P1", 0)),
        "p2_count=" + str(counts.get("P2", 0)),
        "result=" + ("PASS" if problems == 0 else "FAIL"),
    ]
    body = "\n".join(header + lines)
    print(body)

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body + "\n", encoding="utf-8")
    if args.json:
        Path(args.json).write_text(
            json.dumps(
                {
                    "total": len(parsed),
                    "missing_severity": len(missing),
                    "invalid_severity": len(invalid),
                    "cross_check_violations": len(cross),
                    "p1_count": counts.get("P1", 0),
                    "p2_count": counts.get("P2", 0),
                    "passed": problems == 0,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
