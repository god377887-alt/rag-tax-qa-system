"""使用 Python 标准库导出 JSONL、CSV 与人工复核模板。"""

import csv
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List


def write_jsonl(rows: Iterable[Dict[str, Any]], output_file: Path) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_csv(rows: List[Dict[str, Any]], output_file: Path) -> None:
    """按首次出现顺序收集字段，并将嵌套值编码为 JSON。"""
    output_file.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(dict.fromkeys(key for row in rows for key in row.keys()))
    with output_file.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: json.dumps(value, ensure_ascii=False)
                    if isinstance(value, (list, dict))
                    else value
                    for key, value in row.items()
                }
            )


def write_manual_scoring_template(
    rows: List[Dict[str, Any]], output_file: Path
) -> None:
    fields = [
        "case_id",
        "question",
        "expected_source_ids",
        "retrieved_source_ids",
        "answer",
        "citation_text",
        "retrieval_score",
        "citation_score",
        "answer_completeness_score",
        "refusal_score",
        "reviewer_note",
    ]
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "case_id": row["case_id"],
                    "question": row["question"],
                    "expected_source_ids": json.dumps(
                        row["expected_source_ids"], ensure_ascii=False
                    ),
                    "retrieved_source_ids": json.dumps(
                        row.get("source_ids", []), ensure_ascii=False
                    ),
                    "answer": row.get("answer", ""),
                    "citation_text": row.get("citation_text", ""),
                    "retrieval_score": "",
                    "citation_score": "",
                    "answer_completeness_score": "",
                    "refusal_score": "",
                    "reviewer_note": "",
                }
            )


def write_badcase_template(rows: List[Dict[str, Any]], output_file: Path) -> None:
    fields = [
        "case_id",
        "category",
        "failure_type",
        "symptom",
        "root_cause_hypothesis",
        "reproduction_steps",
        "suggested_fix",
        "severity",
        "status",
    ]
    checks = [
        "retrieval_hit_at_k",
        "citation_validity",
        "refusal_correctness",
        "answer_has_disclaimer",
        "output_schema_validity",
    ]
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            failures = [name for name in checks if not bool(row.get(name))]
            writer.writerow(
                {
                    "case_id": row["case_id"],
                    "category": row["category"],
                    "failure_type": "|".join(failures),
                    "symptom": "自动流程检查待复核" if failures else "",
                    "root_cause_hypothesis": "",
                    "reproduction_steps": f"运行 case_id={row['case_id']}",
                    "suggested_fix": "",
                    "severity": "",
                    "status": "pending" if failures else "not_flagged",
                }
            )

