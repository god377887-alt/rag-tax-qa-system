"""V1 稳定字符 n-gram 本地 Top-K 检索器。"""

from typing import Any, Dict, List

from config import (
    CHUNKS_FILE,
    HASH_DIMENSIONS,
    INDEX_METADATA_FILE,
    NGRAM_RANGE,
    TOP_K,
)
from vector_store import LocalVectorIndex


class CharRetriever:
    """保留 V1 字符检索实现，并明确命名为 char_baseline。"""

    name = "char_baseline"

    def __init__(
        self,
        top_k: int = TOP_K,
        index: LocalVectorIndex | None = None,
    ) -> None:
        self.top_k = top_k
        self.index = index or LocalVectorIndex(
                CHUNKS_FILE,
                INDEX_METADATA_FILE,
                HASH_DIMENSIONS,
                NGRAM_RANGE,
            )
        self.index.load()

    def retrieve(self, question: str) -> List[Dict[str, Any]]:
        return self.index.query(question, self.top_k)


# 兼容 V1 代码中的原类名。
Retriever = CharRetriever
