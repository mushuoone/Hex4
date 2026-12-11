"""规则引擎：四柱 + 当日干支 → 取用五行 → 数字与字母。

设计原则：
1. 全部判定为「固定查表 + 简单比较」，无随机数，同输入必得同输出；
2. 每一步都产出中文说明，界面直接渲染，规则对外可审阅；
3. 只描述「取用方向」，不对吉凶、结果好坏作任何断言。

已知简化（界面需一并披露）：
- 强弱按字数比较（比劫 + 印 对 其余五类），未引入月令旺衰；
- 地支只取本气，不展开藏干；
- 未做真太阳时校正。
"""

from __future__ import annotations

from datetime import date

from .bazi import build_chart, day_ganzhi
from .constants import (
    GAN_WUXING,
    KE,
    KE_INV,
    LETTER_WUXING,
    SHENG,
    SHENG_INV,
    WUXING_LETTER,
    WUXING_NUMS,
    WUXING_ORDER,
    ZHI_WUXING,
)
from .models import Chart, Reading

_STRENGTH_REASON = {
    "身弱": "身弱宜扶，取印（生我）与比劫（同我）为用，先补源头再补同类",
    "身强": "身强宜泄，取食伤（我生）、财（我克）、官杀（克我）为用，使气有所出",
    "中和": "中和之局无明显偏枯，按原局最缺者取用",
}


def _affinity(target: str, source: str) -> int:
    """当日之气（source）对候选五行（target）的作用：2 相得、1 相泄、0 相克。"""
    if target == source:
        return 2
    if SHENG[source] == target:  # 今日之气生候选，为助
        return 2
    if SHENG[target] == source:  # 候选泄于今日，为耗
        return 1
    return 0


def _relation(target: str, day_master: str) -> str:
    """候选五行相对日主的十神关系，仅用于文案。"""
    if target == day_master:
        return "比劫（同我）"
    if SHENG[target] == day_master:
        return "印（生我）"
    if SHENG[day_master] == target:
        return "食伤（我生）"
    if KE[day_master] == target:
        return "财（我克）"
    return "官杀（克我）"


def _candidates(chart: Chart) -> tuple[str, ...]:
    """按身强弱给出候选用神集合（有序，用作并列时的兜底顺序）。"""
    dm = chart.day_master_wuxing
    if chart.strength == "身强":
        return (SHENG[dm], KE[dm], KE_INV[dm])  # 食伤 / 财 / 官杀
    return (SHENG_INV[dm], dm)  # 印 / 比劫


def _pair_phrase(target: str, gan: str, gan_wx: str, zhi: str, zhi_wx: str) -> str:
    """描述候选五行与当日干支的作用关系。"""
    if target == gan_wx:
        head = f"天干{gan}属{gan_wx}，与{target}同气"
    elif SHENG[gan_wx] == target:
        head = f"天干{gan}属{gan_wx}，{gan_wx}生{target}"
    elif SHENG[target] == gan_wx:
        head = f"天干{gan}属{gan_wx}，{target}生{gan_wx}而气泄"
    else:
        head = f"天干{gan}属{gan_wx}，与{target}相克"

    if target == zhi_wx:
        tail = f"地支{zhi}属{zhi_wx}，与之同气"
    elif SHENG[zhi_wx] == target:
        tail = f"地支{zhi}属{zhi_wx}，{zhi_wx}生之"
    elif SHENG[target] == zhi_wx:
        tail = f"地支{zhi}属{zhi_wx}，被其盗泄"
    else:
        tail = f"地支{zhi}属{zhi_wx}，与之相克"

    return f"{head}；{tail}"


