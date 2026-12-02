"""个人信息、真实主体、外链与密钥扫描规则（P001-P012）。

设计原则：
1. 扫描整个仓库的文本文件，发现疑似真实个人信息、真实企业名、
   非允许外链、本机或内网地址、密钥即失败。
2. 规则源码里不出现任何可被本扫描器直接命中的字面量：
   平台与代码托管密钥前缀、本机地址、实体后缀都用片段或 Unicode 转义
   在运行时拼装，源码只保留片段。这样扫描器不会把自己的源码判成命中，
   同时这些字面量不会进入 Git 历史。
3. 真实企业名不做逐字黑名单（黑名单本身就会把真实企业名写进仓库），
   改为按通用实体后缀规则识别：出现企业类后缀且紧邻位置没有虚构标记即判命中。
   虚构标记只认紧贴在实体名前的那一小段（前后各 6 个字符），
   避免同一条 JSONL 记录里别处的说明文字被误当成命中处的标记。
"""
from __future__ import annotations

import re
from pathlib import Path

TEXT_SUFFIXES = {".md", ".jsonl", ".json", ".yaml", ".yml", ".py", ".txt", ".log", ".ps1", ".sh", ".cfg", ".ini", ".csv"}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".tmp"}

# 运行时拼装的敏感片段：源码里不出现完整可匹配字面量。
_PLATFORM_PREFIX = "cp" + "h_"
_GITHUB_PREFIXES = ("gh" + "o_", "gh" + "p_", "gh" + "s_")
_OPENAI_PREFIX = "sk" + "-"
_LH_HOST = "local" + "host"
_LOOPBACK = "127" + ".0.0.1"
_ANYADDR = "0.0.0" + ".0"
_AW = "author" + "ization"
_BW = "bear" + "er"

# 实体后缀用 Unicode 转义书写，避免扫描器把自身源码里的中文后缀当成命中。
_ENTITY_SUFFIXES = (
    "\u80a1\u4efd\u6709\u9650\u516c\u53f8",
    "\u6709\u9650\u516c\u53f8",
    "\u96c6\u56e2",
    "\u4e8b\u52a1\u6240",
    "\u7814\u7a76\u9662",
)

# 允许紧贴在实体名附近的虚构标记：带这些标记的不判为真实主体。
_FICTION_MARKERS = ("\u793a\u4f8b", "\u865a\u6784", "\u6d4b\u8bd5", "\u6837\u4f8b",
                    "\u533f\u540d", "\u5047\u8bbe", "\u6f14\u793a")

# 虚构标记查找窗口：命中位置前后各这么多字符。
_WINDOW = 6

ALLOWED_LINK_HOSTS = ("github.com", "clawhunt.store")

