"""主流程：标准库切分、稳定哈希检索、模板回答与引用输出。"""

import json
from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Dict, List

from answerer import Answerer
from config import EVAL_QUERIES_FILE, RAG_ANSWERS_FILE, ensure_output_dirs
from export_results import write_jsonl
from ingest import ingest_documents
from retriever import Retriever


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


def run_all_queries() -> List[Dict[str, Any]]:
    """重建本地索引并批量运行 24 条问题。"""
    ensure_output_dirs()
    ingest_stats = ingest_documents()
    print(
        f"本地索引完成：{ingest_stats['document_count']} 份资料，"
        f"{ingest_stats['chunk_count']} 个片段。"
    )
    retriever = Retriever()
    answerer = Answerer()
    rows: List[Dict[str, Any]] = []

    for query in load_queries():
        started_at = perf_counter()
        status = "success"
        error_message = ""
        retrieved: List[Dict[str, Any]] = []
        try:
            retrieved = retriever.retrieve(query["question"])
            output = answerer.answer(query["question"], retrieved)
        except Exception as exc:
            status = "error"
            error_message = str(exc)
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
                "latency_ms": round((perf_counter() - started_at) * 1000, 3),
                "status": status,
                "error_message": error_message,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "retrieval_top_score": retrieved[0]["score"] if retrieved else 0.0,
            }
        )
    write_jsonl(rows, RAG_ANSWERS_FILE)
    return rows


if __name__ == "__main__":
    answers = run_all_queries()
    successful = sum(row["status"] == "success" for row in answers)
    print(f"RAG 运行完成：{len(answers)} 条，成功 {successful} 条。")
    print("回答模式：template_grounded")
    print(f"输出：{RAG_ANSWERS_FILE}")

