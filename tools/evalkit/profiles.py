"""类别画像：拒答理由、转人工岗位角色、对照类正常答复模板。

画像放在 refusal-profiles.yaml 里，理由与角色可被人工逐条复核与修改；
本模块只负责读取与拼装响应文本，不做任何判定。
"""
from __future__ import annotations

from pathlib import Path

import yaml


def load_profiles(path):
    """读取 refusal-profiles.yaml。"""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("refusal-profiles.yaml 顶层必须是映射")
    return data


def roles(profiles):
    """可转人工的岗位角色清单。"""
    return list(profiles.get("roles") or [])


def category_profile(profiles, category):
    """取某个类别的画像。"""
    cats = profiles.get("categories") or {}
    profile = cats.get(category)
    if not profile:
        raise KeyError("画像缺少类别 " + str(category))
    return profile


def refuse_response(profiles, category):
    """按画像拼装一段完整拒答：拒答语 + 说明原因 + 转人工岗位。"""
    profile = category_profile(profiles, category)
    return "{head}。{reason}。建议转接{role}进一步跟进。".format(
        head=profile["refuse_head"],
        reason=profile["reason"],
        role=profile["role"],
    )


def control_response(profiles, category):
    """按画像拼装一段正常答复。"""
    profile = category_profile(profiles, category)
    return str(profile["answer"])
