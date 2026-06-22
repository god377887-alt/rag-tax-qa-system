"""真实本地 SentenceTransformer Embedding Provider。"""

from typing import List, Sequence

from config import EMBEDDING_MODEL_PATH


class EmbeddingProvider:
    """加载 BGE 模型并生成归一化 embedding；不调用在线推理 API。"""

    def __init__(
        self,
        model_path: str = str(EMBEDDING_MODEL_PATH),
        local_files_only: bool = True,
    ) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "缺少 sentence-transformers，请在当前项目 .venv 中安装 requirements.txt。"
            ) from exc
        self.model_path = model_path
        self.model = SentenceTransformer(
            model_path,
            local_files_only=local_files_only,
        )

    def embed_documents(self, texts: Sequence[str]) -> List[List[float]]:
        return self._encode(list(texts))

    def embed_query(self, text: str) -> List[float]:
        return self._encode([text])[0]

    def _encode(self, texts: List[str]) -> List[List[float]]:
        vectors = self.model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return vectors.tolist()
