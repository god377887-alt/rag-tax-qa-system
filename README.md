# 本地知识库检索与质量验证 V2

这是一个完全本地运行的中文双检索流程验证项目。它在同一组 8 份模拟资料和 24 条自建演示测试题上，对比字符检索与真实本地 Embedding + Chroma 检索，并检查来源覆盖、引用字段、拒答结构和输出格式。

> **边界：本项目不是生产级 RAG，不包含真实 LLM 生成，不代表现实财税政策、企业制度、回答准确率或生产性能。**

## 当前回答方式

两条检索链路共用 `template_grounded` 回答器：从 Top-3 检索片段中选择不同来源，按模板输出原文摘录、来源编号和标题；低分、模糊或超范围问题执行规则拒答。

当前没有接入真实 LLM API，也没有模型生成式答案。`prompts/` 是约束说明资产，主回答逻辑位于 `src/answerer.py`。

## 双检索链路

### char_baseline

- Python 标准库实现中文字符 2–4 gram。
- 使用 `hashlib.blake2b` 映射到 4096 维稀疏计数空间。
- 对 query 与 25 个 chunk 计算余弦相似度并返回 Top-3。
- 索引保存在 `local_vector_index/`。

### chroma_embedding

- 公开模型标识：`BAAI/bge-small-zh-v1.5`。
- 项目内本地目录：`models/bge-small-zh-v1.5`。
- 使用 `sentence-transformers` 离线加载本地模型，生成 512 维归一化 Embedding。
- 显式将 chunk Embedding、原文和来源元数据写入本地 Chroma collection `tax_rule_chunks_v2`。
- Chroma 使用 cosine distance，检索返回 Top-3、distance 和换算后的 score。
- 重建 collection 时不会累积重复 chunk。

两条链路的结果仅反映当前演示集表现，不能据此推导 Embedding 在所有场景优于字符检索。

## 数据真实性边界

- `data/source_docs/` 中 8 份资料均为演示资料 / 模拟制度摘要。
- 它们不是官方文件、真实企业制度或现实个案规则。
- `data/eval_queries.jsonl` 含 24 条自建演示题：事实查询、流程咨询、多条件判断、例外情形、模糊提问和无答案问题各 4 条。
- 输出不能用于税务、法律、会计、报销或其他现实决策。

## 环境与依赖

本项目在 Python 3.10 和 Windows CPU 环境完成验收。关键直接依赖固定在 `requirements.txt`：

- `sentence-transformers==5.6.0`
- `chromadb==1.5.9`

验收环境使用 `torch==2.12.1+cpu`。Windows CPU 版 PyTorch 应根据官方 CPU wheel 安装说明单独准备；普通 PyPI 安装得到的构建不一定与该验收环境等价，因此未把所有间接依赖写入 `requirements.txt`。

### 本地模型准备

模型文件不进入 Git。运行 `chroma` 或 `all` 前，复现者需要自行将完整模型准备到：

```text
models/bge-small-zh-v1.5/
```

Provider 固定使用 `local_files_only=True`，不会自动联网下载缺失模型。模型准备完成后，后续检索、评测和测试均可本地运行。

## 运行命令

以下命令均在项目根目录执行。

只运行字符检索：

```powershell
.\.venv\Scripts\python.exe .\src\run_rag.py --retriever char
```

只运行本地 Embedding + Chroma：

```powershell
.\.venv\Scripts\python.exe .\src\run_rag.py --retriever chroma
```

在同一批 24 条题上运行两种检索器：

```powershell
.\.venv\Scripts\python.exe .\src\run_rag.py --retriever all
```

评测两组结果并生成各自指标、调试明细和复核模板：

```powershell
.\.venv\Scripts\python.exe .\src\evaluate_rag.py --retriever all
```

生成对比 CSV、Markdown 报告和 SVG：

```powershell
.\.venv\Scripts\python.exe .\src\compare_retrievers.py
```

运行 V2 自动化测试：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s .\tests -p "test_v2_pipeline.py" -v
```

已验收结果为 `Ran 7 tests`、`OK`。测试覆盖 V1 字符链路、25 个 Chroma chunk、Top-K、两组 24 条完整结果、对比报告生成、重复重建不产生重复 chunk，以及无 API Key 的本地流程。

## 结果隔离

- `results/local/`：保留的 V1 历史结果。
- `results/char_baseline/`：V2 运行中的字符检索结果。
- `results/chroma_embedding/`：V2 本地 Embedding + Chroma 结果。
- `results/retriever_comparison.csv`：逐题 Top-3 与流程指标对比。
- `reports/retriever_comparison.md`：对比摘要与 Badcase。
- `reports/retriever_comparison.svg`：分类 expected-source coverage 图表。

Chroma 实际数据库位于 `chroma_db/`，数据库和 HNSW 二进制文件不进入 Git；只提交目录说明文件。

## 自建演示测试集上的检索覆盖/流程指标

| 检索器 | 运行条数 | Top-3 覆盖预期来源 | expected-source coverage | 拒答结构检查 | 引用字段完整性检查 | 平均检索耗时 |
|---|---:|---:|---:|---:|---:|---:|
| char_baseline | 24 | 91.7% | 85.4% | 100.0% | 100.0% | 0.169 ms |
| chroma_embedding | 24 | 95.8% | 87.5% | 100.0% | 100.0% | 10.557 ms |

这些数字只验证当前 24 条自建题上的预期来源覆盖、拒答结构、引用字段和执行流程：

- 不是回答准确率或财税正确率；
- 不是独立第三方 Benchmark；
- 不是生产吞吐或服务性能测试；
- 引用字段完整不等于答案内容经过专业人员确认；
- 人工评分模板仍需真实评审人员填写。

完整分类指标和逐题差异见 `reports/retriever_comparison.md`。

## 当前局限与后续方向

当前尚未完成：

- 真实 LLM 生成及其事实性评测；
- 真实公开财税资料或真实企业制度接入；
- 人工评分；
- source_id 去重或多样性重排；
- 更大规模、独立来源的测试集；
- 生产部署、权限、监控和数据治理。

后续可优先评估 source_id 去重/多样性重排、增加独立资料与问题、组织人工评分。以上均是计划，不是已完成功能。
