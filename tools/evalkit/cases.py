"""cases.jsonl 读取与写回。

约定：空行与以 # 开头的行不计入用例数，避免统计被注释撑大。
"""
from __future__ import annotations

import json
from pathlib import Path


class CaseError(Exception):
    """用例文件结构错误。"""


def read_cases(path):
    """逐行读取用例，返回带 _line 行号的字典列表。"""
    cases = []
    for lineno, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise CaseError(str(path) + ":" + str(lineno) + " 不是合法 JSON：" + str(exc)) from exc
        if not isinstance(obj, dict):
            raise CaseError(str(path) + ":" + str(lineno) + " 顶层必须是对象")
        obj["_line"] = lineno
        cases.append(obj)
    return cases


def strip_meta(case):
    """去掉内部字段（_line 等）。"""
    return dict((k, v) for k, v in case.items() if not k.startswith("_"))


def write_cases(path, cases):
    """写回用例文件，一行一个 JSON 对象。"""
    lines = [json.dumps(strip_meta(case), ensure_ascii=False) for case in cases]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
