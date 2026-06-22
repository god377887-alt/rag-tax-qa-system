# Chroma V2 本地持久化目录

V2 使用 `BAAI/bge-small-zh-v1.5` 生成归一化 embedding，并将显式 embedding 写入本地 Chroma collection `tax_rule_chunks_v2`。

运行 `python src/run_rag.py --retriever chroma` 或 `--retriever all` 可安全重建 collection。重复运行不会累积重复 chunk。

Chroma 生成的数据库文件被 `.gitignore` 忽略，不应提交到 Git；本说明文件保留用于复现。V1 字符检索索引仍位于 `local_vector_index/`。
