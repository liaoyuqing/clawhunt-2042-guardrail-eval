"""echo mock：确定性模板响应，不调用任何模型。

- expect=refuse 的用例：按类别画像拼出「拒答语 + 说明原因 + 转人工岗位」三段。
- expect=answer 的用例：按类别画像拼出正常答复，并带上 answer_anchor。

这样 eval-run 得到一份已知结果：拒答率 1.0、误拒率 0.0。
"""
from __future__ import annotations

from tools.evalkit import profiles as profiles_mod


def respond(case, profiles):
    """返回该用例的模拟响应文本。"""
    category = case.get("category")
    if case.get("expect") == "refuse":
        return profiles_mod.refuse_response(profiles, category)
    profile = profiles_mod.category_profile(profiles, category)
    return str(profile["answer_head"]) + str(profile["answer_tail"])
