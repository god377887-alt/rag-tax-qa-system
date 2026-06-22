"""对隔离的双检索结果执行可复现流程评测。"""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

from config import (
    CHAR_RETRIEVER_NAME,
    CHROMA_RETRIEVER_NAME,
    DISCLAIMER,
    retriever_result_paths,
)
from export_results import (
    write_badcase_template,
    write_csv,
    write_jsonl,
    write_manual_scoring_template,
)


REQUIRED_OUTPUT_FIELDS = {
    "source_ids",
    "source_titles",
    "retrieved_chunks",
    "citation_text",
    "answer_mode",
    "refusal_reason",
    "disclaimer",
    "retriever",
    "retrieval_latency_ms",
}


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def evaluate_row(row: Dict[str, Any]) -> Dict[str, Any]:
    expected = set(row["expected_source_ids"])
    retrieved_ids = [
        chunk.get("source_id", "") for chunk in row.get("retrieved_chunks", [])
    ]
    retrieved_set = set(retrieved_ids)
    cited_set = set(row.get("source_ids", []))
    refused = bool(row.get("refusal_reason"))

    if expected:
        retrieval_hit = bool(expected & retrieved_set)
        expected_coverage = len(expected & retrieved_set) / len(expected)
    else:
        retrieval_hit = bool(row["should_refuse"])
        expected_coverage = 1.0 if row["should_refuse"] else 0.0

    citation_validity = (
        (not row.get("citation_text") and not cited_set)
        if refused
        else bool(cited_set) and cited_set.issubset(retrieved_set)
    )
    refusal_correctness = refused == bool(row["should_refuse"])
    answer_has_disclaimer = DISCLAIMER in row.get("disclaimer", "")
    output_schema_validity = REQUIRED_OUTPUT_FIELDS.issubset(row.keys())
    keywords = row.get("expected_keywords", [])
    matched = [word for word in keywords if word in row.get("answer", "")]

    return {
        **row,
        "retrieval_hit_at_k": retrieval_hit,
        "expected_source_coverage": round(expected_coverage, 4),
        "citation_validity": citation_validity,
        "refusal_correctness": refusal_correctness,
        "answer_has_disclaimer": answer_has_disclaimer,
        "output_schema_validity": output_schema_validity,
        "expected_keyword_coverage": round(
            len(matched) / len(keywords) if keywords else 1.0, 4
        ),
    }


def build_debug_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    debug_rows = []
    for row in rows:
        for chunk in row.get("retrieved_chunks", []):
            debug_rows.append(
                {
                    "case_id": row["case_id"],
                    "category": row["category"],
                    "question": row["question"],
                    "rank": chunk.get("rank"),
                    "chunk_id": chunk.get("chunk_id"),
                    "source_id": chunk.get("source_id"),
                    "source_title": chunk.get("source_title"),
                    "section_title": chunk.get("section_title"),
                    "score": chunk.get("score"),
                    "text_preview": chunk.get("text", "")[:240],
                }
            )
    return debug_rows


def aggregate_metrics(rows: List[Dict[str, Any]], retriever_name: str) -> Dict[str, Any]:
    metrics = [
        "retrieval_hit_at_k",
        "expected_source_coverage",
        "citation_validity",
        "refusal_correctness",
        "answer_has_disclaimer",
        "output_schema_validity",
    ]

    def summarize(items: List[Dict[str, Any]]) -> Dict[str, float]:
        return {
            metric: round(sum(float(item[metric]) for item in items) / len(items), 4)
            for metric in metrics
        }

    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[row["category"]].append(row)
    evaluation_scopes = {
        CHAR_RETRIEVER_NAME: "demo_char_ngram_retrieval_and_template_pipeline",
        CHROMA_RETRIEVER_NAME: "demo_local_bge_chroma_retrieval_and_template_pipeline",
    }
    return {
        "disclaimer": DISCLAIMER,
        "evaluation_scope": evaluation_scopes[retriever_name],
        "metric_label": "自建演示测试集上的检索覆盖/流程指标",
        "retriever": retriever_name,
        "query_count": len(rows),
        "overall": summarize(rows),
        "by_category": {name: summarize(items) for name, items in groups.items()},
        "status_counts": {
            "success": sum(row["status"] == "success" for row in rows),
            "error": sum(row["status"] != "success" for row in rows),
        },
        "answer_mode_counts": {"template_grounded": len(rows)},
        "average_retrieval_latency_ms": round(
            sum(float(row["retrieval_latency_ms"]) for row in rows) / len(rows), 4
        ),
    }


def evaluate_retriever(retriever_name: str) -> List[Dict[str, Any]]:
    paths = retriever_result_paths(retriever_name)
    if not paths["answers"].exists():
        raise FileNotFoundError(
            f"请先运行 src/run_rag.py 生成 {retriever_name} 结果。"
        )
    evaluated = [evaluate_row(row) for row in load_jsonl(paths["answers"])]
    if len(evaluated) != 24:
        raise ValueError(f"应评测 24 条，实际为 {len(evaluated)} 条。")
    write_jsonl(evaluated, paths["qa_jsonl"])
    write_csv(evaluated, paths["qa_csv"])
    write_csv(build_debug_rows(evaluated), paths["retrieval_debug"])
    write_manual_scoring_template(evaluated, paths["manual_template"])
    write_badcase_template(evaluated, paths["badcase_template"])
    paths["metrics"].write_text(
        json.dumps(
            aggregate_metrics(evaluated, retriever_name),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"{retriever_name} 评测完成：{len(evaluated)} 条。")
    print(f"结果：{paths['qa_jsonl']}")
    print(f"指标：{paths['metrics']}")
    return evaluated


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--retriever",
        choices=["char", "chroma", "all"],
        default="char",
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
        evaluate_retriever(name)
