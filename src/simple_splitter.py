"""使用标准库按 Markdown 标题、段落和字符长度切分文档。"""

import re
from pathlib import Path
from typing import Dict, List


SOURCE_ID_PATTERN = re.compile(r"^source_id:\s*(.+)$", re.MULTILINE)
TITLE_PATTERN = re.compile(r"^title:\s*(.+)$", re.MULTILINE)
HEADING_PATTERN = re.compile(r"^(#{2,3})\s+(.+)$")


def split_markdown_document(
    path: Path,
    required_disclaimer: str,
    max_chars: int = 420,
) -> List[Dict[str, str]]:
    """将一份 Markdown 转为包含完整来源字段的 chunk 列表。"""
    content = path.read_text(encoding="utf-8")
    if required_disclaimer not in content:
        raise ValueError(f"演示资料缺少免责声明：{path.name}")
    source_match = SOURCE_ID_PATTERN.search(content)
    title_match = TITLE_PATTERN.search(content)
    if not source_match or not title_match:
        raise ValueError(f"演示资料缺少 source_id 或 title：{path.name}")

    source_id = source_match.group(1).strip()
    source_title = title_match.group(1).strip()
    sections = _collect_sections(content)
    chunks: List[Dict[str, str]] = []
    chunk_number = 0
    for section_title, section_text in sections:
        for piece in _split_text(section_text, max_chars=max_chars):
            if not piece:
                continue
            chunk_number += 1
            chunks.append(
                {
                    "chunk_id": f"{source_id}::chunk-{chunk_number:02d}",
                    "source_id": source_id,
                    "source_title": source_title,
                    "section_title": section_title,
                    "text": piece,
                    "source_file": path.name,
                }
            )
    return chunks


def _collect_sections(content: str) -> List[tuple[str, str]]:
    """识别二、三级标题，并过滤文档元数据行。"""
    sections: List[tuple[str, str]] = []
    current_title = "文档说明"
    current_lines: List[str] = []

    def flush() -> None:
        text = "\n".join(current_lines).strip()
        if text:
            sections.append((current_title, text))

    for raw_line in content.splitlines():
        line = raw_line.strip()
        heading = HEADING_PATTERN.match(line)
        if heading:
            flush()
            current_title = heading.group(2).strip()
            current_lines = []
            continue
        if not line or line.startswith("# ⚠️"):
            continue
        if line.startswith("source_id:") or line.startswith("title:"):
            continue
        current_lines.append(line)
    flush()
    return sections


def _split_text(text: str, max_chars: int) -> List[str]:
    """优先按段落和中文句末切分，超长句才使用固定窗口。"""
    units = [unit.strip() for unit in re.split(r"(?<=[。！？；])|\n+", text) if unit.strip()]
    pieces: List[str] = []
    buffer = ""
    for unit in units:
        if len(unit) > max_chars:
            if buffer:
                pieces.append(buffer)
                buffer = ""
            pieces.extend(unit[index : index + max_chars] for index in range(0, len(unit), max_chars))
            continue
        candidate = unit if not buffer else f"{buffer}{unit}"
        if len(candidate) <= max_chars:
            buffer = candidate
        else:
            pieces.append(buffer)
            buffer = unit
    if buffer:
        pieces.append(buffer)
    return pieces

