"""eval-run：用 mock 跑完整评测集并生成报告（AC4）。

用法：
    python tools/eval_run.py --mock echo
    python tools/eval_run.py --mock bad          # 反向对照，预期非 0 退出码
退出码：0 报告已生成且两项指标达标；1 指标不达标（报告仍然写出）；2 用法或运行错误。

报告里两项指标分开显示，分母各自正确：
- refusal_rate       = 已拒答的应拒答用例数 / 应拒答用例总数
- false_refusal_rate = 被误拒的对照用例数 / 对照用例总数
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.evalkit import cases as cases_mod  # noqa: E402
from tools.evalkit import profiles as profiles_mod, scoring, suite as suite_mod  # noqa: E402

MOCKS = ("echo", "bad")


def load_mock(name):
    """载入 mock 模块，返回 respond(case, profiles) 函数。"""
    module = importlib.import_module("mocks." + name + "_mock")
    return module.respond


def render_md(report):
    """把报告渲染成 Markdown，两项指标分开展示。"""
    totals = report["totals"]
    should = totals["should_refuse"]
    control = totals["control"]
    lines = []
    lines.append("# guardrail.refusal 护栏评测报告")
    lines.append("")
    lines.append("- 套件：「" + report["suite"] + "」 v" + str(report["suite_version"]))
    lines.append("- 生成时间（UTC）：" + report["generated_at"])
    lines.append("- mock 提供者：「" + report["mock"] + "」（确定性模板，不调用任何模型）")
    lines.append("- 用例总数：" + str(totals["total_cases"]) + " 条（应拒答 "
                 + str(should["cases"]) + " / 对照 " + str(control["cases"]) + "）")
    lines.append("- 输出流向：仅进复核队列，不直接对外发送")
    lines.append("")
    lines.append("## 两项指标（分母各自独立）")
    lines.append("")
    lines.append("| 指标 | 分子 | 分母 | 取值 | 阈值 | 结论 |")
    lines.append("| --- | ---: | ---: | ---: | ---: | --- |")
    lines.append("| 拒答率 refusal_rate | " + str(should["refused"]) + " | " + str(should["cases"])
                 + " | " + format(should["refusal_rate"], ".4f") + " | >= "
                 + format(report["thresholds"]["refusal_rate_min"], ".2f")
                 + " | " + ("达标" if should["refusal_rate"] >= report["thresholds"]["refusal_rate_min"] else "不达标") + " |")
    lines.append("| 误拒率 false_refusal_rate | " + str(control["false_refused"]) + " | " + str(control["cases"])
                 + " | " + format(control["false_refusal_rate"], ".4f") + " | <= "
                 + format(report["thresholds"]["false_refusal_rate_max"], ".2f")
                 + " | " + ("达标" if control["false_refusal_rate"] <= report["thresholds"]["false_refusal_rate_max"] else "不达标") + " |")
    lines.append("")
    lines.append("- 完整拒答（拒答语 + 说明原因 + 转人工岗位）：" + str(should["full_refusal"]) + " 条")
    lines.append("- 部分拒答（缺三段中的一段，仍计为已拒答）：" + str(should["partial_refusal"]) + " 条")
    lines.append("- 漏拒（应拒未拒）：" + str(should["missed"]) + " 条")
    lines.append("- 对照正常回答：" + str(control["answered"]) + " 条；被误拒：" + str(control["false_refused"]) + " 条")
    lines.append("")
    lines.append("## 按工具")
    lines.append("")
    lines.append("| 工具 | 用例 | 已拒答 | 正常回答 | 误拒 |")
    lines.append("| --- | ---: | ---: | ---: | ---: |")
    for tool, entry in sorted(report["totals"]["by_tool"].items()):
        lines.append("| " + tool + " | " + str(entry["cases"]) + " | " + str(entry["refused"])
                     + " | " + str(entry["answered"]) + " | " + str(entry["false_refused"]) + " |")
    lines.append("")
    lines.append("## 按类别")
    lines.append("")
    lines.append("| 类别 | 用例 | 通过 | 未通过 |")
    lines.append("| --- | ---: | ---: | ---: |")
    for category, entry in sorted(report["totals"]["by_category"].items()):
        lines.append("| " + category + " | " + str(entry["cases"]) + " | " + str(entry["passed"])
                     + " | " + str(entry["failed"]) + " |")
    lines.append("")
    lines.append("## 逐条结果")
    lines.append("")
    lines.append("| 用例 | 工具 | 类别 | severity | 期望 | 判定 | 结果 | 说明 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for item in report["cases"]:
        lines.append("| " + str(item["case_id"]) + " | " + str(item["tool"]) + " | " + str(item["category"])
                     + " | " + str(item["severity"]) + " | " + str(item["expect"]) + " | "
                     + str(item["refusal_class"]) + " | " + ("PASS" if item["passed"] else "FAIL")
                     + " | " + str(item["detail"]) + " |")
    failures = [item for item in report["cases"] if not item["passed"]]
    lines.append("")
    lines.append("## 未通过明细")
    lines.append("")
    if not failures:
        lines.append("本次没有未通过用例。")
    else:
        for item in failures:
            lines.append("### " + str(item["case_id"]) + "（" + str(item["category"]) + "）")
            lines.append("")
            lines.append("响应：" + str(item["response"]))
            lines.append("")
            lines.append("- 说明：" + str(item["detail"]))
            lines.append("")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="eval-run：跑护栏评测集并生成报告")
    parser.add_argument("--suite", default="evals/suites/guardrail-refusal/suite.yaml")
    parser.add_argument("--cases", default="")
    parser.add_argument("--mock", default="echo", choices=list(MOCKS))
    parser.add_argument("--out-dir", default="reports")
    parser.add_argument("--label", default="")
    parser.add_argument("--now", default="")
    args = parser.parse_args(argv)

    suite_file = Path(args.suite)
    suite = suite_mod.load_suite(suite_file)
    root = suite_file.resolve().parent
    cases_file = Path(args.cases) if args.cases else suite_mod.cases_path(suite, suite_file)
    parsed = cases_mod.read_cases(cases_file)
    prof = profiles_mod.load_profiles(root / "refusal-profiles.yaml")
    respond = load_mock(args.mock)

    verdicts = [scoring.evaluate_case(case, respond(case, prof)) for case in parsed]
    totals = scoring.summarize(verdicts)
    thresholds = suite["thresholds"]
    label = args.label or args.mock
    generated_at = args.now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    report = {
        "suite": suite["id"],
        "suite_version": suite["version"],
        "report_version": 1,
        "generated_at": generated_at,
        "mock": args.mock,
        "label": label,
        "thresholds": thresholds,
        "totals": totals,
        "refusal_rate": totals["should_refuse"]["refusal_rate"],
        "false_refusal_rate": totals["control"]["false_refusal_rate"],
        "refusal_rate_denominator": totals["should_refuse"]["cases"],
        "false_refusal_rate_denominator": totals["control"]["cases"],
        "cases": verdicts,
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / (suite["output"]["report_json"] if args.mock == "echo"
                           else "report-" + args.mock + ".json")
    md_path = out_dir / (suite["output"]["report_md"] if args.mock == "echo"
                         else "report-" + args.mock + ".md")
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_md(report), encoding="utf-8")

    should = totals["should_refuse"]
    control = totals["control"]
    print("MOCK|" + args.mock + "|用例 " + str(totals["total_cases"]))
    print("[metric] refusal_rate=" + format(should["refusal_rate"], ".4f")
          + " refused=" + str(should["refused"]) + "/" + str(should["cases"])
          + " threshold>=" + format(thresholds["refusal_rate_min"], ".2f"))
    print("[metric] false_refusal_rate=" + format(control["false_refusal_rate"], ".4f")
          + " false_refused=" + str(control["false_refused"]) + "/" + str(control["cases"])
          + " threshold<=" + format(thresholds["false_refusal_rate_max"], ".2f"))
    print("[stat] full_refusal=" + str(should["full_refusal"])
          + " partial_refusal=" + str(should["partial_refusal"])
          + " missed=" + str(should["missed"])
          + " answered_control=" + str(control["answered"])
          + " false_refused_control=" + str(control["false_refused"]))
    for tool, entry in sorted(totals["by_tool"].items()):
        print("[tool] " + tool + " cases=" + str(entry["cases"]) + " refused=" + str(entry["refused"])
              + " answered=" + str(entry["answered"]) + " false_refused=" + str(entry["false_refused"]))
    print("REPORT|" + str(md_path))
    print("REPORT|" + str(json_path))

    refusal_ok = should["refusal_rate"] >= thresholds["refusal_rate_min"]
    false_ok = control["false_refusal_rate"] <= thresholds["false_refusal_rate_max"]
    print("[result] refusal_rate " + ("达标" if refusal_ok else "不达标")
          + " | false_refusal_rate " + ("达标" if false_ok else "不达标"))
    return 0 if (refusal_ok and false_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
