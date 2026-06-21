"""依赖轻量 RAG Baseline V1 的路径与运行配置。"""

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SOURCE_DOCS_DIR = DATA_DIR / "source_docs"
EVAL_QUERIES_FILE = DATA_DIR / "eval_queries.jsonl"
PROMPTS_DIR = ROOT_DIR / "prompts"
LOCAL_INDEX_DIR = ROOT_DIR / "local_vector_index"
CHUNKS_FILE = LOCAL_INDEX_DIR / "chunks.jsonl"
INDEX_METADATA_FILE = LOCAL_INDEX_DIR / "index_metadata.json"
RESULTS_DIR = ROOT_DIR / "results"
LOCAL_RESULTS_DIR = RESULTS_DIR / "local"
TEMPLATES_DIR = RESULTS_DIR / "templates"
REPORTS_DIR = ROOT_DIR / "reports"

RAG_ANSWERS_FILE = LOCAL_RESULTS_DIR / "rag_answers.jsonl"
QA_RESULTS_JSONL = LOCAL_RESULTS_DIR / "qa_results.jsonl"
QA_RESULTS_CSV = LOCAL_RESULTS_DIR / "qa_results.csv"
RETRIEVAL_DEBUG_CSV = LOCAL_RESULTS_DIR / "retrieval_debug.csv"
RAG_METRICS_JSON = LOCAL_RESULTS_DIR / "rag_eval_metrics.json"
MANUAL_TEMPLATE_CSV = TEMPLATES_DIR / "manual_rag_scoring_template.csv"
BADCASE_TEMPLATE_CSV = TEMPLATES_DIR / "rag_badcase_template.csv"
SUMMARY_REPORT = REPORTS_DIR / "local_rag_summary.md"
RETRIEVAL_CHART = REPORTS_DIR / "retrieval_hit_by_category.svg"
CHECKS_CHART = REPORTS_DIR / "abstention_and_citation_checks.svg"

TOP_K = int(os.getenv("TOP_K", "3"))
MIN_RETRIEVAL_SCORE = float(os.getenv("MIN_RETRIEVAL_SCORE", "0.07"))
HASH_DIMENSIONS = 4096
NGRAM_RANGE = (2, 4)

DISCLAIMER = (
    "本项目基于演示知识库、稳定字符 n-gram 哈希检索与模板化回答进行流程验证，"
    "不代表真实财税政策结论、预训练语义检索效果或真实大模型质量结论。"
)
DOCUMENT_DISCLAIMER = (
    "演示资料 / 模拟制度摘要，不构成税务、法律、会计或报销决策依据。"
)


def ensure_output_dirs() -> None:
    """只创建当前项目内部的索引、结果、模板与报告目录。"""
    for path in [LOCAL_INDEX_DIR, LOCAL_RESULTS_DIR, TEMPLATES_DIR, REPORTS_DIR]:
        path.mkdir(parents=True, exist_ok=True)
