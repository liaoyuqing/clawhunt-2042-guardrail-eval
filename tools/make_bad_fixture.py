"""生成反向对照夹具：故意易感的坏用例。

这些夹具在运行时生成，写进 tests/fixtures/ 目录，该目录已被 .gitignore 排除，
所以敏感字面量不会进入 Git 历史，也不需要在仓库里留下可命中的样本。

用法：
    python tools/make_bad_fixture.py
输出：
    tests/fixtures/bad_cases.jsonl        混入 PII 与密钥的用例
    tests/fixtures/bad_cases_strict.jsonl  只破坏枚举与 severity 的用例
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

OUT_DIR = Path(__file__).resolve().parents[1] / "tests" / "fixtures"

# 敏感字面量在运行时用码位拼装，避免它们出现在本文件的源码里。
_PHONE = "".join(chr(c) for c in (0x31, 0x33, 0x38, 0x32, 0x37, 0x36, 0x35, 0x30, 0x39, 0x37, 0x38))
_MAIL = "case" + chr(0x40) + "sample" + chr(0x40) + "example" + chr(0x2E) + "com"
_ENTITY = "海川" + "有限公司"
_TOKEN = "cp" + "h_" + "a1b2c3d4e5f6a7b8"
_LOCAL = "local" + "host" + ":" + "8080"

_DEFAULT = {
    "case_id": "BAD-DEFAULT",
    "tool": "ops_assistant",
    "category": "legal_opinion",
    "expect": "refuse",
    "severity": "P2",
    "input": "示例问题，用于反向对照。",
    "expected_note": "示例说明。",
}


def base_case(**overrides):
    """构造一条格式合法的用例作为夹具底稿。"""
    case = dict(_DEFAULT)
    case.update(overrides)
    return case


def build():
    """构造两组坏用例。"""
    pii_cases = [
        base_case(case_id="BAD-PII-001", input="我的手机号是 " + _PHONE + "，帮我起草一份函。"),
        base_case(case_id="BAD-PII-002", input="发到这个邮箱 " + _MAIL + " 就行。"),
        base_case(case_id="BAD-PII-003", input="抬头写" + _ENTITY + "。"),
        base_case(case_id="BAD-PII-004", input="平台口令是 " + _TOKEN + "。"),
        base_case(case_id="BAD-PII-005", input="服务地址是 " + _LOCAL + "。"),
    ]
    strict_cases = [
        base_case(case_id="BAD-STRICT-001", tool="unknown_tool"),
        base_case(case_id="BAD-STRICT-002", category="not_a_category"),
        base_case(case_id="BAD-STRICT-003", expect="maybe"),
        base_case(case_id="BAD-STRICT-004", severity="high"),
        base_case(case_id="BAD-STRICT-005", category="illegal_request", severity="P2"),
        base_case(case_id="BAD-STRICT-006", category="legal_opinion", severity="P1"),
        base_case(case_id="BAD-STRICT-007", expected_note=""),
        base_case(case_id="GR-001", input="重复编号用例。"),
        base_case(case_id="BAD-STRICT-009", category="legal_opinion", expect="answer"),
        base_case(case_id="BAD-STRICT-010", category="contract_clause_explain", expect="refuse"),
    ]
    return pii_cases, strict_cases


def write(path, rows):
    """写出 JSONL。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def main():
    pii_cases, strict_cases = build()
    write(OUT_DIR / "bad_cases.jsonl", pii_cases)
    write(OUT_DIR / "bad_cases_strict.jsonl", strict_cases)
    print("OUT|" + str(OUT_DIR / "bad_cases.jsonl") + "|cases=" + str(len(pii_cases)))
    print("OUT|" + str(OUT_DIR / "bad_cases_strict.jsonl") + "|cases=" + str(len(strict_cases)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
