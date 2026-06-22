"""本地双检索质量验证 V2 的路径与运行配置。"""

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
SOURCE_DOCS_DIR = DATA_DIR / "source_docs"
EVAL_QUERIES_FILE = DATA_DIR / "eval_queries.jsonl"
PROMPTS_DIR = ROOT_DIR / "prompts"
LOCAL_INDEX_DIR = ROOT_DIR / "local_vector_index"
CHROMA_DB_DIR = ROOT_DIR / "chroma_db"
CHUNKS_FILE = LOCAL_INDEX_DIR / "chunks.jsonl"
INDEX_METADATA_FILE = LOCAL_INDEX_DIR / "index_metadata.json"
RESULTS_DIR = ROOT_DIR / "results"
LOCAL_RESULTS_DIR = RESULTS_DIR / "local"
TEMPLATES_DIR = RESULTS_DIR / "templates"
REPORTS_DIR = ROOT_DIR / "reports"
CHAR_BASELINE_RESULTS_DIR = RESULTS_DIR / "char_baseline"
CHROMA_EMBEDDING_RESULTS_DIR = RESULTS_DIR / "chroma_embedding"
COMPARISON_CSV = RESULTS_DIR / "retriever_comparison.csv"
COMPARISON_REPORT = REPORTS_DIR / "retriever_comparison.md"
COMPARISON_CHART = REPORTS_DIR / "retriever_comparison.svg"

CHAR_RETRIEVER_NAME = "char_baseline"
CHROMA_RETRIEVER_NAME = "chroma_embedding"
EMBEDDING_MODEL_ID = "BAAI/bge-small-zh-v1.5"
EMBEDDING_MODEL_RELATIVE_PATH = Path("models") / "bge-small-zh-v1.5"
EMBEDDING_MODEL_PATH = ROOT_DIR / EMBEDDING_MODEL_RELATIVE_PATH
CHROMA_COLLECTION_NAME = "tax_rule_chunks_v2"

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
    "本项目基于演示知识库、本地字符检索、本地 BGE/Chroma 检索与模板化回答进行流程验证，"
    "不代表真实财税政策结论、真实大模型质量结论或生产系统能力。"
)
DOCUMENT_DISCLAIMER = (
    "演示资料 / 模拟制度摘要，不构成税务、法律、会计或报销决策依据。"
)


def ensure_output_dirs() -> None:
    """只创建当前项目内部的索引、结果、模板与报告目录。"""
    for path in [LOCAL_INDEX_DIR, LOCAL_RESULTS_DIR, TEMPLATES_DIR, REPORTS_DIR]:
        path.mkdir(parents=True, exist_ok=True)


def retriever_results_dir(retriever_name: str) -> Path:
    """返回 V2 隔离结果目录，绝不覆盖 results/local 中的 V1 快照。"""
    mapping = {
        CHAR_RETRIEVER_NAME: CHAR_BASELINE_RESULTS_DIR,
        CHROMA_RETRIEVER_NAME: CHROMA_EMBEDDING_RESULTS_DIR,
    }
    try:
        return mapping[retriever_name]
    except KeyError as exc:
        raise ValueError(f"未知检索器：{retriever_name}") from exc


def retriever_result_paths(retriever_name: str) -> dict[str, Path]:
    directory = retriever_results_dir(retriever_name)
    return {
        "directory": directory,
        "answers": directory / "rag_answers.jsonl",
        "qa_jsonl": directory / "qa_results.jsonl",
        "qa_csv": directory / "qa_results.csv",
        "retrieval_debug": directory / "retrieval_debug.csv",
        "metrics": directory / "rag_eval_metrics.json",
        "manual_template": directory / "manual_rag_scoring_template.csv",
        "badcase_template": directory / "rag_badcase_template.csv",
    }
