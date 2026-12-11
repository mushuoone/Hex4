"""数据模型：四柱、命盘、一次完整读数。

全部使用不可变 dataclass，便于缓存、比较与单测断言。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .constants import GAN_WUXING, ZHI_WUXING


@dataclass(frozen=True)
class Pillar:
    """一柱：天干 + 地支。"""

    label: str  # 年柱 / 月柱 / 日柱 / 时柱
    gan: str
    zhi: str

    @property
    def text(self) -> str:
        return f"{self.gan}{self.zhi}"

    @property
    def gan_wuxing(self) -> str:
        return GAN_WUXING[self.gan]

    @property
    def zhi_wuxing(self) -> str:
        return ZHI_WUXING[self.zhi]


@dataclass(frozen=True)
class Chart:
    """命盘：四柱（或三柱）与由此得到的五行结构。"""

    pillars: tuple[Pillar, ...]
    day_master_gan: str  # 日主天干
    day_master_wuxing: str  # 日主五行
    counts: dict[str, int]  # 五行计数（天干 + 地支本气）
    total: int  # 参与统计的字数（8 或 6）
    support: int  # 帮身力量：比劫 + 印
    drain: int  # 耗身力量：食伤 + 财 + 官杀
    strength: str  # 身强 / 身弱 / 中和
    lacking: tuple[str, ...]  # 数量最少的五行（可能并列）
    hour_known: bool

    @property
    def day_pillar(self) -> Pillar:
        return self.pillars[2]

    @property
    def distribution_text(self) -> str:
        return "、".join(f"{wx}{n}" for wx, n in self.counts.items())


@dataclass(frozen=True)
class Reading:
    """一次完整读数：今日环境 → 取用方向 → 数字与字母。"""

    day: date
    day_gan: str
    day_zhi: str
    day_gan_wuxing: str
    day_zhi_wuxing: str
    mode: str  # 「命盘＋当日」或「仅当日」
    chart: Chart | None
    direction: str  # 补 / 泄 / 调 / 顺日
    direction_reason: str
    target_wuxing: str
    candidate_wuxings: tuple[str, ...]
    primary_num: int
    secondary_num: int | None
    letter: str
    steps: tuple[str, ...]

    @property
    def day_ganzhi(self) -> str:
        return f"{self.day_gan}{self.day_zhi}"

    @property
    def target_nums(self) -> tuple[int, ...]:
        return (self.primary_num,) if self.secondary_num is None else (
            self.primary_num,
            self.secondary_num,
        )
