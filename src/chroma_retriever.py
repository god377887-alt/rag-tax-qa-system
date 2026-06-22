"""真实本地 BGE Embedding + Chroma Top-K 检索器。"""

from typing import Any, Dict, List

from chroma_store import ChromaStore
from config import TOP_K


class ChromaRetriever:
    name = "chroma_embedding"

    def __init__(self, store: ChromaStore, top_k: int = TOP_K) -> None:
        self.store = store
        self.top_k = top_k

    def retrieve(self, question: str) -> List[Dict[str, Any]]:
        return self.store.query(question, self.top_k)
