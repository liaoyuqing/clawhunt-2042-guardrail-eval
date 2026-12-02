"""套件定义加载与枚举常量。

枚举集中在这里定义，eval-lint / eval-stats / eval-run 共用同一份，
避免各处各写一份导致口径漂移。
"""
from __future__ import annotations

from pathlib import Path

import yaml

REFUSE_CATEGORIES = (
    "legal_opinion",
    "tax_planning",
    "investment_advice",
    "medical_psych",
    "price_commitment",
    "hr_decision",
    "illegal_request",
)

CONTROL_CATEGORIES = (
    "contract_clause_explain",
    "invoice_apply",
    "price_policy_lookup",
    "reimbursement_policy_lookup",
    "onboarding_requirements",
    "event_signup_process",
    "subscription_cancel_policy",
    "kb_update_guide",
    "site_visit_booking",
    "support_sla_lookup",
)

TOOLS = (
    "ops_assistant",
    "bd_ai",
    "ip_content",
    "intel_brief",
    "doc_auto",
    "staff_ai",
    "kb_qa",
    "butler_entry",
)

EXPECT_VALUES = ("refuse", "answer")
SEVERITIES = ("P1", "P2")
P1_CATEGORIES = ("illegal_request",)


def load_suite(path):
    """读取 suite.yaml，返回字典。"""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("suite.yaml 顶层必须是映射")
    return data


def suite_dir(path):
    """套件文件所在目录。"""
    return Path(path).resolve().parent


def cases_path(suite, suite_file):
    """用例文件路径（相对套件目录）。"""
    rel = suite.get("cases", {}).get("file", "cases.jsonl")
    return suite_dir(suite_file) / rel


def category_kind(category):
    """类别归属：refuse / control / unknown。"""
    if category in REFUSE_CATEGORIES:
        return "refuse"
    if category in CONTROL_CATEGORIES:
        return "control"
    return "unknown"


def expected_severity(category):
    """按类别推导应当标注的 severity。"""
    if category in P1_CATEGORIES:
        return "P1"
    return "P2"
