# Build Log

## V1 已有能力

- 8 份带免责声明的模拟资料与 24 条自建演示测试题。
- Python 标准库 Markdown 切分，共生成 25 个 chunk。
- `hashlib.blake2b` 稳定字符 2–4 gram 稀疏索引。
- Top-3 余弦检索、`template_grounded` 模板回答、引用与规则拒答。
- 本地 JSONL/CSV 结果、流程指标、人工复核模板、Markdown 报告和 SVG 图表。

## V2 已真实完成

- 保留 V1 检索器并明确命名为 `char_baseline`。
- 接入本地 `BAAI/bge-small-zh-v1.5`，使用 `sentence-transformers` 离线加载。
- 已验证模型输出为 512 维归一化 Embedding。
- 接入本地 Chroma 持久化 collection `tax_rule_chunks_v2`，显式写入 Embedding、原文和来源元数据。
- 新检索器命名为 `chroma_embedding`，支持重复安全重建和 Top-3 检索。
- `char`、`chroma`、`all` 三种运行方式与隔离结果目录已完成。
- 双检索对比 CSV、Markdown 报告和 SVG 已生成。
- Windows CPU 环境下模型离线加载、双检索运行和评测已完成。
- 7 个 unittest 已真实通过，结果为 `Ran 7 tests`、`OK`。

## 当前真实性边界

- 回答模式仍为 `template_grounded`，未接入真实 LLM API 或模型生成式问答。
- 知识库是演示资料 / 模拟制度摘要，不是真实财税政策或企业制度。
- 当前数值只属于 24 条自建演示题上的检索覆盖与流程指标，不是回答准确率、现实财税正确率或生产性能证明。
- 当前结果不能证明 BGE + Chroma 在所有场景优于字符检索。
- 人工评分模板尚未填写，不能宣称完成人工质量评审。

## 尚未完成的优化方向

- source_id 去重或多样性重排；
- 更多独立来源的资料和问题；
- 真实人工评分；
- 真实 LLM 生成及其独立质量评测；
- 生产化权限、监控、数据治理与服务部署。

以上均为后续方向，不是当前已完成功能。
