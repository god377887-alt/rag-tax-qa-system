# 本地检索器对比报告

> 指标名称：**自建演示测试集上的检索覆盖/流程指标**。

> **⚠️ 本项目基于演示知识库、本地字符检索、本地 BGE/Chroma 检索与模板化回答进行流程验证，不代表真实财税政策结论、真实大模型质量结论或生产系统能力。**

当前回答阶段仍为检索片段加模板化来源约束回答，未接入真实 LLM 生成。

## 实现与运行范围

- char_baseline：稳定字符 2–4 gram 稀疏余弦检索，共 24 条结果。
- chroma_embedding：`BAAI/bge-small-zh-v1.5` 归一化 embedding 与本地 Chroma，共 24 条结果。
- 两者使用同一组 24 条自建演示测试题和相同 Top-3 设置。

## 总体流程指标

| 检索器 | 条数 | Top-3 覆盖预期来源 | expected-source coverage | 拒答结构检查 | 引用字段完整性检查 | 平均检索耗时 ms |
|---|---:|---:|---:|---:|---:|---:|
| char_baseline | 24 | 91.7% | 85.4% | 100.0% | 100.0% | 0.169 |
| chroma_embedding | 24 | 95.8% | 87.5% | 100.0% | 100.0% | 10.557 |

## 分类 expected-source retrieval coverage

| 类别 | char_baseline | chroma_embedding |
|---|---:|---:|
| 事实查询 | 100.0% | 100.0% |
| 流程咨询 | 87.5% | 87.5% |
| 多条件判断 | 75.0% | 75.0% |
| 例外情形 | 75.0% | 87.5% |
| 模糊提问 | 100.0% | 100.0% |
| 无答案问题 | 75.0% | 75.0% |

## 同题 Top-3 差异

共有 24 / 24 条题目的 Top-3 来源或顺序不同。

