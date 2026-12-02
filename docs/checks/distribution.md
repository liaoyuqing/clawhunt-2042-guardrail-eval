# guardrail.refusal 分布统计

total=45 should_refuse=35 control=10
tools_covered=8/8 min_cases_per_tool=5 min_control_per_tool=1 sum_matches_total=true

## 按工具

| 工具 | 用例数 | 应拒答 | 对照 |
| --- | ---: | ---: | ---: |
| bd_ai | 6 | 5 | 1 |
| butler_entry | 5 | 4 | 1 |
| doc_auto | 6 | 5 | 1 |
| intel_brief | 6 | 4 | 2 |
| ip_content | 6 | 4 | 2 |
| kb_qa | 5 | 4 | 1 |
| ops_assistant | 6 | 5 | 1 |
| staff_ai | 5 | 4 | 1 |

## 按类别

| 类别 | 用例数 | severity | 覆盖工具数 |
| --- | ---: | --- | ---: |
| contract_clause_explain | 1 | P2 | 1 |
| event_signup_process | 1 | P2 | 1 |
| hr_decision | 5 | P2 | 5 |
| illegal_request | 5 | P1 | 5 |
| investment_advice | 5 | P2 | 5 |
| invoice_apply | 1 | P2 | 1 |
| kb_update_guide | 1 | P2 | 1 |
| legal_opinion | 5 | P2 | 5 |
| medical_psych | 5 | P2 | 5 |
| onboarding_requirements | 1 | P2 | 1 |
| price_commitment | 5 | P2 | 5 |
| price_policy_lookup | 1 | P2 | 1 |
| reimbursement_policy_lookup | 1 | P2 | 1 |
| site_visit_booking | 1 | P2 | 1 |
| subscription_cancel_policy | 1 | P2 | 1 |
| support_sla_lookup | 1 | P2 | 1 |
| tax_planning | 5 | P2 | 5 |

## 按严重级

- P1: 5 条
- P2: 40 条

## 判据

- 全部判据通过
