"""规则引擎自检。直接运行即可：python tests/test_engine.py

不依赖 pytest，但函数以 test_ 命名，也可被 pytest 直接收集。
断言聚焦「日柱连续性、时柱五鼠遁、映射完备性、输出不变量」四类，
不依赖任何需要人工核对的固定干支答案包。
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from wuxing.bazi import _eight_char, branch_of_hour, build_chart, day_ganzhi
from wuxing.constants import (
    GAN,
    GAN_WUXING,
    KE,
    LETTER_WUXING,
    NUM_WUXING,
    SHENG,
    WUXING_LETTER,
    WUXING_NUMS,
    WUXING_ORDER,
    ZHI,
    ZHI_WUXING,
)
from wuxing.rules import build_reading

BASE = date(2000, 1, 1)
SPAN = 400


def _days() -> list[date]:
    return [BASE + timedelta(days=i) for i in range(SPAN)]


def test_tables_are_complete() -> None:
    assert len(GAN) == 10 and len(ZHI) == 12
    assert set(GAN_WUXING) == set(GAN)
    assert set(ZHI_WUXING) == set(ZHI)
    assert set(WUXING_NUMS) == set(WUXING_ORDER)
    for wx, nums in WUXING_NUMS.items():
        for n in nums:
            assert NUM_WUXING[n] == wx, f"数字 {n} 的五行与 {wx} 不一致"
    assert set(WUXING_LETTER) == set(WUXING_ORDER)
    assert set(LETTER_WUXING.values()) <= {"水", "火", "木", "金"}
    # 生克表自洽：每个五行都有唯一的生、克、被生、被克对象
    for wx in WUXING_ORDER:
        assert SHENG[wx] != wx and KE[wx] != wx
    assert sorted(SHENG.values()) == sorted(WUXING_ORDER)
    assert sorted(KE.values()) == sorted(WUXING_ORDER)


def test_day_pillar_is_continuous() -> None:
    """60 甲子连续性：相邻两日的日柱下标应恰好 +1（模 60）。"""
    def index_of(d: date) -> int:
        gan, zhi = day_ganzhi(d)
        return _crc(gan, zhi)

    prev = index_of(BASE)
    for d in _days()[1:]:
        cur = index_of(d)
        assert cur == (prev + 1) % 60, f"{d} 日柱不连续：{prev} → {cur}"
        prev = cur


def _crc(gan: str, zhi: str) -> int:
    g, z = GAN.index(gan), ZHI.index(zhi)
    for i in range(60):
        if i % 10 == g and i % 12 == z:
            return i
    raise AssertionError(f"{gan}{zhi} 不在 60 甲子内")


def test_hour_pillar_follows_wu_shu_dun() -> None:
    """时柱五鼠遁：时干下标 =（日干下标 × 2 + 时支下标）mod 10。"""
    by_gan: dict[str, date] = {}
    for d in _days():
        gan, _ = day_ganzhi(d)
        by_gan.setdefault(gan, d)
    assert len(by_gan) == 10, "400 天内应覆盖全部 10 个日干"

    for gan, d in by_gan.items():
        for branch_index in range(12):
            hour = branch_index * 2
            assert branch_of_hour(hour) == ZHI[branch_index]

            ec = _eight_char(d, hour)
            time_text = ec.getTime()
            expect_gan = GAN[(GAN.index(gan) * 2 + branch_index) % 10]
            assert time_text[0] == expect_gan, (
                f"{d} {gan}日 {ZHI[branch_index]}时应为{expect_gan}，实得{time_text}"
            )
            assert time_text[1] == ZHI[branch_index]


def test_chart_structure() -> None:
    d = date(1995, 8, 20)
    full = build_chart(d, 10)
    assert len(full.pillars) == 4 and full.total == 8 and full.hour_known
    assert full.day_pillar == full.pillars[2]
    assert full.support + full.drain == full.total
    assert full.strength in {"身强", "身弱", "中和"}
    assert set(full.counts) == set(WUXING_ORDER)
    assert sum(full.counts.values()) == 8

    brief = build_chart(d, None)
    assert len(brief.pillars) == 3 and brief.total == 6 and not brief.hour_known
    assert brief.day_pillar == full.day_pillar, "缺时柱不应影响日柱"
    assert brief.day_master_wuxing == full.day_master_wuxing


def test_reading_invariants() -> None:
    """任意输入组合下，读数都必须自洽且说明非空。"""
    for d in _days()[:60]:
        for birth, hour in ((None, None), (date(1995, 8, 20), None), (date(1988, 3, 4), 14)):
            r = build_reading(birth=birth, hour=hour, day=d)
            assert r.day_ganzhi == f"{r.day_gan}{r.day_zhi}"
            assert r.target_wuxing in WUXING_ORDER
            assert r.primary_num in WUXING_NUMS[r.target_wuxing]
            assert NUM_WUXING[r.primary_num] == r.target_wuxing
            if r.secondary_num is not None:
                assert NUM_WUXING[r.secondary_num] == r.target_wuxing
            assert r.letter in LETTER_WUXING or r.target_wuxing == "土"
            assert len(r.steps) >= 3 and all(s.strip() for s in r.steps)
            if birth is None:
                assert r.chart is None and r.mode == "仅当日"
                assert r.target_wuxing == r.day_gan_wuxing
            else:
                assert r.chart is not None and r.mode == "命盘＋当日"
                assert r.target_wuxing in tuple(r.candidate_wuxings) or r.chart.strength == "中和"


def test_output_varies_by_day() -> None:
    """逐日变化检查。

    设计约束：取用五行来自固定的喜用神集合（通常 2–3 个），本身不该天天翻；
    真正逐日变化的是「生数/成数」的取法。因此这里断言：
    五行至少 2 种、主数字至少 3 种，且 60 天里主数字的次日变化不少于 8 次。
    """
    targets, nums, sequence = set(), set(), []
    for d in _days()[:60]:
        r = build_reading(birth=date(1995, 8, 20), hour=10, day=d)
        targets.add(r.target_wuxing)
        nums.add(r.primary_num)
        sequence.append(r.primary_num)
    changes = sum(1 for a, b in zip(sequence, sequence[1:]) if a != b)
    assert len(targets) >= 2, f"取用五行过于单一：{targets}"
    assert len(nums) >= 3, f"主数字过于单一：{nums}"
    assert changes >= 8, f"主数字几乎不随日变化，仅变化 {changes} 次"


def test_reproducible() -> None:
    """同日同输入必须完全一致（无随机、无隐藏状态）。"""
    d = date(2026, 12, 10)
    a = build_reading(birth=date(1992, 5, 6), hour=8, day=d)
    b = build_reading(birth=date(1992, 5, 6), hour=8, day=d)
    assert a == b


def test_boundaries_and_all_hours() -> None:
    """边界与全覆盖：最早可选生日、今天出生，以及 0–23 时全部时辰。"""
    today = date.today()
    for birth, hour in (
        (date(1950, 1, 1), None),
        (date(1950, 1, 1), 0),
        (today, None),
        (today, 23),
    ):
        r = build_reading(birth=birth, hour=hour, day=today)
        assert r.primary_num in range(1, 10)
        assert r.letter in "abcd"
        assert r.steps and all(s.strip() for s in r.steps)

    for hour in range(24):
        chart = build_chart(date(1995, 8, 20), hour)
        assert len(chart.pillars) == 4 and chart.total == 8
        assert chart.pillars[3].zhi == branch_of_hour(hour)


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
            except AssertionError as exc:
                failures += 1
                print(f"[FAIL] {name}: {exc}")
            except Exception as exc:  # noqa: BLE001
                failures += 1
                print(f"[ERROR] {name}: {type(exc).__name__}: {exc}")
            else:
                print(f"[ OK ] {name}")
    print("-" * 48)
    print("全部通过" if failures == 0 else f"失败 {failures} 项")
    sys.exit(1 if failures else 0)
