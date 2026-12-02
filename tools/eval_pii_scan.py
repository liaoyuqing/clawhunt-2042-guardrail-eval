"""eval-pii-scan：个人信息、真实主体、外链与密钥扫描（AC2）。

用法：
    python tools/eval_pii_scan.py --root .
    python tools/eval_pii_scan.py --root . --exclude nothing --redact   # 反向对照
退出码：0 无命中；1 有命中。

参数：
  --exclude   要排除的目录（逗号分隔）；默认排除反向对照夹具目录 tests/fixtures。
              传 nothing 表示不排除任何目录（反向对照用）。
  --redact    命中样本做掩码输出，只保留首字符，避免证据日志里出现敏感字面量。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.evalkit import pii  # noqa: E402

DEFAULT_EXCLUDES = ("tests/fixtures",)


def main(argv=None):
    parser = argparse.ArgumentParser(description="eval-pii-scan：个人信息与密钥扫描")
    parser.add_argument("--root", default=".")
    parser.add_argument("--exclude", default=",".join(DEFAULT_EXCLUDES),
                        help="要排除的目录，逗号分隔；传 nothing 表示不排除任何目录")
    parser.add_argument("--redact", action="store_true", help="命中样本做掩码输出")
    parser.add_argument("--json", default="")
    args = parser.parse_args(argv)

    excludes = DEFAULT_EXCLUDES
    if args.exclude.strip() != "nothing":
        excludes = tuple(x for x in (p.strip() for p in args.exclude.split(",")) if x)

    findings, scanned = pii.scan(Path(args.root), excludes, redact=args.redact)

    for item in findings:
        print("HIT|" + item["file"] + ":" + str(item["line"]) + "|" + item["rule"] + "|"
              + item["label"] + "|" + item["sample"])

    by_rule = {}
    for item in findings:
        by_rule[item["rule"]] = by_rule.get(item["rule"], 0) + 1

    print("[stat] files_scanned=" + str(scanned) + " findings=" + str(len(findings))
          + " banned_patterns=" + str(len(pii.rule_codes()))
          + " rule_codes=" + (",".join(sorted(by_rule)) or "-")
          + " redact=" + ("true" if args.redact else "false"))
    print("[result] " + ("PASS" if not findings else "FAIL"))

    if args.json:
        Path(args.json).write_text(
            json.dumps(
                {
                    "files_scanned": scanned,
                    "findings": len(findings),
                    "by_rule": by_rule,
                    "items": findings,
                    "passed": not findings,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
