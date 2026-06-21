"""稳定字符 n-gram 本地 Top-K 检索器。"""

from typing import Any, Dict, List

from config import (
    CHUNKS_FILE,
    HASH_DIMENSIONS,
    INDEX_METADATA_FILE,
    NGRAM_RANGE,
    TOP_K,
)
from vector_store import LocalVectorIndex


class Retriever:
    def __init__(self, top_k: int = TOP_K) -> None:
        self.top_k = top_k
        self.index = LocalVectorIndex(
            CHUNKS_FILE,
            INDEX_METADATA_FILE,
            HASH_DIMENSIONS,
            NGRAM_RANGE,
        )
        self.index.load()

    def retrieve(self, question: str) -> List[Dict[str, Any]]:
        return self.index.query(question, self.top_k)

