"""使用标准库直接生成带标题、坐标、数值和免责声明的 SVG 柱状图。"""

from html import escape
from pathlib import Path
from typing import Dict, List


COLORS = ["#2563EB", "#0F766E", "#D97706"]


def write_grouped_bar_chart(
    output_file: Path,
    title: str,
    categories: List[str],
    series: Dict[str, List[float]],
    disclaimer: str,
) -> None:
    width, height = 1200, 720
    left, right, top, bottom = 100, 50, 90, 180
    plot_width = width - left - right
    plot_height = height - top - bottom
    group_width = plot_width / max(1, len(categories))
    series_count = max(1, len(series))
    bar_width = min(55, group_width * 0.7 / series_count)
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
        f'<text x="{width / 2}" y="42" text-anchor="middle" font-family="Microsoft YaHei,SimHei,sans-serif" font-size="24" font-weight="600">{escape(title)}</text>',
    ]
    for tick in range(5):
        value = tick / 4
        y = top + plot_height * (1 - value)
        elements.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="#E5E7EB" stroke-width="1"/>'
        )
        elements.append(
            f'<text x="{left-12}" y="{y+5:.1f}" text-anchor="end" font-family="sans-serif" font-size="13" fill="#374151">{value:.0%}</text>'
        )
    elements.extend(
        [
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_height}" stroke="#111827" stroke-width="1.5"/>',
            f'<line x1="{left}" y1="{top+plot_height}" x2="{width-right}" y2="{top+plot_height}" stroke="#111827" stroke-width="1.5"/>',
        ]
    )
    for category_index, category in enumerate(categories):
        center = left + group_width * (category_index + 0.5)
        elements.append(
            f'<text x="{center:.1f}" y="{top+plot_height+32}" text-anchor="middle" font-family="Microsoft YaHei,SimHei,sans-serif" font-size="14" fill="#111827">{escape(category)}</text>'
        )
    for series_index, (series_name, values) in enumerate(series.items()):
        color = COLORS[series_index % len(COLORS)]
        for category_index, value in enumerate(values):
            bounded = max(0.0, min(1.0, float(value)))
            center = left + group_width * (category_index + 0.5)
            total_width = bar_width * series_count
            x = center - total_width / 2 + series_index * bar_width
            bar_height = bounded * plot_height
            y = top + plot_height - bar_height
            elements.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width-5:.1f}" height="{bar_height:.1f}" fill="{color}" rx="2"/>'
            )
            elements.append(
                f'<text x="{x+(bar_width-5)/2:.1f}" y="{max(top+14, y-7):.1f}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#111827">{bounded:.0%}</text>'
            )
        legend_x = left + series_index * 190
        legend_y = height - 90
        elements.append(
            f'<rect x="{legend_x}" y="{legend_y-13}" width="16" height="16" fill="{color}"/>'
        )
        elements.append(
            f'<text x="{legend_x+24}" y="{legend_y}" font-family="Microsoft YaHei,SimHei,sans-serif" font-size="14">{escape(series_name)}</text>'
        )
    footer_lines = _wrap_text(disclaimer, 54)
    for index, line in enumerate(footer_lines):
        elements.append(
            f'<text x="{width/2}" y="{height-42+index*18}" text-anchor="middle" font-family="Microsoft YaHei,SimHei,sans-serif" font-size="12" fill="#B91C1C">{escape(line)}</text>'
        )
    elements.append("</svg>")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text("\n".join(elements), encoding="utf-8")


def _wrap_text(text: str, length: int) -> List[str]:
    return [text[index : index + length] for index in range(0, len(text), length)]

