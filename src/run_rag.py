"""双检索主流程：V1 字符 Baseline 与 V2 本地 Embedding + Chroma。"""

import argparse
import json
from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Dict, List

from answerer import Answerer
from config import (
    CHAR_RETRIEVER_NAME,
    CHROMA_RETRIEVER_NAME,
    CHUNKS_FILE,
    EVAL_QUERIES_FILE,
    retriever_result_paths,
)
from export_results import write_jsonl
from ingest import ingest_documents, load_and_split_documents
from retriever import CharRetriever


REQUIRED_QUERY_FIELDS = {
    "case_id",
    "category",
    "title",
    "question",
    "expected_source_ids",
    "expected_keywords",
    "should_refuse",
    "risk_level",
}


def load_queries() -> List[Dict[str, Any]]:
    rows = []
    with EVAL_QUERIES_FILE.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            missing = REQUIRED_QUERY_FIELDS - row.keys()
            if missing:
                raise ValueError(
                    f"评测集第 {line_number} 行缺少字段：{', '.join(sorted(missing))}"
                )
            rows.append(row)
    if len(rows) != 24:
        raise ValueError(f"评测题应为 24 条，实际为 {len(rows)} 条。")
    return rows


def execute_queries(
    retriever_name: str,
    retriever: Any,
    queries: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """使用指定检索器运行同一批问题，不负责构建索引或写文件。"""
    answerer = Answerer()
    rows: List[Dict[str, Any]] = []

    for query in queries:
        started_at = perf_counter()
        status = "success"
        error_message = ""
        retrieved: List[Dict[str, Any]] = []
        try:
            retrieval_started_at = perf_counter()
            retrieved = retriever.retrieve(query["question"])
            retrieval_latency_ms = round(
                (perf_counter() - retrieval_started_at) * 1000, 3
            )
            output = answerer.answer(query["question"], retrieved)
        except Exception as exc:
            status = "error"
            error_message = str(exc)
            retrieval_latency_ms = 0.0
            output = {
                "answer": "",
                "source_ids": [],
                "source_titles": [],
                "retrieved_chunks": [],
                "citation_text": "",
                "answer_mode": "template_grounded",
                "refusal_reason": "运行失败",
                "disclaimer": "",
            }
        rows.append(
            {
                **query,
                **output,
                "retriever": retriever_name,
                "retrieval_latency_ms": retrieval_latency_ms,
                "latency_ms": round((perf_counter() - started_at) * 1000, 3),
                "status": status,
                "error_message": error_message,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "retrieval_top_score": retrieved[0]["score"] if retrieved else 0.0,
            }
        )
    return rows


def build_retriever(retriever_name: str) -> Any:
    if retriever_name == CHAR_RETRIEVER_NAME:
        if not CHUNKS_FILE.exists():
            ingest_stats = ingest_documents()
            print(
                f"char_baseline 索引完成：{ingest_stats['document_count']} 份资料，"
                f"{ingest_stats['chunk_count']} 个片段。"
            )
        retriever = CharRetriever()
        print(f"char_baseline 已加载：{retriever.index.count()} 个片段。")
        return retriever
    if retriever_name == CHROMA_RETRIEVER_NAME:
        from chroma_retriever import ChromaRetriever
        from chroma_store import ChromaStore
        from embedding_provider import EmbeddingProvider

        provider = EmbeddingProvider()
        store = ChromaStore(provider)
        count = store.rebuild(load_and_split_documents())
        print(f"chroma_embedding collection 构建完成：{count} 个片段。")
        return ChromaRetriever(store)
    raise ValueError(f"未知检索器：{retriever_name}")


def run_retriever(
    retriever_name: str,
) -> List[Dict[str, Any]]:
    paths = retriever_result_paths(retriever_name)
    paths["directory"].mkdir(parents=True, exist_ok=True)
    retriever = build_retriever(retriever_name)
    try:
        rows = execute_queries(retriever_name, retriever, load_queries())
    finally:
        store = getattr(retriever, "store", None)
        if store is not None:
            store.close()
    write_jsonl(rows, paths["answers"])
    successful = sum(row["status"] == "success" for row in rows)
    print(f"{retriever_name}：{len(rows)} 条，成功 {successful} 条。")
    print(f"输出：{paths['answers']}")
    return rows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--retriever",
        choices=["char", "chroma", "all"],
        default="char",
        help="默认 char；chroma 仅加载项目内已准备好的本地模型。",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    selected = {
        "char": [CHAR_RETRIEVER_NAME],
        "chroma": [CHROMA_RETRIEVER_NAME],
        "all": [CHAR_RETRIEVER_NAME, CHROMA_RETRIEVER_NAME],
    }[args.retriever]
    for name in selected:
        run_retriever(name)
    print("回答模式：template_grounded；未调用真实 LLM API。")
