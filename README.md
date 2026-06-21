# 财税规则本地 RAG Baseline V1

一个依赖轻量、完全本地运行的中文 RAG 流程验证项目。当前版本使用 8 份明确标注的模拟资料、Python 标准库 Markdown 切分、稳定字符 n-gram 哈希稀疏检索、模板化来源约束回答、引用、拒答、24 条自动评测以及纯 SVG 报告图表。

> **⚠️ 本项目基于演示知识库、稳定字符 n-gram 哈希检索与模板化回答进行流程验证，不代表真实财税政策结论、预训练语义检索效果或真实大模型质量结论。**

## 项目边界与免责声明

- 8 份资料均为演示资料 / 模拟制度摘要，不是官方文件或真实企业制度。
- 不包含真实政策编号、真实税率结论或现实个案裁决。
- 默认且当前唯一回答模式为 `template_grounded`。
- 不调用真实 LLM API，不下载模型，不访问外部业务数据。
- 输出不能用于税务、法律、会计或报销决策。

## Baseline 数据流

```mermaid
flowchart LR
    A[8 份演示 Markdown] --> B[标准库标题与段落切分]
    B --> C[hashlib 稳定字符 n-gram 稀疏计数]
    C --> D[JSONL 本地持久化索引]
    Q[中文问题] --> E[稀疏余弦 Top-3 检索]
    D --> E
    E --> F{依据与范围检查}
    F -->|依据充分| G[template_grounded 回答与引用]
    F -->|低分/超范围/模糊| H[拒答与原因]
    G --> I[24 条流程评测]
    H --> I
    I --> J[CSV JSON Markdown SVG]
```

## 当前真实实现

### 文档切分

`src/simple_splitter.py` 使用 Python 标准库识别 Markdown 二、三级标题，按段落、中文句末与最大字符长度切分。每个 chunk 包含：

- `chunk_id`
- `source_id`
- `source_title`
- `section_title`
- `text`

### 稳定字符 n-gram 哈希检索

`src/stable_hashing.py` 提取字符 2–4 gram，并使用 `hashlib.blake2b` 稳定映射到固定维度。索引保存稀疏计数，查询使用余弦相似度。该方法跨进程可复现，但不是预训练 Embedding，也不是语义 Embedding。

### 本地持久化索引

运行后生成：

- `local_vector_index/chunks.jsonl`
- `local_vector_index/index_metadata.json`

`chroma_db/` 当前只有预留说明，不包含 Chroma 数据库。Baseline V1 未启用 Chroma。

## 核心能力

- 8 份模拟制度资料与醒目免责声明校验。
- 标准库 Markdown 切分和稳定字符哈希索引。
- Top-K 本地检索、来源标题与片段审计。
- `template_grounded` 模板化回答和引用文本。
- 低分、模糊问题和超范围问题拒答。
- 24 条六分类自动流程评测。
- JSONL、CSV、人工评分模板、Badcase 模板、Markdown 报告和纯 SVG 图表。

## 项目结构

```text
rag-tax-qa-system/
├─ data/
│  ├─ source_docs/                  # 8 份模拟资料
│  └─ eval_queries.jsonl            # 24 条评测题
├─ local_vector_index/              # 当前实际本地索引
├─ chroma_db/README.md              # V1.1 Adapter 预留说明
├─ prompts/
├─ src/
│  ├─ simple_splitter.py
│  ├─ stable_hashing.py
│  ├─ vector_store.py
│  ├─ ingest.py
│  ├─ retriever.py
│  ├─ answerer.py
│  ├─ optional_llm_provider.py
│  ├─ run_rag.py
│  ├─ evaluate_rag.py
│  ├─ export_results.py
│  ├─ svg_charts.py
│  └─ analyze_results.py
├─ results/local/
├─ results/templates/
├─ reports/
└─ requirements.txt
```

## 演示资料与 24 条评测

资料覆盖报销材料、差旅、发票、审批、增值税票据注意事项、财税规则边界、例外处理和超范围拒答。

| 评测类别 | 数量 |
|---|---:|
| 事实查询 | 4 |
| 流程咨询 | 4 |
| 多条件判断 | 4 |
| 例外情形 | 4 |
| 模糊提问 | 4 |
| 无答案问题 | 4 |

## 评测维度

- `retrieval_hit_at_k`
- `expected_source_coverage`
- `citation_validity`
- `refusal_correctness`
- `answer_has_disclaimer`
- `output_schema_validity`
- `latency_ms`
- `status`
- `error_message`

以上均为本地流程检查指标，不是现实财税准确率。

## 运行方式

Baseline V1 无必需第三方依赖。使用当前项目虚拟环境：

```powershell
.\.venv\Scripts\python.exe .\src\run_rag.py
.\.venv\Scripts\python.exe .\src\evaluate_rag.py
.\.venv\Scripts\python.exe .\src\analyze_results.py
```

新环境可按以下方式创建：

```powershell
& "C:\Users\Administrator\AppData\Local\Programs\Python\Python310\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`requirements.txt` 只有说明性注释，不会下载依赖。

## 输出文件

- `results/local/qa_results.jsonl`
- `results/local/qa_results.csv`
- `results/local/retrieval_debug.csv`
- `results/local/rag_eval_metrics.json`
- `results/templates/manual_rag_scoring_template.csv`
- `results/templates/rag_badcase_template.csv`
- `reports/local_rag_summary.md`
- `reports/retrieval_hit_by_category.svg`
- `reports/abstention_and_citation_checks.svg`

## 已完成能力

- 本地文档切分与持久化索引。
- 稳定字符 n-gram 稀疏检索。
- 模板化来源约束回答、引用与拒答。
- 24 条自动评测、人工模板、报告和 SVG 图表。

## 当前局限

- 字符 n-gram 主要依赖字面重合，语义泛化能力有限。
- 未启用 LangChain 文档处理。
- 未启用 Chroma 持久化。
- 未使用预训练 Embedding。
- 未实现真实 LLM 回答。
- 演示资料不能代表现实政策或真实企业制度。

## V1.1 计划（当前未安装、未启用）

- LangChain：更丰富的文档切分与 Document Adapter。
- Chroma：可替换的持久化向量库 Adapter。
- `bge-m3` 等真实 Embedding：经过许可后评估语义检索。
- 真实 LLM API：经过授权、密钥隔离和人工评审后接入。

