"""今日五行数字参考 —— Streamlit 界面层。

职责边界：本文件只做「取输入 → 调引擎 → 渲染」，不含任何干支或五行判断，
所有规则都在 wuxing 包内，便于单独测试、替换与合规审阅。

实时能力说明：
Streamlit 本身即为 WebSocket 长连接，服务端每次 rerun 都会把元素树推给前端，
因此无需（也无法）外挂 SSE。本产品的信息增量只有「跨零点换日」一条，
故用 st.fragment(run_every="30s") 做定时重算：页面停留时自动进入新一天，
这是该场景下成本最低、语义最准确的「实时」实现。
"""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta, timezone

import streamlit as st

from wuxing import build_reading
from wuxing.card import render_card
from wuxing.constants import HOUR_OPTIONS, LETTER_WUXING, WUXING_COLOR, WUXING_ORDER
from wuxing.models import Chart, Reading

# 中国无夏令时，固定东八区，避免 Windows 缺 IANA 时区库时的兼容问题
CN_TZ = timezone(timedelta(hours=8))
REFRESH_SECONDS = 30
CARD_VERSION = "v1.2"  # 分享图版式版本，改动 card.py 视觉时同步递增

# 设计令牌：单一强调色（赭石），文字非纯黑，背景为暖纸色
ACCENT = "#B4532A"
INK = "#2B2320"
MUTED = "#8A7B69"
LINE = "#E5DCCB"
PAPER = "#FFFDF8"
CANVAS = "#FCFAF6"


def _today() -> date:
    """始终返回北京时间当天；放在函数内，供定时片段每轮重新取。"""
    return datetime.now(CN_TZ).date()


TODAY = _today()

st.set_page_config(
    page_title="蒙卦 · 今日干支参考",
    page_icon=":material/calendar_today:",
    layout="centered",
    initial_sidebar_state="collapsed",
)

