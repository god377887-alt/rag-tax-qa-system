"""使用标准库生成 Markdown 摘要与纯 SVG 图表。"""

import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List

from config import (
    CHECKS_CHART,
    DISCLAIMER,
    QA_RESULTS_JSONL,
    RAG_METRICS_JSON,
    RETRIEVAL_CHART,
    SUMMARY_REPORT,
    ensure_output_dirs,
)
from svg_charts import write_grouped_bar_chart


def load_jsonl() -> List[Dict[str, Any]]:
    with QA_RESULTS_JSONL.open("r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def group_rows(rows: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["category"]].append(row)
    return dict(grouped)


def mean(rows: List[Dict[str, Any]], field: str) -> float:
    return sum(float(row[field]) for row in rows) / len(rows)


def write_summary(rows: List[Dict[str, Any]], metrics: Dict[str, Any]) -> None:
    grouped = group_rows(rows)
    table_rows = [
        f"| {category} | {len(items)} | {mean(items, 'retrieval_hit_at_k'):.1%} | "
        f"{mean(items, 'citation_validity'):.1%} | {mean(items, 'refusal_correctness'):.1%} |"
        for category, items in grouped.items()
    ]
    lines = [
        "# 依赖轻量 RAG Baseline V1 流程摘要",
        "",
        f"> **⚠️ {DISCLAIMER}**",
        "",
        "## 运行概览",
        "",
        f"- 生成时间（UTC）：{datetime.now(timezone.utc).isoformat()}",
        f"- 评测题：{len(rows)} 条",
        "- 文档切分：Python 标准库 Markdown 标题、段落与字符长度切分",
        "- 检索：hashlib.blake2b 稳定字符 2–4 gram 稀疏计数与余弦相似度",
        "- 持久化：本地 JSONL chunks 与索引元数据",
        "- 回答模式：template_grounded",
        f"- 执行成功：{metrics['status_counts']['success']} 条",
        "",
        "以下数值只验证本地检索、引用、拒答和输出结构流程，不是现实财税准确率。",
        "",
        "## 分类流程指标",
        "",
        "| 类别 | 数量 | 检索命中检查 | 引用有效检查 | 拒答检查 |",
        "|---|---:|---:|---:|---:|",
        *table_rows,
        "",
        "## 结论边界",
        "",
        f"**{DISCLAIMER}**",
        "",
        "当前未启用 LangChain、Chroma、预训练 Embedding 或真实 LLM API。",
    ]
    SUMMARY_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ensure_output_dirs()
    if not QA_RESULTS_JSONL.exists() or not RAG_METRICS_JSON.exists():
        raise FileNotFoundError("请先运行 src/evaluate_rag.py。")
    rows = load_jsonl()
    metrics = json.loads(RAG_METRICS_JSON.read_text(encoding="utf-8"))
    grouped = group_rows(rows)
    categories = list(grouped.keys())
    write_grouped_bar_chart(
        RETRIEVAL_CHART,
        "稳定字符 n-gram 本地检索命中检查",
        categories,
        {"retrieval_hit_at_k": [mean(grouped[name], "retrieval_hit_at_k") for name in categories]},
        DISCLAIMER,
    )
    write_grouped_bar_chart(
        CHECKS_CHART,
        "拒答与引用流程检查（需人工复核）",
        categories,
        {
            "refusal_correctness": [mean(grouped[name], "refusal_correctness") for name in categories],
            "citation_validity": [mean(grouped[name], "citation_validity") for name in categories],
        },
        DISCLAIMER,
    )
    write_summary(rows, metrics)
    print(f"报告：{SUMMARY_REPORT}")
    print(f"SVG：{RETRIEVAL_CHART}")
    print(f"SVG：{CHECKS_CHART}")


if __name__ == "__main__":
    main()

