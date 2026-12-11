"""排盘层：把公历日期交给 lunar_python，转成四柱与五行结构。

本层是整个项目唯一依赖第三方库的地方；其余模块只吃本层产出，
因此替换排盘引擎（例如改用自研历法）时不必改动规则层与界面层。
"""

from __future__ import annotations

from datetime import date

from .constants import SHENG_INV, WUXING_ORDER
from .models import Chart, Pillar

# 「今日」基准时刻取当日正午：正午一定落在当日日柱内，
# 不会像 23 时后那样触发「晚子时是否换日」的分歧。
SAFE_HOUR = 12

# 时支序列：23–01 为子，此后每两小时进一位。
_BRANCH_SEQ = "子丑寅卯辰巳午未申酉戌亥"


def _eight_char(day: date, hour: int):
    """取某日某时的八字对象；依赖缺失时给出可操作的报错。"""
    try:
        from lunar_python import Solar
    except ImportError as exc:  # pragma: no cover - 仅在未装依赖时触发
        raise RuntimeError(
            "缺少依赖 lunar_python，请先执行：pip install -r requirements.txt"
        ) from exc

    solar = Solar.fromYmdHms(day.year, day.month, day.day, hour, 0, 0)
    return solar.getLunar().getEightChar()


def day_ganzhi(day: date) -> tuple[str, str]:
    """返回某日（以正午为界）的日干、日支。"""
    text = _eight_char(day, SAFE_HOUR).getDay()
    return text[0], text[1]


def build_chart(birth: date, hour: int | None) -> Chart:
    """由生日构造命盘。

    hour 为 None 时只用年、月、日三柱（6 字），并在 Chart.hour_known 上标记，
    供界面说明「时柱未纳入」，不做任何插值或猜测。
    """
    ec = _eight_char(birth, SAFE_HOUR if hour is None else hour)

    raw: list[tuple[str, str]] = [
        ("年柱", ec.getYear()),
        ("月柱", ec.getMonth()),
        ("日柱", ec.getDay()),
    ]
    if hour is not None:
        raw.append(("时柱", ec.getTime()))

    pillars = tuple(Pillar(label=label, gan=text[0], zhi=text[1]) for label, text in raw)

    counts = {wx: 0 for wx in WUXING_ORDER}
    for pillar in pillars:
        counts[pillar.gan_wuxing] += 1
        counts[pillar.zhi_wuxing] += 1

    total = sum(counts.values())
    day_master = pillars[2]  # 日柱固定在第三位，与是否有时柱无关
    dm_wx = day_master.gan_wuxing

    support = counts[dm_wx] + counts[SHENG_INV[dm_wx]]
    drain = total - support
    if support > drain:
        strength = "身强"
    elif support < drain:
        strength = "身弱"
    else:
        strength = "中和"

    lowest = min(counts.values())
    lacking = tuple(wx for wx in WUXING_ORDER if counts[wx] == lowest)

    return Chart(
        pillars=pillars,
        day_master_gan=day_master.gan,
        day_master_wuxing=dm_wx,
        counts=counts,
        total=total,
        support=support,
        drain=drain,
        strength=strength,
        lacking=lacking,
        hour_known=hour is not None,
    )


def branch_of_hour(hour: int) -> str:
    """小时数 → 时支，仅用于自检与说明，不参与主流程。"""
    return _BRANCH_SEQ[((hour + 1) // 2) % 12]
