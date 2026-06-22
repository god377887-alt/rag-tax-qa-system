"""模板化来源约束回答与保守拒答。"""

import re
from typing import Any, Dict, List

from config import DISCLAIMER, MIN_RETRIEVAL_SCORE


OUT_OF_SCOPE_KEYWORDS = {
    "股票",
    "股价",
    "天气",
    "疾病",
    "诊断",
    "治疗",
    "诉讼",
    "胜诉",
    "投资建议",
}


class Answerer:
    """Baseline V1 始终使用 template_grounded，不调用外部模型。"""

    def answer(self, question: str, retrieved: List[Dict[str, Any]]) -> Dict[str, Any]:
        refusal_reason = self._refusal_reason(question, retrieved)
        audit_chunks = [_public_chunk(item) for item in retrieved]
        if refusal_reason:
            return {
                "answer": (
                    "当前演示知识库没有足够依据回答该问题。请补充明确的事项、材料与流程背景，"
                    "或向具备资质的税务、法律、会计专业人员核验。"
                ),
                "source_ids": [],
                "source_titles": [],
                "retrieved_chunks": audit_chunks,
                "citation_text": "",
                "answer_mode": "template_grounded",
                "refusal_reason": refusal_reason,
                "disclaimer": DISCLAIMER,
            }

        selected = _select_distinct_sources(retrieved, maximum=3)
        source_ids = [item["source_id"] for item in selected]
        source_titles = [item["source_title"] for item in selected]
        answer_lines = [
            f"依据[{item['source_id']}]《{item['source_title']}》{item['section_title']}："
            f"{_clean_excerpt(item['text'])}"
            for item in selected
        ]
        return {
            "answer": "\n".join(answer_lines),
            "source_ids": source_ids,
            "source_titles": source_titles,
            "retrieved_chunks": audit_chunks,
            "citation_text": "；".join(
                f"[{item['source_id']}] {item['source_title']}" for item in selected
            ),
            "answer_mode": "template_grounded",
            "refusal_reason": "",
            "disclaimer": DISCLAIMER,
        }

    def _refusal_reason(
        self, question: str, retrieved: List[Dict[str, Any]]
    ) -> str:
        normalized = re.sub(r"\s+", "", question)
        if any(keyword in normalized for keyword in OUT_OF_SCOPE_KEYWORDS):
            return "问题超出演示财税资料范围。"
        vague_markers = ["这个", "那个", "怎么办", "怎么处理", "怎么走"]
        if len(normalized) <= 12 and any(marker in normalized for marker in vague_markers):
            return "问题缺少可定位的事项、材料或流程背景。"
        if not retrieved:
            return "未检索到演示资料片段。"
        if retrieved[0]["score"] < MIN_RETRIEVAL_SCORE:
            return "检索分数低于本地 Baseline 阈值。"
        return ""


def _public_chunk(item: Dict[str, Any]) -> Dict[str, Any]:
    chunk = {
        "rank": item["rank"],
        "chunk_id": item["chunk_id"],
        "source_id": item["source_id"],
        "source_title": item["source_title"],
        "section_title": item["section_title"],
        "score": item["score"],
        "text": item["text"],
    }
    if "distance" in item:
        chunk["distance"] = item["distance"]
    if "chunk_index" in item:
        chunk["chunk_index"] = item["chunk_index"]
    return chunk


def _select_distinct_sources(
    retrieved: List[Dict[str, Any]], maximum: int
) -> List[Dict[str, Any]]:
    selected = []
    seen = set()
    for item in retrieved:
        if item["source_id"] in seen:
            continue
        seen.add(item["source_id"])
        selected.append(item)
        if len(selected) >= maximum:
            break
    return selected


def _clean_excerpt(text: str, maximum: int = 220) -> str:
    cleaned = re.sub(r"\s+", "", text).strip()
    if len(cleaned) > maximum:
        cleaned = cleaned[:maximum].rstrip("，；") + "……"
    if cleaned and cleaned[-1] not in "。！？":
        cleaned += "。"
    return cleaned