def build_reading(*, birth: date | None, hour: int | None, day: date) -> Reading:
    """主入口：任何输入组合都返回一个完整、可解释的 Reading。"""
    gan, zhi = day_ganzhi(day)
    gan_wx, zhi_wx = GAN_WUXING[gan], ZHI_WUXING[zhi]

    # 当日之气打分：天干为主（权重 3），地支为辅（权重 1）
    score = {
        wx: 3 * _affinity(wx, gan_wx) + _affinity(wx, zhi_wx) for wx in WUXING_ORDER
    }

    steps: list[str] = []

    if birth is None:
        chart = None
        candidates: tuple[str, ...] = (gan_wx,)
        target = gan_wx
        direction = "顺日"
        direction_reason = "无命盘可依，顺当日天干之气取用"
        steps.append("未提供出生信息：跳过命盘，直接按今日干支取用，不做任何个人化推断。")
    else:
        chart = build_chart(birth, hour)
        direction = "调" if chart.strength == "中和" else ("补" if chart.strength == "身弱" else "泄")
        direction_reason = _STRENGTH_REASON[chart.strength]
        candidates = _candidates(chart)

        pillar_text = "　".join(f"{p.label}{p.text}" for p in chart.pillars)
        note = "" if chart.hour_known else "（出生时辰未提供，时柱不纳入统计，按 6 字计）"
        steps.append(f"四柱：{pillar_text}{note}")
        steps.append(
            f"日主为{chart.day_master_gan}（{chart.day_master_wuxing}）。"
            f"帮身 {chart.support} 字、耗身 {chart.drain} 字，判为「{chart.strength}」。"
        )
        steps.append(
            f"五行分布：{chart.distribution_text}；最少者为{'、'.join(chart.lacking)}。"
        )

        if chart.strength == "中和":
            # 中和之局以平衡为先：先比数量，数量相同再比当日之气
            ranked = sorted(
                WUXING_ORDER,
                key=lambda wx: (chart.counts[wx], -score[wx], WUXING_ORDER.index(wx)),
            )
        else:
            ranked = sorted(
                candidates,
                key=lambda wx: (-score[wx], chart.counts[wx], WUXING_ORDER.index(wx)),
            )
        target = ranked[0]

        candidate_text = "、".join(f"{wx}·{_relation(wx, chart.day_master_wuxing)}" for wx in candidates)
        steps.append(f"取用方向「{direction}」：{direction_reason}。候选五行：{candidate_text}。")

    steps.append(f"今日干支 {gan}{zhi}：{_pair_phrase(target, gan, gan_wx, zhi, zhi_wx)}。")

    if chart is not None:
        tied = [wx for wx in candidates if score[wx] == score[target] and wx != target]
        if tied:
            steps.append(
                f"候选中{'、'.join(tied)}与{target}得分相同，按原局数量取更少者，故定为{target}。"
            )

    nums = WUXING_NUMS[target]
    # 生数（1–5）与成数（6–9）：当日之气助用神则取成数，受制或泄则取生数。
    # 这是本工具唯一的「逐日变化」来源，规则固定、可复述，不引入随机。
    if len(nums) == 1:
        primary, secondary = nums[0], None
        order_note = "土只有一数 5，无生数成数之分"
    else:
        sheng, cheng = nums
        if target == gan_wx or SHENG[gan_wx] == target:
            primary, secondary = cheng, sheng
            order_note = f"今日天干{gan_wx}气助{target}，主取成数 {cheng}，次取生数 {sheng}"
        else:
            primary, secondary = sheng, cheng
            order_note = f"今日天干{gan_wx}气不助{target}，主取生数 {sheng}，次取成数 {cheng}"
    letter = WUXING_LETTER[target]

    letter_note = "（土在 a–d 中无对应字母，按「火生土」取 b）" if target == "土" else ""
    steps.append(f"数字取法：{order_note}。")
    steps.append(
        f"取用五行定为「{target}」：数字 {primary}"
        + (f"/{secondary}" if secondary is not None else "")
        + f"，字母 {letter.upper()}（{LETTER_WUXING[letter]}）{letter_note}。"
    )

    return Reading(
        day=day,
        day_gan=gan,
        day_zhi=zhi,
        day_gan_wuxing=gan_wx,
        day_zhi_wuxing=zhi_wx,
        mode="命盘＋当日" if chart is not None else "仅当日",
        chart=chart,
        direction=direction,
        direction_reason=direction_reason,
        target_wuxing=target,
        candidate_wuxings=tuple(candidates),
        primary_num=primary,
        secondary_num=secondary,
        letter=letter,
        steps=tuple(steps),
    )