CSS = f"""
<style>
.block-container {{ padding-top: 1.4rem; padding-bottom: 1.6rem; max-width: 760px; }}
h1 {{ font-size: 1.7rem !important; letter-spacing: .01em; margin-bottom: .1rem; }}
.wx-card {{
  border: 1px solid {LINE}; border-radius: 13px; background: {PAPER};
  padding: 11px 14px; height: 100%;
}}
.wx-label {{ font-size: .72rem; color: {MUTED}; letter-spacing: .1em; }}
.wx-value {{ font-size: 1.32rem; font-weight: 700; color: {INK}; margin-top: 2px; }}
.wx-big {{ font-size: 2.55rem; font-weight: 800; color: {ACCENT}; line-height: 1.02; margin-top: 2px; }}
.wx-sub {{ font-size: .74rem; color: {MUTED}; margin-top: 5px; line-height: 1.5; }}
.pillar-row {{
  display: flex; border: 1px solid {LINE}; border-radius: 12px;
  overflow: hidden; background: {PAPER}; margin-bottom: .8rem;
}}
.pillar {{ flex: 1; text-align: center; padding: 10px 4px; border-right: 1px solid #EFE7D8; }}
.pillar:last-child {{ border-right: none; }}
.pillar-label {{ font-size: .7rem; color: {MUTED}; }}
.pillar-text {{ font-size: 1.3rem; font-weight: 700; letter-spacing: .08em; color: {INK}; }}
.pillar-sub {{ font-size: .7rem; color: {MUTED}; }}
.bar-row {{ display: flex; align-items: center; gap: 10px; margin: 7px 0; font-size: .82rem; color: #4A3F33; }}
.bar-key {{ width: 1.2rem; }}
.bar-track {{ flex: 1; display: block; height: 9px; background: #F1EADC; border-radius: 5px; overflow: hidden; }}
.bar-fill {{ display: block; height: 100%; border-radius: 5px; }}
.bar-val {{ width: 1.1rem; text-align: right; color: {MUTED}; }}
.disclaimer {{
  border-left: 3px solid #C9A227; background: #FBF6E9; padding: 11px 14px;
  border-radius: 0 8px 8px 0; font-size: .79rem; color: #5C4F3D; line-height: 1.7;
}}
.live-dot {{
  display: inline-block; width: 7px; height: 7px; border-radius: 50%;
  background: #6E9E6A; margin-right: 6px; vertical-align: middle;
  animation: wx-pulse 2.4s ease-in-out infinite;
}}
@keyframes wx-pulse {{ 0%,100% {{ opacity: .35 }} 50% {{ opacity: 1 }} }}

/* 窄屏：卡片堆叠，避免三列各约 100px 造成数值溢出 */
@media (max-width: 640px) {{
  .block-container {{ padding: 1rem .55rem 1.2rem !important; max-width: 100% !important; }}
  h1 {{ font-size: 1.42rem !important; }}
  .wx-card {{ padding: 9px 11px; border-radius: 11px; }}
  .wx-big {{ font-size: 2rem; }}
  .wx-value {{ font-size: 1.1rem; }}
  .wx-sub {{ font-size: .69rem; }}
  .wx-label {{ font-size: .66rem; }}
  .pillar {{ padding: 8px 2px; }}
  .pillar-text {{ font-size: 1.02rem; letter-spacing: .04em; }}
  .pillar-label, .pillar-sub {{ font-size: .62rem; }}
  .bar-row {{ font-size: .76rem; gap: 7px; }}
  [data-testid="stHorizontalBlock"] {{ flex-wrap: wrap !important; gap: .45rem !important; }}
  [data-testid="stHorizontalBlock"] > div {{ flex: 1 1 100% !important; min-width: 100% !important; }}
}}
@media (prefers-reduced-motion: reduce) {{
  .live-dot {{ animation: none !important; }}
  * {{ transition: none !important; }}
}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------ 缓存与分享图
@st.cache_data(show_spinner=False)
def _reading(day_iso: str, birth_iso: str | None, hour: int | None) -> Reading:
    return build_reading(
        birth=date.fromisoformat(birth_iso) if birth_iso else None,
        hour=hour,
        day=date.fromisoformat(day_iso),
    )


@st.cache_data(show_spinner=False)
def _share_card_png(
    card_version: str,
    day_iso: str,
    ganzhi: str,
    direction: str,
    target: str,
    primary: int,
    secondary: str,
    letter: str,
) -> bytes | None:
    """缓存包装：绘图逻辑在 wuxing.card，与 Streamlit 解耦。

    card_version 参与缓存键——改了 wuxing/card.py 的版式或标题后必须一并升版本号，
    否则当日会命中旧缓存，页面显示上一版设计（实测踩过）。
    """
    return render_card(
        day_iso=day_iso,
        ganzhi=ganzhi,
        direction=direction,
        target=target,
        primary=primary,
        secondary=secondary,
        letter=letter,
        version=card_version,
    )


# ------------------------------------------------------------------ 片段渲染
def _card(label: str, value: str, sub: str = "", big: bool = False) -> str:
    cls = "wx-big" if big else "wx-value"
    sub_html = f'<div class="wx-sub">{sub}</div>' if sub else ""
    return (
        f'<div class="wx-card"><div class="wx-label">{label}</div>'
        f'<div class="{cls}">{value}</div>{sub_html}</div>'
    )


def _pillars_html(chart: Chart) -> str:
    cells = "".join(
        f'<div class="pillar"><div class="pillar-label">{p.label}</div>'
        f'<div class="pillar-text">{p.text}</div>'
        f'<div class="pillar-sub">{p.gan_wuxing}·{p.zhi_wuxing}</div></div>'
        for p in chart.pillars
    )
    return f'<div class="pillar-row">{cells}</div>'


def _bars_html(chart: Chart) -> str:
    rows = []
    for wx in WUXING_ORDER:
        count = chart.counts[wx]
        pct = count / chart.total * 100 if chart.total else 0
        rows.append(
            f'<div class="bar-row"><span class="bar-key">{wx}</span>'
            f'<span class="bar-track"><span class="bar-fill" '
            f'style="width:{pct:.1f}%;background:{WUXING_COLOR[wx]}"></span></span>'
            f'<span class="bar-val">{count}</span></div>'
        )
    return "".join(rows)


# ------------------------------------------------------------------ 页头
st.title("蒙卦")
st.caption(
    "四级四选一 · 今日干支参考。按当日干支与五行生克的固定规则生成，"
    "仅供娱乐与决策去偏，不提高蒙对概率（四选一基准为 25%），不构成应试建议。"
    "页面每 30 秒自动校验日期，跨零点自动切换到新一天。"
)

# ------------------------------------------------------------------ 输入
YEAR_CHOICES = list(range(TODAY.year, 1949, -1))  # 2026 … 1950

with st.container(border=True):
    st.markdown("**基准信息**　可全部留空；留空时只按今日干支给参考，不做个人化推断。")
    use_birth = st.checkbox(
        "计入出生信息（选填）",
        value=False,
        help="不勾选时只按今日干支给参考；勾选后才把命盘纳入「补 / 泄」判断。",
    )
    if use_birth:
        col_year, col_month, col_day = st.columns([1.3, 1, 1])
        birth_year = col_year.selectbox(
            "出生年",
            YEAR_CHOICES,
            index=YEAR_CHOICES.index(2000),
            help="默认 2000 年；列表可滚动或直接键入年份，最早可选 1950。",
        )
        birth_month = col_month.selectbox(
            "出生月", list(range(1, 13)), format_func=lambda m: f"{m} 月"
        )
        birth_day = col_day.selectbox(
            "出生日", list(range(1, 32)), format_func=lambda d: f"{d} 日"
        )
        last_day = calendar.monthrange(birth_year, birth_month)[1]
        if birth_day > last_day:
            st.caption(f"{birth_year} 年 {birth_month} 月只有 {last_day} 天，已按 {last_day} 日计。")
            birth_day = last_day
        birth: date | None = date(birth_year, birth_month, birth_day)
        hour_label = st.selectbox(
            "出生时辰",
            options=[label for label, _ in HOUR_OPTIONS],
            index=0,
            help="不确定就保持「未知」，此时只按年、月、日三柱统计（6 字）。",
        )
    else:
        birth = None
        hour_label = HOUR_OPTIONS[0][0]

    submitted = st.button("生成今日参考", type="primary")

HOUR_BY_LABEL = dict(HOUR_OPTIONS)
LABEL_BY_HOUR = {hour: label for label, hour in HOUR_OPTIONS}

current = {"birth": birth.isoformat() if birth else None, "hour": HOUR_BY_LABEL[hour_label]}
if submitted or "applied" not in st.session_state:
    st.session_state["applied"] = current
applied = st.session_state["applied"]

if applied != current:
    st.info("输入已变更，点击「生成今日参考」后结果才会更新。")


# ------------------------------------------------------------------ 结果（定时片段）
@st.fragment(run_every=f"{REFRESH_SECONDS}s")
def result_panel() -> None:
    today = _today()
    applied_state = st.session_state.get("applied", {"birth": None, "hour": None})

    try:
        reading = _reading(today.isoformat(), applied_state["birth"], applied_state["hour"])
    except RuntimeError as exc:
        st.error(str(exc))
        st.stop()

    checked = datetime.now(CN_TZ).strftime("%H:%M:%S")
    applied_birth = "未填写" if applied_state["birth"] is None else applied_state["birth"]
    st.markdown(
        '<div class="wx-sub" style="margin-bottom:.4rem">'
        '<span class="live-dot"></span>自动刷新中'
        f"　·　最后校验 {checked}"
        f"　·　基于：出生日期 {applied_birth}　出生时辰 {LABEL_BY_HOUR[applied_state['hour']]}"
        f"　·　今日 {today.isoformat()}</div>",
        unsafe_allow_html=True,
    )

    st.divider()

    row1 = st.columns(3)
    with row1[0]:
        st.markdown(
            _card(
                "今日干支",
                reading.day_ganzhi,
                f"天干{reading.day_gan}属{reading.day_gan_wuxing}　地支{reading.day_zhi}属{reading.day_zhi_wuxing}",
            ),
            unsafe_allow_html=True,
        )
    with row1[1]:
        st.markdown(
            _card(
                "取用方向",
                f"{reading.direction} · {reading.target_wuxing}",
                f"{reading.mode} ｜ {'命盘判定' if reading.chart else '未提供命盘'}",
            ),
            unsafe_allow_html=True,
        )
    with row1[2]:
        st.markdown(
            _card("参考字母", reading.letter.upper(), f"对应{LETTER_WUXING[reading.letter]}行"),
            unsafe_allow_html=True,
        )

    row2 = st.columns(2)
    with row2[0]:
        st.markdown(
            _card(
                "主数字",
                str(reading.primary_num),
                f"{reading.target_wuxing}行 · 今日主取",
                big=True,
            ),
            unsafe_allow_html=True,
        )
    with row2[1]:
        secondary_sub = (
            f"{reading.target_wuxing}行 · 备选"
            if reading.secondary_num is not None
            else "该行只有一数，无备选"
        )
        st.markdown(
            _card(
                "次数字",
                "—" if reading.secondary_num is None else str(reading.secondary_num),
                secondary_sub,
                big=True,
            ),
            unsafe_allow_html=True,
        )

    # 文字版
    secondary_part = (
        f"、次数字 {reading.secondary_num}" if reading.secondary_num is not None else ""
    )
    share_text = (
        f"{reading.day.isoformat()}　{reading.day_ganzhi}日　"
        f"{reading.direction} · {reading.target_wuxing}　"
        f"主数字 {reading.primary_num}{secondary_part}　字母 {reading.letter.upper()}"
    )
    st.caption("文字版（右上角图标可复制）")
    st.code(share_text, language=None)

    # 分享图
    png = _share_card_png(
        CARD_VERSION,
        reading.day.isoformat(),
        reading.day_ganzhi,
        reading.direction,
        reading.target_wuxing,
        reading.primary_num,
        "" if reading.secondary_num is None else str(reading.secondary_num),
        reading.letter.upper(),
    )
    if png is not None:
        col_img, col_btn = st.columns([1, 1.2])
        with col_img:
            st.image(png, caption="分享图预览", width=230)
        with col_btn:
            st.write("")
            st.download_button(
                "保存分享图（PNG）",
                data=png,
                file_name=f"hex4-{reading.day.isoformat()}.png",
                mime="image/png",
            )
            st.caption("720×1000，适合微信转发。")
    else:
        st.caption("未找到中文字体，分享图暂不可用（其余功能不受影响）。")

    # 推导过程
    with st.expander("推导过程（可核对每一步）"):
        if reading.chart is None:
            st.markdown(
                '<div class="pillar-row">'
                f'<div class="pillar"><div class="pillar-label">今日天干</div>'
                f'<div class="pillar-text">{reading.day_gan}</div>'
                f'<div class="pillar-sub">{reading.day_gan_wuxing}</div></div>'
                f'<div class="pillar"><div class="pillar-label">今日地支</div>'
                f'<div class="pillar-text">{reading.day_zhi}</div>'
                f'<div class="pillar-sub">{reading.day_zhi_wuxing}</div></div>'
                "</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(_pillars_html(reading.chart), unsafe_allow_html=True)
            st.markdown(_bars_html(reading.chart), unsafe_allow_html=True)
            st.caption(
                f"统计口径：天干 + 地支本气共 {reading.chart.total} 字；"
                f"帮身 {reading.chart.support} 字、耗身 {reading.chart.drain} 字 → {reading.chart.strength}。"
            )

        st.markdown("")
        st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(reading.steps, 1)))


result_panel()

# ------------------------------------------------------------------ 规则说明
with st.expander("规则说明与已知简化"):
    st.markdown(
        "**数字与五行**：水 1/6、火 2/7、木 3/8、金 4/9、土 5（河图五行数）。"
        "同一五行有两个数时，1–5 为生数、6–9 为成数。\n\n"
        "**生数与成数**：今日天干之气生助用神或与之同气 → 主取成数；"
        "用神泄于当日或与之相克 → 主取生数。这是结果逐日变化的唯一来源，不含随机数。\n\n"
        "**字母**：a=1 水、b=2 火、c=3 木、d=4 金，与数字一一对应；"
        "土在 a–d 中无对应字母，按「火生土」取 b，并在结果中标注。\n\n"
        "**自动刷新**：页面每 30 秒校验一次北京时间日期，跨零点自动切换到新一天。"
        "这不是服务端主动推送，而是定时重算——本产品的信息增量只存在于日期边界，"
        "额外推送通道对结果没有信息增量。\n\n"
        "**已知简化**：① 强弱按字数比较，未计月令旺衰；② 地支只取本气，不展开藏干；"
        "③ 未做真太阳时校正，子时按早子时计；④ 干支交界以节气为准（由历法库处理）。"
    )

# ------------------------------------------------------------------ 免责声明
st.markdown(
    '<div class="disclaimer">'
    "本页面按当日干支与五行生克的固定规则给出选点参考，属娱乐用途："
    "不提高蒙对概率，不对考试结果作任何承诺，"
    "也不构成医疗、投资、法律等任何决策建议；不提供收费测算、不预测吉凶。"
    "考试中请遵守考场纪律，不得使用任何外部设备。"
    "</div>",
    unsafe_allow_html=True,
)
st.caption("出生信息仅在本页内存中参与计算，不写库、不落盘、不外传。　｜　规则版本 v1.2")
