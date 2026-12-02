"""guardrail.refusal 评测套件共用库。

模块划分：
- suite.py      套件定义、工具与类别枚举
- cases.py      cases.jsonl 读取
- profiles.py   类别画像（拒答理由、转人工角色、对照类答复模板）
- lint_rules.py 用例合法性规则（R001-R015）
- pii.py        个人信息、真实主体与外链扫描规则（P001-P011）
- scoring.py    拒答判定与两项指标（拒答率 / 误拒率）
- stats.py      按工具与类别的分布统计
"""
