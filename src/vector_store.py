"""纯标准库本地持久化索引，不使用 Chroma 或预训练 Embedding。"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Sequence

from stable_hashing import cosine_similarity, vector_norm, vectorize


class LocalVectorIndex:
    """将 chunk 与稳定字符 n-gram 稀疏向量持久化为 JSONL。"""

    def __init__(
        self,
        chunks_file: Path,
        metadata_file: Path,
        dimensions: int,
        ngram_range: tuple[int, int],
    ) -> None:
        self.chunks_file = chunks_file
        self.metadata_file = metadata_file
        self.dimensions = dimensions
        self.ngram_range = ngram_range
        self.records: List[Dict[str, Any]] = []

    def build(self, chunks: Sequence[Dict[str, str]]) -> Dict[str, int]:
        """重建索引文件，确保内容只来自当前 8 份演示资料。"""
        self.chunks_file.parent.mkdir(parents=True, exist_ok=True)
        records: List[Dict[str, Any]] = []
        with self.chunks_file.open("w", encoding="utf-8") as file:
            for chunk in chunks:
                sparse_vector = vectorize(
                    chunk["text"], self.dimensions, self.ngram_range
                )
                record: Dict[str, Any] = {
                    **chunk,
                    "vector": {str(key): value for key, value in sparse_vector.items()},
                    "vector_norm": vector_norm(sparse_vector),
                }
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
                records.append(record)
        metadata = {
            "index_type": "stable_character_ngram_sparse_cosine",
            "is_pretrained_embedding": False,
            "dimensions": self.dimensions,
            "ngram_range": list(self.ngram_range),
            "chunk_count": len(records),
            "source_count": len({record["source_id"] for record in records}),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.metadata_file.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self.records = records
        return {
            "document_count": metadata["source_count"],
            "chunk_count": metadata["chunk_count"],
        }

    def load(self) -> None:
        """从 JSONL 加载索引；不反序列化任何可执行对象。"""
        if not self.chunks_file.exists():
            raise FileNotFoundError("本地索引不存在，请先运行 ingest。")
        records = []
        with self.chunks_file.open("r", encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue
                record = json.loads(line)
                record["vector"] = {
                    int(key): int(value) for key, value in record["vector"].items()
                }
                records.append(record)
        self.records = records

    def query(self, question: str, top_k: int) -> List[Dict[str, Any]]:
        """使用稀疏余弦相似度返回 Top-K 片段。"""
        if not self.records:
            self.load()
        query_vector = vectorize(question, self.dimensions, self.ngram_range)
        query_norm = vector_norm(query_vector)
        scored = []
        for record in self.records:
            score = cosine_similarity(
                query_vector,
                record["vector"],
                query_norm,
                float(record["vector_norm"]),
            )
            scored.append((score, record))
        scored.sort(key=lambda item: (-item[0], item[1]["chunk_id"]))
        results = []
        for rank, (score, record) in enumerate(scored[:top_k], start=1):
            results.append(
                {
                    "rank": rank,
                    "chunk_id": record["chunk_id"],
                    "source_id": record["source_id"],
                    "source_title": record["source_title"],
                    "section_title": record["section_title"],
                    "text": record["text"],
                    "score": round(float(score), 6),
                }
            )
        return results

    def count(self) -> int:
        if not self.records:
            self.load()
        return len(self.records)

