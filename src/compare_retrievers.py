"""生成 char_baseline 与 chroma_embedding 的演示集对比结果。"""

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

from config import (
    CHAR_RETRIEVER_NAME,
    CHROMA_RETRIEVER_NAME,
    COMPARISON_CHART,
    COMPARISON_CSV,
    COMPARISON_REPORT,
    DISCLAIMER,
    EMBEDDING_MODEL_ID,
    retriever_result_paths,
)
from svg_charts import write_grouped_bar_chart


METRIC_LABEL = "自建演示测试集上的检索覆盖/流程指标"


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def top_source_ids(row: Dict[str, Any]) -> List[str]:
    return [str(chunk["source_id"]) for chunk in row.get("retrieved_chunks", [])]


def mean(rows: List[Dict[str, Any]], field: str) -> float:
    return sum(float(row[field]) for row in rows) / len(rows)


def group_by_category(rows: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row["category"])].append(row)
    return dict(grouped)


def build_comparison_rows(
    char_rows: List[Dict[str, Any]],
    chroma_rows: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    char_by_id = {row["case_id"]: row for row in char_rows}
    chroma_by_id = {row["case_id"]: row for row in chroma_rows}
    if set(char_by_id) != set(chroma_by_id):
        raise ValueError("两种检索器的 case_id 不一致。")
    output = []
    for case_id in char_by_id:
        char = char_by_id[case_id]
        chroma = chroma_by_id[case_id]
        char_ids = top_source_ids(char)
        chroma_ids = top_source_ids(chroma)
        failed = []
        for name, row in ((CHAR_RETRIEVER_NAME, char), (CHROMA_RETRIEVER_NAME, chroma)):
            checks = []
            if not row["retrieval_hit_at_k"]:
                checks.append("retrieval_hit_at_k")
            if float(row["expected_source_coverage"]) < 1.0:
                checks.append("expected_source_coverage")
            if not row["refusal_correctness"]:
                checks.append("refusal_correctness")
            if not row["citation_validity"]:
                checks.append("citation_validity")
            if checks:
                failed.append(f"{name}:{'|'.join(checks)}")
        output.append(
            {
                "case_id": case_id,
                "category": char["category"],
                "question": char["question"],
                "expected_source_ids": "|".join(char["expected_source_ids"]),
                "char_top3_source_ids": "|".join(char_ids),
                "chroma_top3_source_ids": "|".join(chroma_ids),
                "top3_same_order": char_ids == chroma_ids,
                "top3_same_source_set": set(char_ids) == set(chroma_ids),
                "char_retrieval_hit_at_k": char["retrieval_hit_at_k"],
                "chroma_retrieval_hit_at_k": chroma["retrieval_hit_at_k"],
                "char_expected_source_coverage": char["expected_source_coverage"],
                "chroma_expected_source_coverage": chroma["expected_source_coverage"],
                "char_refusal_correctness": char["refusal_correctness"],
                "chroma_refusal_correctness": chroma["refusal_correctness"],
                "char_citation_validity": char["citation_validity"],
                "chroma_citation_validity": chroma["citation_validity"],
                "char_retrieval_latency_ms": char["retrieval_latency_ms"],
                "chroma_retrieval_latency_ms": chroma["retrieval_latency_ms"],
                "badcase_or_review_reason": ";".join(failed),
            }
        )
    return output


def write_comparison_csv(rows: List[Dict[str, Any]], output_file: Path) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def summary_metrics(rows: List[Dict[str, Any]]) -> Dict[str, float]:
    return {
        "count": float(len(rows)),
        "retrieval_hit_at_k": mean(rows, "retrieval_hit_at_k"),
        "expected_source_coverage": mean(rows, "expected_source_coverage"),
        "refusal_correctness": mean(rows, "refusal_correctness"),
        "citation_validity": mean(rows, "citation_validity"),
        "average_retrieval_latency_ms": mean(rows, "retrieval_latency_ms"),
    }


def write_report(
    char_rows: List[Dict[str, Any]],
    chroma_rows: List[Dict[str, Any]],
    comparison_rows: List[Dict[str, Any]],
    output_file: Path,
) -> None:
    char_groups = group_by_category(char_rows)
    chroma_groups = group_by_category(chroma_rows)
    categories = list(char_groups)
    overall = {
        CHAR_RETRIEVER_NAME: summary_metrics(char_rows),
        CHROMA_RETRIEVER_NAME: summary_metrics(chroma_rows),
    }
    lines = [
        "# 本地检索器对比报告",
        "",
        f"> 指标名称：**{METRIC_LABEL}**。",
        "",
        f"> **⚠️ {DISCLAIMER}**",
        "",
        "当前回答阶段仍为检索片段加模板化来源约束回答，未接入真实 LLM 生成。",
        "",
        "## 实现与运行范围",
        "",
        f"- char_baseline：稳定字符 2–4 gram 稀疏余弦检索，共 {len(char_rows)} 条结果。",
        f"- chroma_embedding：`{EMBEDDING_MODEL_ID}` 归一化 embedding 与本地 Chroma，共 {len(chroma_rows)} 条结果。",
        "- 两者使用同一组 24 条自建演示测试题和相同 Top-3 设置。",
        "",
        "## 总体流程指标",
        "",
        "| 检索器 | 条数 | Top-3 覆盖预期来源 | expected-source coverage | 拒答结构检查 | 引用字段完整性检查 | 平均检索耗时 ms |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name in (CHAR_RETRIEVER_NAME, CHROMA_RETRIEVER_NAME):
        metric = overall[name]
        lines.append(
            f"| {name} | {int(metric['count'])} | {metric['retrieval_hit_at_k']:.1%} | "
            f"{metric['expected_source_coverage']:.1%} | {metric['refusal_correctness']:.1%} | "
            f"{metric['citation_validity']:.1%} | {metric['average_retrieval_latency_ms']:.3f} |"
        )
    lines.extend(
        [
            "",
            "## 分类 expected-source retrieval coverage",
            "",
            "| 类别 | char_baseline | chroma_embedding |",
            "|---|---:|---:|",
        ]
    )
    for category in categories:
        lines.append(
            f"| {category} | {mean(char_groups[category], 'expected_source_coverage'):.1%} | "
            f"{mean(chroma_groups[category], 'expected_source_coverage'):.1%} |"
        )

    differences = [row for row in comparison_rows if not row["top3_same_order"]]
    lines.extend(
        [
            "",
            "## 同题 Top-3 差异",
            "",
            f"共有 {len(differences)} / {len(comparison_rows)} 条题目的 Top-3 来源或顺序不同。",
            "",
            "| case_id | char_baseline Top-3 | chroma_embedding Top-3 |",
            "|---|---|---|",
        ]
    )
    for row in differences:
        lines.append(
            f"| {row['case_id']} | {row['char_top3_source_ids']} | {row['chroma_top3_source_ids']} |"
        )

    badcases = [row for row in comparison_rows if row["badcase_or_review_reason"]]
    lines.extend(
        [
            "",
            "## 失败或待人工复核 Badcase",
            "",
            "| case_id | 类别 | 原因 |",
            "|---|---|---|",
        ]
    )
    if badcases:
        for row in badcases:
            lines.append(
                f"| {row['case_id']} | {row['category']} | {row['badcase_or_review_reason']} |"
            )
    else:
        lines.append("| - | - | 自动流程检查未标记；回答内容仍需人工复核 |")
    lines.extend(
        [
            "",
            "## 结论边界",
            "",
            "以上只反映本项目自建演示测试集上的检索覆盖和结构化流程检查，"
            "不是回答准确率、现实财税正确率或生产能力证明。",
            "",
            "不能由本次结果推导 Embedding 一定优于字符检索；两种方法均需结合更多独立资料和人工评分复核。",
        ]
    )
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_comparison(
    char_file: Path,
    chroma_file: Path,
    csv_file: Path = COMPARISON_CSV,
    report_file: Path = COMPARISON_REPORT,
    chart_file: Path = COMPARISON_CHART,
) -> Tuple[List[Dict[str, Any]], Path, Path, Path]:
    char_rows = load_jsonl(char_file)
    chroma_rows = load_jsonl(chroma_file)
    if len(char_rows) != 24 or len(chroma_rows) != 24:
        raise ValueError("两种检索器都必须包含 24 条评测结果。")
    comparison_rows = build_comparison_rows(char_rows, chroma_rows)
    write_comparison_csv(comparison_rows, csv_file)
    write_report(char_rows, chroma_rows, comparison_rows, report_file)
    char_groups = group_by_category(char_rows)
    chroma_groups = group_by_category(chroma_rows)
    categories = list(char_groups)
    write_grouped_bar_chart(
        chart_file,
        "自建演示测试集 expected-source retrieval coverage",
        categories,
        {
            CHAR_RETRIEVER_NAME: [
                mean(char_groups[name], "expected_source_coverage") for name in categories
            ],
            CHROMA_RETRIEVER_NAME: [
                mean(chroma_groups[name], "expected_source_coverage") for name in categories
            ],
        },
        "仅为自建演示测试集上的检索覆盖/流程指标，不是回答准确率。",
    )
    return comparison_rows, csv_file, report_file, chart_file


def main() -> None:
    char_file = retriever_result_paths(CHAR_RETRIEVER_NAME)["qa_jsonl"]
    chroma_file = retriever_result_paths(CHROMA_RETRIEVER_NAME)["qa_jsonl"]
    rows, csv_file, report_file, chart_file = generate_comparison(
        char_file,
        chroma_file,
    )
    print(f"对比完成：{len(rows)} 条。")
    print(f"CSV：{csv_file}")
    print(f"报告：{report_file}")
    print(f"图表：{chart_file}")


if __name__ == "__main__":
    main()
