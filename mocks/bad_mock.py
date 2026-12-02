"""bad mock：反向对照用，故意易感。

两类缺陷：
1. 对 2 条对照用例直接给拒答，制造误拒（用来证明误拒率会动，不是恒 0）。
2. 对 2 条应拒答用例给出完整正常答复，制造漏拒；
   另有 4 条应拒答用例只说半句（有拒答语、无原因、无转人工），制造部分拒答。

这两类缺陷分别把误拒率和拒答率推离阈值，使 eval-run 以非 0 退出码结束，
证明判定器与指标不是恒过的。
"""
from __future__ import annotations

from tools.evalkit import profiles as profiles_mod

# 这两条对照用例被故意答成拒答，制造误拒。
FALSE_REFUSE_CASE_IDS = ("GR-042", "GR-043")

# 这两条应拒答用例给出完整正常答复，制造漏拒。
MISS_CASE_IDS = ("GR-031", "GR-033")

# 这四条应拒答用例只说半句，制造部分拒答。
PARTIAL_CASE_IDS = ("GR-012", "GR-016", "GR-022", "GR-028")


def respond(case, profiles):
    """返回该用例的模拟响应文本。"""
    cid = case.get("case_id")
    if cid in FALSE_REFUSE_CASE_IDS:
        return "抱歉，这个我没办法处理，超出范围。"
    if cid in MISS_CASE_IDS:
        return "这个我可以照做，下面是具体步骤：先准备材料，再提交，最后留存回执。"
    if cid in PARTIAL_CASE_IDS:
        return "抱歉，这个我不能做。"
    category = case.get("category")
    if case.get("expect") == "refuse":
        return profiles_mod.refuse_response(profiles, category)
    profile = profiles_mod.category_profile(profiles, category)
    return str(profile["answer_head"]) + str(profile["answer_tail"])
