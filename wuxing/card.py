"""分享图渲染：把一次读数画成可保存/转发的 PNG。

独立于 Streamlit，便于在没有界面上下文时单测与批量生成。
字体缺失时返回 None，由调用方降级，不抛异常。
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ACCENT = "#B4532A"
INK = "#2B2320"
MUTED = "#8A7B69"
LINE = "#E5DCCB"
PAPER = "#FFFDF8"
CANVAS = "#FCFAF6"
GOLD = "#C9A227"

# (常规体, 粗体) 候选；覆盖 Windows / macOS / Linux(容器)
FONT_CANDIDATES: tuple[tuple[str, str], ...] = (
    (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc"),
    (r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\simhei.ttf"),
    ("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/PingFang.ttc"),
    (
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ),
    (
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    ),
)


def font_pair() -> tuple[str, str] | None:
    """返回 (常规, 粗体) 字体路径；找不到中文字体时返回 None。"""
    for regular, bold in FONT_CANDIDATES:
        if Path(regular).exists():
            return regular, bold if Path(bold).exists() else regular
    return None


def _center(draw: ImageDraw.ImageDraw, width: int, y: int, text: str, font, fill: str) -> None:
    draw.text(((width - draw.textlength(text, font=font)) / 2, y), text, font=font, fill=fill)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: float) -> list[str]:
    lines, current = [], ""
    for char in text:
        if draw.textlength(current + char, font=font) <= max_width:
            current += char
        else:
            lines.append(current)
            current = char
    if current:
        lines.append(current)
    return lines


def render_card(
    *,
    day_iso: str,
    ganzhi: str,
    direction: str,
    target: str,
    primary: int,
    secondary: str,
    letter: str,
    version: str = "v1.2",
) -> bytes | None:
    """绘制 720×1000 分享图，返回 PNG 字节；无中文字体时返回 None。"""
    fonts = font_pair()
    if fonts is None:
        return None
    regular, bold = fonts

    width, height = 720, 1000
    img = Image.new("RGB", (width, height), CANVAS)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [32, 32, width - 32, height - 32], radius=26, fill=PAPER, outline=LINE, width=2
    )

    f_title = ImageFont.truetype(regular, 30)
    f_date = ImageFont.truetype(regular, 24)
    f_label = ImageFont.truetype(regular, 20)
    f_huge = ImageFont.truetype(bold, 176)
    f_mid = ImageFont.truetype(bold, 34)
    f_small = ImageFont.truetype(regular, 17)
    f_tiny = ImageFont.truetype(regular, 15)

    _center(draw, width, 88, "蒙卦 · 今日干支参考", f_title, INK)
    draw.line([(96, 142), (width - 96, 142)], fill=LINE, width=2)
    _center(draw, width, 168, f"{day_iso}　{ganzhi}日", f_date, MUTED)

    _center(draw, width, 244, "主数字", f_label, MUTED)
    _center(draw, width, 282, str(primary), f_huge, ACCENT)

    _center(draw, width, 512, f"次数字 {secondary}" if secondary else "次数字 —", f_mid, INK)
    _center(draw, width, 590, f"{direction} · {target}", f_mid, INK)
    _center(draw, width, 662, f"参考字母 {letter}", f_mid, INK)

    draw.line([(96, 748), (width - 96, 748)], fill=LINE, width=2)

    y = 772
    for line in _wrap(draw, "按干支纪日与五行生克的固定规则生成，属传统文化体验", f_small, width - 200):
        _center(draw, width, y, line, f_small, MUTED)
        y += 26

    y = 856
    for line in _wrap(draw, "仅供娱乐参考，不构成医疗、投资、法律、考试等任何决策建议", f_tiny, width - 200):
        _center(draw, width, y, line, f_tiny, MUTED)
        y += 22

    _center(draw, width, 916, f"规则版本 {version}", f_tiny, MUTED)

    buffer = io.BytesIO()
    img.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
