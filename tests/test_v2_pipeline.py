"""V2 本地双检索链路验收测试。"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
sys.path.insert(0, str(SRC_DIR))

from chroma_retriever import ChromaRetriever
from chroma_store import ChromaStore
from compare_retrievers import generate_comparison
from config import HASH_DIMENSIONS, NGRAM_RANGE
from embedding_provider import EmbeddingProvider
from evaluate_rag import evaluate_row
from export_results import write_jsonl
from ingest import load_and_split_documents
from optional_llm_provider import OptionalLLMProvider
from retriever import CharRetriever
from run_rag import execute_queries, load_queries
from vector_store import LocalVectorIndex


class V2PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.temp_path = Path(cls.temp_dir.name)
        cls.chunks = load_and_split_documents()
        cls.queries = load_queries()

        cls.char_index = LocalVectorIndex(
            cls.temp_path / "char" / "chunks.jsonl",
            cls.temp_path / "char" / "metadata.json",
            HASH_DIMENSIONS,
            NGRAM_RANGE,
        )
        cls.char_stats = cls.char_index.build(cls.chunks)
        cls.char_retriever = CharRetriever(index=cls.char_index)

        cls.embedding_provider = EmbeddingProvider(local_files_only=True)
        cls.chroma_store = ChromaStore(
            cls.embedding_provider,
            persist_directory=cls.temp_path / "chroma",
            collection_name="tax_rule_chunks_v2_test",
        )
        cls.chroma_count = cls.chroma_store.rebuild(cls.chunks)
        cls.chroma_retriever = ChromaRetriever(cls.chroma_store)

        cls.char_rows = execute_queries(
            "char_baseline", cls.char_retriever, cls.queries
        )
        cls.chroma_rows = execute_queries(
            "chroma_embedding", cls.chroma_retriever, cls.queries
        )
        cls.char_evaluated = [evaluate_row(row) for row in cls.char_rows]
        cls.chroma_evaluated = [evaluate_row(row) for row in cls.chroma_rows]

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            cls.chroma_store.close()
        finally:
            cls.temp_dir.cleanup()

    def test_char_baseline_still_runs(self) -> None:
        self.assertEqual(self.char_stats, {"document_count": 8, "chunk_count": 25})
        self.assertEqual(len(self.char_retriever.retrieve("报销材料")), 3)

    def test_chroma_collection_contains_25_chunks(self) -> None:
        self.assertEqual(self.chroma_count, 25)
        self.assertEqual(self.chroma_store.count(), 25)

    def test_chroma_retrieval_returns_top_k(self) -> None:
        rows = self.chroma_retriever.retrieve("发票需要核对哪些信息？")
        self.assertEqual(len(rows), 3)
        self.assertTrue(all("distance" in row and "score" in row for row in rows))

    def test_both_retrievers_generate_24_complete_results(self) -> None:
        required = {
            "retriever",
            "source_ids",
            "retrieved_chunks",
            "retrieval_top_score",
            "retrieval_latency_ms",
            "refusal_reason",
            "status",
        }
        for rows in (self.char_rows, self.chroma_rows):
            self.assertEqual(len(rows), 24)
            self.assertTrue(all(required.issubset(row) for row in rows))
            self.assertTrue(all(row["status"] == "success" for row in rows))

    def test_comparison_report_can_be_generated(self) -> None:
        char_file = self.temp_path / "char_qa.jsonl"
        chroma_file = self.temp_path / "chroma_qa.jsonl"
        csv_file = self.temp_path / "comparison.csv"
        report_file = self.temp_path / "comparison.md"
        chart_file = self.temp_path / "comparison.svg"
        write_jsonl(self.char_evaluated, char_file)
        write_jsonl(self.chroma_evaluated, chroma_file)
        rows, _, _, _ = generate_comparison(
            char_file, chroma_file, csv_file, report_file, chart_file
        )
        self.assertEqual(len(rows), 24)
        self.assertTrue(csv_file.exists())
        report_text = report_file.read_text(encoding="utf-8")
        self.assertIn("自建演示测试集", report_text)
        self.assertNotIn(str(ROOT_DIR), report_text)
        self.assertTrue(chart_file.exists())

    def test_rebuild_does_not_duplicate_chunks(self) -> None:
        self.assertEqual(self.chroma_store.rebuild(self.chunks), 25)
        self.assertEqual(self.chroma_store.count(), 25)

    def test_local_flows_work_without_api_key(self) -> None:
        with patch.dict(
            os.environ,
            {"OPENAI_API_KEY": "", "USE_LLM": "false"},
            clear=False,
        ):
            self.assertFalse(OptionalLLMProvider().enabled)
            self.assertEqual(len(self.char_retriever.retrieve("审批流程")), 3)
            self.assertEqual(len(self.chroma_retriever.retrieve("审批流程")), 3)


if __name__ == "__main__":
    unittest.main()
