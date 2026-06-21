"""纯标准库 Markdown 切分与本地索引构建。"""

from typing import Dict, List

from config import (
    CHUNKS_FILE,
    DOCUMENT_DISCLAIMER,
    HASH_DIMENSIONS,
    INDEX_METADATA_FILE,
    NGRAM_RANGE,
    SOURCE_DOCS_DIR,
)
from simple_splitter import split_markdown_document
from vector_store import LocalVectorIndex


def load_and_split_documents() -> List[Dict[str, str]]:
    """加载 8 份资料并生成带来源元数据的 chunks。"""
    chunks: List[Dict[str, str]] = []
    for path in sorted(SOURCE_DOCS_DIR.glob("*.md")):
        chunks.extend(split_markdown_document(path, DOCUMENT_DISCLAIMER))
    source_count = len({chunk["source_id"] for chunk in chunks})
    if source_count != 8:
        raise ValueError(f"演示资料应为 8 份，实际为 {source_count} 份。")
    return chunks


def ingest_documents() -> Dict[str, int]:
    """切分文档并重建本地 JSONL 稀疏索引。"""
    index = LocalVectorIndex(
        CHUNKS_FILE,
        INDEX_METADATA_FILE,
        HASH_DIMENSIONS,
        NGRAM_RANGE,
    )
    return index.build(load_and_split_documents())


if __name__ == "__main__":
    stats = ingest_documents()
    print(f"索引完成：{stats['document_count']} 份资料，{stats['chunk_count']} 个片段。")

