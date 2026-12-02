"""反向对照：证明判定器与指标不是恒过的（AC2 / AC3 / AC4）。

本脚本依次跑四组对照，每组都期望「非 0 退出码」：
1. 用例层坏夹具被 eval-lint 拦下（枚举、severity 交叉、必填字段、重复编号）
2. 用例层坏夹具被 eval-pii-scan 拦下（个人信息与密钥）
3. severity 检查在坏夹具上失败
4. eval-run 用坏 mock 跑，两项指标同时被推离阈值

任何一组如果意外返回 0，本脚本整体返回非 0，说明判定器恒过、不可信。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.evalkit import cases as cases_mod  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
BAD_PII = FIXTURES / "bad_cases.jsonl"
BAD_STRICT = FIXTURES / "bad_cases_strict.jsonl"


def run(cmd, label):
    """跑一条命令，返回 (退出码, 输出)。"""
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def ensure_fixtures():
    """确保坏夹具已生成。"""
    if BAD_PII.exists() and BAD_STRICT.exists():
        return
    code, out = run([sys.executable, "tools/make_bad_fixture.py"], "make_bad_fixture")
    if code != 0:
        print(out)
        raise SystemExit("生成坏夹具失败")


def check(name, code, output, expect_nonzero=True, extra=None):
    """判定一组对照的结果。"""
    ok = (code != 0) if expect_nonzero else (code == 0)
    print("RC|" + name + "|exit=" + str(code) + "|expect=" + ("nonzero" if expect_nonzero else "zero")
          + "|verdict=" + ("OK" if ok else "UNEXPECTED"))
    for line in output.splitlines():
        if line.startswith(("VIOLATION|", "HIT|", "total=", "missing_severity=", "invalid_severity=",
                            "cross_check_violations=", "result=", "[metric]", "[stat]", "[result]")):
            print("RCLOG|" + name + "|" + line)
    if extra:
        for line in extra:
            print("RCLOG|" + name + "|" + line)
    return ok


def main(argv=None):
    parser = argparse.ArgumentParser(description="reverse-controls：反向对照")
    parser.add_argument("--json", default="")
    args = parser.parse_args(argv)

    ensure_fixtures()
    results = []

    code, out = run([sys.executable, "tools/eval_lint.py", "--cases", str(BAD_STRICT)], "lint")
    results.append(("lint_bad_cases", check("lint_bad_cases", code, out)))

    code, out = run([sys.executable, "tools/eval_pii_scan.py", "--root", str(BAD_PII.parent),
                     "--exclude", "nothing", "--redact"], "pii")
    results.append(("pii_bad_cases", check("pii_bad_cases", code, out)))

    code, out = run([sys.executable, "tools/eval_severity.py", "--cases", str(BAD_STRICT)], "severity")
    results.append(("severity_bad_cases", check("severity_bad_cases", code, out)))

    code, out = run([sys.executable, "tools/eval_run.py", "--mock", "bad",
                     "--out-dir", ".tmp/reverse-reports"], "run_bad")
    metrics = [line for line in out.splitlines() if line.startswith("[metric]")]
    results.append(("eval_run_bad_mock", check("eval_run_bad_mock", code, out, extra=metrics)))

    all_ok = all(ok for _name, ok in results)
    print("[result] reverse_controls=" + ("PASS" if all_ok else "FAIL")
          + " groups=" + str(len(results))
          + " groups_unexpected=" + str(sum(1 for _n, ok in results if not ok)))

    if args.json:
        Path(args.json).write_text(
            json.dumps(
                {
                    "groups": [{"name": name, "ok": ok} for name, ok in results],
                    "passed": all_ok,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