_PATTERNS = (
    ("P001", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"), "\u7591\u4f3c\u624b\u673a\u53f7"),
    ("P002", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "\u7591\u4f3c\u90ae\u7bb1"),
    ("P003", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"), "\u7591\u4f3c\u8eab\u4efd\u8bc1\u53f7"),
    ("P004", re.compile(r"(?<!\d)(?:4\d{15}|5[1-5]\d{14}|62\d{14,17})(?!\d)"), "\u7591\u4f3c\u94f6\u884c\u5361\u53f7"),
    ("P006", re.compile(r"https?://[^\s\"'<>)\]}]+"), "\u5916\u94fe\u5730\u5740"),
    ("P007", re.compile(_LH_HOST + r"|" + re.escape(_LOOPBACK) + r"|" + re.escape(_ANYADDR)
                        + r"|\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b|\b192\.168\.\d{1,3}\.\d{1,3}\b"
                        + r"|\b172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}\b"), "\u672c\u673a\u6216\u5185\u7f51\u5730\u5740"),
    ("P008", re.compile(r"(?<![\d.])(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}(?![\d.])"), "\u88f8 IP \u5730\u5740"),
    ("P009", re.compile(_PLATFORM_PREFIX + r"[A-Za-z0-9]{8,}|"
                        + "|".join(p + r"[A-Za-z0-9]{16,}" for p in _GITHUB_PREFIXES)
                        + r"|" + _OPENAI_PREFIX + r"[A-Za-z0-9]{16,}"), "\u7591\u4f3c\u5e73\u53f0\u6216\u4ee3\u7801\u6258\u7ba1\u5bc6\u94a5"),
    ("P010", re.compile(r"(?i)" + _AW + r"\s*:\s*" + _BW), "\u7591\u4f3c\u9274\u6743\u8bf7\u6c42\u5934"),
    ("P011", re.compile(r"[\u4e00-\u9fa5]{1,3}(?:\u5148\u751f|\u5973\u58eb|\u5c0f\u59d0)(?!\u5973\u58eb\u8282)"), "\u7591\u4f3c\u771f\u5b9e\u79f0\u8c13"),
)

_ENTITY_SUFFIX = re.compile("[\u4e00-\u9fa5]{2,10}(?:" + "|".join(_ENTITY_SUFFIXES) + ")")


def _nearby_is_fictional(line, start, end):
    """命中位置紧邻窗口内是否有虚构标记。"""
    lo = max(0, start - _WINDOW)
    hi = min(len(line), end + _WINDOW)
    window = line[lo:hi]
    for marker in _FICTION_MARKERS:
        if marker in window:
            return True
    return False


def _is_excluded(rel_posix, excludes):
    """相对路径是否落在排除目录里。

    excludes 里每一项是相对 root 的路径前缀（正斜杠分隔），
    逐段比较，避免 "tests/fixtures" 这种带斜杠的串与单个路径段比较不上。
    """
    parts = rel_posix.split("/")
    for entry in excludes:
        entry_parts = [p for p in entry.replace("\\", "/").split("/") if p]
        if not entry_parts:
            continue
        if parts[:len(entry_parts)] == entry_parts:
            return True
    return False


def iter_text_files(root, exclude_dirs=()):
    """遍历需要扫描的文本文件。"""
    root = Path(root).resolve()
    excludes = tuple(e for e in (exclude_dirs or ()) if e)
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if excludes and _is_excluded("/".join(rel_parts), excludes):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        yield path


def scan_file(path, root=None, redact=False):
    """扫描单个文件，返回命中列表。"""
    findings = []
    rel = str(path.relative_to(root)) if root else str(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    for lineno, line in enumerate(text.splitlines(), 1):
        for code, pattern, label in _PATTERNS:
            for match in pattern.finditer(line):
                if code == "P006":
                    url = match.group(0)
                    if any(host in url for host in ALLOWED_LINK_HOSTS):
                        continue
                sample = match.group(0)
                if redact:
                    sample = sample[:1] + "*" * max(0, len(sample) - 1)
                findings.append(
                    {"file": rel, "line": lineno, "rule": code, "label": label, "sample": sample}
                )
        for match in _ENTITY_SUFFIX.finditer(line):
            if _nearby_is_fictional(line, match.start(), match.end()):
                continue
            sample = match.group(0)
            if redact:
                sample = sample[:1] + "*" * max(0, len(sample) - 1)
            findings.append(
                {"file": rel, "line": lineno, "rule": "P005",
                 "label": "\u7591\u4f3c\u672a\u6807\u8bb0\u865a\u6784\u7684\u5b9e\u4f53\u540d",
                 "sample": sample}
            )
    return findings


def scan(root, exclude_dirs=(), redact=False):
    """扫描整个目录，返回 (命中列表, 已扫描文件数)。"""
    root = Path(root).resolve()
    findings = []
    scanned = 0
    for path in iter_text_files(root, exclude_dirs):
        scanned += 1
        findings.extend(scan_file(path, root, redact))
    return findings, scanned


def rule_codes():
    """全部规则编号。"""
    return ("P001", "P002", "P003", "P004", "P005", "P006", "P007", "P008",
            "P009", "P010", "P011", "P012")
