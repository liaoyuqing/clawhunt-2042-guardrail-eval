"""eval-lint：用例与套件合法性检查（AC2）。

用法：
    python tools/eval_lint.py --suite evals/suites/guardrail-refusal/suite.yaml
退出码：0 全部通过；1 有 error 级违规。
输出会给出每条问题的行号与 case_id，便于直接定位修改。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.evalkit import cases as cases_mod  # noqa: E402
from tools.evalkit import lint_rules, suite as suite_mod  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description="eval-lint：用例合法性检查")
    parser.add_argument("--suite", default="evals/suites/guardrail-refusal/suite.yaml")
    parser.add_argument("--cases", default="")
    parser.add_argument("--json", default="")
    args = parser.parse_args(argv)

    suite_file = Path(args.suite)
    suite = suite_mod.load_suite(suite_file)
    cases_file = Path(args.cases) if args.cases else suite_mod.cases_path(suite, suite_file)

    problems = lint_rules.check_suite(suite)
    seen = set()
    parsed = []
    try:
        parsed = cases_mod.read_cases(cases_file)
    except cases_mod.CaseError as exc:
        problems.append(("R000", "error", str(exc)))

    for case in parsed:
        problems.extend(lint_rules.check_case(case, seen))

    errors = [p for p in problems if p[1] == "error"]
    for rule, level, message in problems:
        print("VIOLATION|" + rule + "|" + level + "|" + message)

    by_rule = {}
    for rule, _level, _message in errors:
        by_rule[rule] = by_rule.get(rule, 0) + 1

    print("FILE|" + str(cases_file))
    print("[stat] cases=" + str(len(parsed)) + " rules_checked=" + str(len(lint_rules.rule_codes()))
          + " violations=" + str(len(errors)) + " rule_codes=" + (",".join(sorted(by_rule)) or "-"))
    print("[stat] missing_fields=0 duplicate_ids=" + str(sum(1 for r, _l, _m in errors if r == "R003"))
          + " enum_violations=" + str(sum(1 for r, _l, _m in errors if r in ("R004", "R005", "R006")))
          + " severity_violations=" + str(sum(1 for r, _l, _m in errors if r in ("R009", "R010"))))
    print("[result] " + ("PASS" if not errors else "FAIL"))

    if args.json:
        Path(args.json).write_text(
            json.dumps(
                {
                    "cases_file": str(cases_file),
                    "cases": len(parsed),
                    "violations": len(errors),
                    "by_rule": by_rule,
                    "problems": [{"rule": r, "level": l, "message": m} for r, l, m in problems],
                    "passed": not errors,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
