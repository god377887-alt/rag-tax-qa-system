"""使用显式本地 embedding 的 Chroma 持久化存储层。"""

from pathlib import Path
from typing import Any, Dict, List, Sequence

from config import CHROMA_COLLECTION_NAME, CHROMA_DB_DIR, EMBEDDING_MODEL_ID
from embedding_provider import EmbeddingProvider


class ChromaStore:
    """重建并查询本地 Chroma collection，不使用默认 embedding function。"""

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        persist_directory: Path = CHROMA_DB_DIR,
        collection_name: str = CHROMA_COLLECTION_NAME,
    ) -> None:
        try:
            import chromadb
        except ImportError as exc:
            raise RuntimeError(
                "缺少 chromadb，请在当前项目 .venv 中安装 requirements.txt。"
            ) from exc
        self.embedding_provider = embedding_provider
        self.persist_directory = Path(persist_directory)
        self.collection_name = collection_name
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.persist_directory))
        self.collection = self._get_or_create_collection()

    def _get_or_create_collection(self):
        return self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={
                "hnsw:space": "cosine",
                "embedding_model": EMBEDDING_MODEL_ID,
                "pipeline": "chroma_embedding",
            },
            embedding_function=None,
        )

    def rebuild(self, chunks: Sequence[Dict[str, Any]]) -> int:
        """安全重建 collection；重复运行不会累积重复 chunk。"""
        try:
            self.client.delete_collection(self.collection_name)
        except Exception:
            # collection 首次构建时可能不存在；随后统一创建。
            pass
        self.collection = self._get_or_create_collection()

        ids: List[str] = []
        documents: List[str] = []
        metadatas: List[Dict[str, Any]] = []
        source_positions: Dict[str, int] = {}
        for chunk in chunks:
            source_id = str(chunk["source_id"])
            source_positions[source_id] = source_positions.get(source_id, 0) + 1
            ids.append(str(chunk["chunk_id"]))
            documents.append(str(chunk["text"]))
            metadatas.append(
                {
                    "source_id": source_id,
                    "source_title": str(chunk["source_title"]),
                    "section_title": str(chunk["section_title"]),
                    "source_file": str(chunk.get("source_file", "")),
                    "chunk_index": source_positions[source_id],
                }
            )
        embeddings = self.embedding_provider.embed_documents(documents)
        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )
        return self.collection.count()

    def query(self, question: str, top_k: int) -> List[Dict[str, Any]]:
        count = self.collection.count()
        if count == 0:
            raise RuntimeError("Chroma collection 为空，请先构建索引。")
        result = self.collection.query(
            query_embeddings=[self.embedding_provider.embed_query(question)],
            n_results=min(top_k, count),
            include=["documents", "metadatas", "distances"],
        )
        rows: List[Dict[str, Any]] = []
        for rank, (chunk_id, text, metadata, distance) in enumerate(
            zip(
                result["ids"][0],
                result["documents"][0],
                result["metadatas"][0],
                result["distances"][0],
            ),
            start=1,
        ):
            distance_value = float(distance)
            rows.append(
                {
                    "rank": rank,
                    "chunk_id": chunk_id,
                    "source_id": metadata["source_id"],
                    "source_title": metadata["source_title"],
                    "section_title": metadata["section_title"],
                    "chunk_index": int(metadata["chunk_index"]),
                    "text": text,
                    "distance": round(distance_value, 6),
                    "score": round(1.0 - distance_value, 6),
                }
            )
        return rows

    def count(self) -> int:
        return self.collection.count()

    def close(self) -> None:
        """释放 Chroma 客户端资源，便于 Windows 清理持久化目录。"""
        self.client.close()
