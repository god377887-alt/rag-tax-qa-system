"""跨进程可复现的字符 n-gram 稀疏哈希与余弦相似度。"""

import hashlib
import math
import re
from collections import Counter
from typing import Dict, Iterable, Tuple


SparseVector = Dict[int, int]


def normalize_text(text: str) -> str:
    """统一大小写与空白，保留中文和可区分的标点。"""
    return re.sub(r"\s+", "", text.lower())


def character_ngrams(text: str, ngram_range: Tuple[int, int]) -> Iterable[str]:
    normalized = normalize_text(text)
    minimum, maximum = ngram_range
    for size in range(minimum, maximum + 1):
        for index in range(max(0, len(normalized) - size + 1)):
            yield normalized[index : index + size]


def vectorize(
    text: str,
    dimensions: int,
    ngram_range: Tuple[int, int],
) -> SparseVector:
    """使用 hashlib.blake2b 将 n-gram 稳定映射到固定维度。"""
    counts: Counter[int] = Counter()
    for ngram in character_ngrams(text, ngram_range):
        digest = hashlib.blake2b(ngram.encode("utf-8"), digest_size=8).digest()
        bucket = int.from_bytes(digest, byteorder="big", signed=False) % dimensions
        counts[bucket] += 1
    return dict(counts)


def vector_norm(vector: SparseVector) -> float:
    return math.sqrt(sum(value * value for value in vector.values()))


def cosine_similarity(
    left: SparseVector,
    right: SparseVector,
    left_norm: float | None = None,
    right_norm: float | None = None,
) -> float:
    """计算两个稀疏计数向量的余弦相似度。"""
    left_norm = vector_norm(left) if left_norm is None else left_norm
    right_norm = vector_norm(right) if right_norm is None else right_norm
    if left_norm == 0 or right_norm == 0:
        return 0.0
    smaller, larger = (left, right) if len(left) <= len(right) else (right, left)
    dot_product = sum(value * larger.get(index, 0) for index, value in smaller.items())
    return dot_product / (left_norm * right_norm)