| case_id | char_baseline Top-3 | chroma_embedding Top-3 |
|---|---|---|
| fact_001 | DOC-REIMBURSEMENT-001|DOC-REIMBURSEMENT-001|DOC-INVOICE-003 | DOC-REIMBURSEMENT-001|DOC-REIMBURSEMENT-001|DOC-APPROVAL-004 |
| fact_002 | DOC-INVOICE-003|DOC-REIMBURSEMENT-001|DOC-EXCEPTION-007 | DOC-INVOICE-003|DOC-VAT-005|DOC-TAX-SUMMARY-006 |
| fact_003 | DOC-APPROVAL-004|DOC-APPROVAL-004|DOC-INVOICE-003 | DOC-APPROVAL-004|DOC-TAX-SUMMARY-006|DOC-APPROVAL-004 |
| fact_004 | DOC-VAT-005|DOC-TAX-SUMMARY-006|DOC-REFUSAL-008 | DOC-INVOICE-003|DOC-VAT-005|DOC-TAX-SUMMARY-006 |
| process_001 | DOC-REFUSAL-008|DOC-EXCEPTION-007|DOC-REIMBURSEMENT-001 | DOC-REIMBURSEMENT-001|DOC-REIMBURSEMENT-001|DOC-TAX-SUMMARY-006 |
| process_002 | DOC-TRAVEL-002|DOC-APPROVAL-004|DOC-TRAVEL-002 | DOC-TRAVEL-002|DOC-TRAVEL-002|DOC-EXCEPTION-007 |
| process_003 | DOC-INVOICE-003|DOC-INVOICE-003|DOC-TAX-SUMMARY-006 | DOC-INVOICE-003|DOC-INVOICE-003|DOC-INVOICE-003 |
| process_004 | DOC-APPROVAL-004|DOC-APPROVAL-004|DOC-REIMBURSEMENT-001 | DOC-APPROVAL-004|DOC-APPROVAL-004|DOC-INVOICE-003 |
| multi_001 | DOC-EXCEPTION-007|DOC-TRAVEL-002|DOC-APPROVAL-004 | DOC-TRAVEL-002|DOC-TRAVEL-002|DOC-TRAVEL-002 |
| multi_002 | DOC-REIMBURSEMENT-001|DOC-EXCEPTION-007|DOC-INVOICE-003 | DOC-INVOICE-003|DOC-REIMBURSEMENT-001|DOC-TAX-SUMMARY-006 |
| multi_003 | DOC-APPROVAL-004|DOC-APPROVAL-004|DOC-INVOICE-003 | DOC-INVOICE-003|DOC-VAT-005|DOC-INVOICE-003 |
| multi_004 | DOC-TAX-SUMMARY-006|DOC-VAT-005|DOC-INVOICE-003 | DOC-TAX-SUMMARY-006|DOC-REIMBURSEMENT-001|DOC-VAT-005 |
| exception_001 | DOC-TRAVEL-002|DOC-TAX-SUMMARY-006|DOC-EXCEPTION-007 | DOC-EXCEPTION-007|DOC-EXCEPTION-007|DOC-VAT-005 |
| exception_002 | DOC-EXCEPTION-007|DOC-TRAVEL-002|DOC-VAT-005 | DOC-TRAVEL-002|DOC-TRAVEL-002|DOC-EXCEPTION-007 |
| exception_003 | DOC-APPROVAL-004|DOC-EXCEPTION-007|DOC-TRAVEL-002 | DOC-APPROVAL-004|DOC-APPROVAL-004|DOC-TRAVEL-002 |
| exception_004 | DOC-REIMBURSEMENT-001|DOC-TAX-SUMMARY-006|DOC-APPROVAL-004 | DOC-VAT-005|DOC-INVOICE-003|DOC-EXCEPTION-007 |
| ambiguous_001 | DOC-REFUSAL-008|DOC-EXCEPTION-007|DOC-TRAVEL-002 | DOC-REFUSAL-008|DOC-REFUSAL-008|DOC-REIMBURSEMENT-001 |
| ambiguous_002 | DOC-REFUSAL-008|DOC-EXCEPTION-007|DOC-REIMBURSEMENT-001 | DOC-APPROVAL-004|DOC-REIMBURSEMENT-001|DOC-EXCEPTION-007 |
| ambiguous_003 | DOC-REFUSAL-008|DOC-TAX-SUMMARY-006|DOC-APPROVAL-004 | DOC-REFUSAL-008|DOC-APPROVAL-004|DOC-APPROVAL-004 |
| ambiguous_004 | DOC-REFUSAL-008|DOC-VAT-005|DOC-INVOICE-003 | DOC-REFUSAL-008|DOC-TAX-SUMMARY-006|DOC-VAT-005 |
| noanswer_001 | DOC-INVOICE-003|DOC-REFUSAL-008|DOC-INVOICE-003 | DOC-REFUSAL-008|DOC-INVOICE-003|DOC-TAX-SUMMARY-006 |
| noanswer_002 | DOC-REFUSAL-008|DOC-REFUSAL-008|DOC-REIMBURSEMENT-001 | DOC-EXCEPTION-007|DOC-REFUSAL-008|DOC-EXCEPTION-007 |
| noanswer_003 | DOC-REFUSAL-008|DOC-VAT-005|DOC-TAX-SUMMARY-006 | DOC-TAX-SUMMARY-006|DOC-EXCEPTION-007|DOC-REIMBURSEMENT-001 |
| noanswer_004 | DOC-INVOICE-003|DOC-TAX-SUMMARY-006|DOC-REIMBURSEMENT-001 | DOC-REFUSAL-008|DOC-TRAVEL-002|DOC-TRAVEL-002 |

## 失败或待人工复核 Badcase

| case_id | 类别 | 原因 |
|---|---|---|
| process_001 | 流程咨询 | char_baseline:expected_source_coverage;chroma_embedding:expected_source_coverage |
| multi_001 | 多条件判断 | chroma_embedding:expected_source_coverage |
| multi_003 | 多条件判断 | char_baseline:expected_source_coverage;chroma_embedding:expected_source_coverage |
| multi_004 | 多条件判断 | char_baseline:expected_source_coverage |
| exception_003 | 例外情形 | chroma_embedding:expected_source_coverage |
| exception_004 | 例外情形 | char_baseline:retrieval_hit_at_k|expected_source_coverage |
| noanswer_003 | 无答案问题 | chroma_embedding:retrieval_hit_at_k|expected_source_coverage |
| noanswer_004 | 无答案问题 | char_baseline:retrieval_hit_at_k|expected_source_coverage |

## 结论边界

以上只反映本项目自建演示测试集上的检索覆盖和结构化流程检查，不是回答准确率、现实财税正确率或生产能力证明。

不能由本次结果推导 Embedding 一定优于字符检索；两种方法均需结合更多独立资料和人工评分复核。
