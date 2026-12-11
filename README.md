# 蒙卦 · Hex4

<p>
  <a href="https://github.com/mushuoone/Hex4"><img alt="version" src="https://img.shields.io/badge/version-v1.2-B4532A?style=flat-square"></a>
  <a href="https://www.python.org/"><img alt="python" src="https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white"></a>
  <a href="https://streamlit.io/"><img alt="streamlit" src="https://img.shields.io/badge/Streamlit-1.68-FF4B4B?style=flat-square&logo=streamlit&logoColor=white"></a>
  <a href="tests/test_engine.py"><img alt="tests" src="https://img.shields.io/badge/tests-8%20passed-4C9F70?style=flat-square"></a>
  <a href="https://github.com/mushuoone/Hex4"><img alt="stars" src="https://img.shields.io/github/stars/mushuoone/Hex4?style=flat-square&color=B4532A"></a>
</p>

<p>
  <img alt="purpose" src="https://img.shields.io/badge/%E7%94%A8%E9%80%94-%E5%A8%B1%E4%B9%90%E5%8F%82%E8%80%83-C9A227?style=flat-square">
  <img alt="privacy" src="https://img.shields.io/badge/%E6%95%B0%E6%8D%AE-%E4%B8%8D%E8%90%BD%E7%9B%98-6E9E6A?style=flat-square">
  <img alt="determinism" src="https://img.shields.io/badge/%E8%BE%93%E5%87%BA-%E7%A1%AE%E5%AE%9A%E6%80%A7%E5%8F%AF%E5%A4%8D%E7%8E%B0-1F6F8B?style=flat-square">
  <img alt="license" src="https://img.shields.io/badge/license-%E6%9C%AA%E6%8C%87%E5%AE%9A-lightgrey?style=flat-square">
</p>

**A deterministic four-option picker driven by the sexagenary day cycle.**

面向四选一场景的**选点参考**工具：按当日干支与五行生克的固定规则，给出一个主数字、一个备选数字，以及对应的选项字母（a–d）。

**[在线体验 →](https://hex4-pick.app.workbuddy.host/?sharecode=SB3Z4RFKR2)**　无需安装，手机可直接打开。

> **它不预测题目，也不提高蒙对概率。** 四选一的随机基准恒为 25%，本工具不会改变这个概率。它提供的是「替你下一个决定」与一点仪式感。

---

## 目录

- [这是什么](#这是什么)
- [快速开始](#快速开始)
- [使用方式](#使用方式)
- [输出怎么读](#输出怎么读)
- [规则链路](#规则链路)
- [项目结构](#项目结构)
- [测试](#测试)
- [部署](#部署)
- [合规与边界](#合规与边界)
- [已知简化](#已知简化)
- [Roadmap](#roadmap)
- [版本记录](#版本记录)

---

## 这是什么

| 是 | 不是 |
|---|---|
| 把「今天选 A 还是 C」交给固定规则的决策器 | 不是预测工具，不含任何题目信息 |
| 规则全部公开，可逐步核对，同输入必得同输出 | 不是随机数生成器（无随机、无隐藏状态） |
| 出生信息全选填，留空也能用 | 不存储任何用户数据，不写库、不落盘 |
| 一份可读的规则实现（排盘、生克、生数成数） | 不是命理产品的简化版，也不宣称准确率 |

### 名字由来

《易》六十四卦，**卦序第四为「蒙」**，三重对应：

| 维度 | 对应 |
|---|---|
| 数 | 四选一 ↔ 第四卦 |
| 义 | 「蒙」即蒙题，直指使用场景 |
| 象 | 《蒙》卦辞「匪我求童蒙，童蒙求我」——学生带着问题来求一个确定答案 |

英文名 **Hex4**：`hex` = hexagram（卦），`4` = 卦序第四 + 四选一。备选 `menggua`（拼音直译，无歧义）、`jiazi`（甲子，适合做库名）。

> 说明：英文 `hex` 作名词也指「咒语、巫术」。技术语境下它首先被读作 hexagram / hexadecimal，风险很低；若介意任何迷信联想，用 `menggua` 更稳。

---

## 快速开始

```bash
python -m venv .venv

# 国内网络下默认 PyPI 常被拦截，显式指定镜像
.venv/Scripts/python -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

.venv/Scripts/python -m streamlit run app.py
```

macOS / Linux 把 `.venv/Scripts/python` 换成 `.venv/bin/python`。

依赖只有三个：`streamlit`、`lunar_python`（排盘）、`pillow`（分享图）。

---

## 使用方式

1. 打开页面，默认即为今日结果，**无需任何输入**；
2. 想要个性化 → 勾选「计入出生信息（选填）」，选年（默认 2000）/ 月 / 日与时辰；
3. 点「生成今日参考」；
4. 结果区可展开「推导过程」，逐步核对每一步判定；也可下载分享图。

出生时辰留「未知」时只按年、月、日三柱统计（6 字），不做任何插值猜测。

---

## 输出怎么读

| 输出 | 含义 |
|---|---|
| **主数字** | 今日首选取用数字（1–9），对应选项序号 |
| **次数字** | 同一五行下的另一个数，作为备选（土只有 5，无备选） |
| **参考字母** | a=1 水、b=2 火、c=3 木、d=4 金；土按「火生土」取 b 并标注 |
| **文字版** | 一行可复制的摘要，便于发给朋友 |
| **分享图** | 720×1000 PNG，含日期、干支、数字与免责声明 |

---

## 规则链路

八步全部固定，无随机数，可在页面内逐步核对：

| 步 | 做什么 | 依据 |
|---|---|---|
| 1 | 由公历生日取四柱 | `lunar_python`，年月以**节气**为界 |
| 2 | 统计五行字数 | 天干 + 地支**本气**，共 8 字（缺时辰为 6 字） |
| 3 | 判身强弱 | 帮身 = 比劫 + 印；耗身 = 食伤 + 财 + 官杀 |
| 4 | 定候选用神 | 身弱取印 / 比劫；身强取食伤 / 财 / 官杀；中和取最缺 |
| 5 | 当日之气打分 | 今日天干五行权重 3、地支本气权重 1，对候选打「相得 2 / 相泄 1 / 相克 0」 |
| 6 | 定取用五行 | 得分最高；同分取原局数量更少者；再同分按木火土金水固定序 |
| 7 | 定生数 / 成数 | 今日之气助用神 → 主取**成数**（6–9）；受制或泄 → 主取**生数**（1–5） |
| 8 | 落字母 | 与数字同源：a=1、b=2、c=3、d=4 |

结果对同一天、同一输入**完全确定**；跨零点自动换日（页面每 30 秒校验一次北京时间）。

---

## 项目结构

```
Hex4/
├─ app.py                    # 界面层：取输入 → 调引擎 → 渲染（不含任何干支判断）
├─ wuxing/
│  ├─ __init__.py            # 对外仅暴露 build_reading 与数据模型
│  ├─ constants.py           # 干支→五行、生克表、数字/字母映射、时辰选项
│  ├─ models.py              # Pillar / Chart / Reading 不可变 dataclass
│  ├─ bazi.py                # 排盘层：唯一依赖 lunar_python 的地方
│  ├─ rules.py               # 规则引擎：八步链路 + 中文推理文案
│  └─ card.py                # 分享图渲染（纯 Pillow，可脱离 Streamlit 单测）
├─ tests/test_engine.py      # 8 项自检，无需 pytest
├─ .streamlit/config.toml    # 主题与运行配置
├─ requirements.txt          # Python 依赖
├─ packages.txt              # 云端 apt 依赖（中文字体），Streamlit Cloud 专用
├─ .gitattributes            # 统一 LF，避免 Windows CRLF 污染
└─ .gitignore                # 排除 .venv、缓存与 secrets
```

分层意图：**规则与界面彻底解耦**。换排盘引擎只改 `bazi.py`；换界面只改 `app.py`；引擎可脱离 Streamlit 单独测试。

---

## 测试

```bash
.venv/Scripts/python tests/test_engine.py
```

八项覆盖：

1. 映射表完备性（干支 / 五行 / 数字 / 字母）；
2. 60 甲子连续性（相邻两日日柱恰好 +1）；
3. 时柱五鼠遁（时干 = 日干 × 2 + 时支 mod 10）；
4. 命盘结构（四柱 / 三柱、帮身 + 耗身 = 总字数）；
5. 任意输入下的输出不变量（字母恒在 a–d、主数字恒在 1–9）；
6. 逐日变化强度（60 天内主数字次日变化 ≥ 8 次）；
7. 可复现性（同输入必得同输出）；
8. 边界（1950-01-01、当天出生、0–23 时全覆盖）。

---

## 部署

仓库：**https://github.com/mushuoone/Hex4**（分支 `main`）

1. 打开 [share.streamlit.io](https://share.streamlit.io) → **New app**；
2. 选仓库 `mushuoone/Hex4`，Branch 填 `main`，Main file path 填 `app.py`；
3. Deploy。构建时自动读取 `requirements.txt` 与 `packages.txt`。

三条部署须知：

- **`.venv/` 已被 `.gitignore` 排除**，切勿 `git add -f` 强制提交——仓库超限会导致构建必然失败；
- **`packages.txt` 不是 GitHub Packages**。前者是 Streamlit Cloud 的 apt 依赖清单（用 `fonts-noto-cjk` 解决云端无中文字体、分享图降级的问题），后者是 GitHub 的包托管服务，两者无关；
- **移动端堆叠**依赖 `[data-testid="stHorizontalBlock"]` 这一 Streamlit 内部选择器，大版本升级后需回归确认。

---

## 合规与边界

这个项目刻意避开了命理类产品的常见雷区：

- **不宣称准确率**，并在页面与本文中明确写出四选一的 25% 基准；
- **不使用**「算命 / 预测 / 吉凶 / 改运 / 必中」等表述，只用「参考 / 选点 / 干支」；
- **不收费、不承诺效果**，不引导依赖；
- **不做考试作弊工具**：页面提示遵守考场纪律、不得使用外部设备；
- **不存数据**：出生信息仅参与内存计算，不写库、不落盘、不外传。

---

## 已知简化

1. 强弱按字数比较，未计月令旺衰；
2. 地支只取本气，不展开藏干；
3. 未做真太阳时校正，子时按早子时（00 时）计；
4. 数字只用 1–9，土的成数 10 未纳入。

这些简化同时写在页面「规则说明」与代码注释中，与实现行为严格一致——**宁可承认简化，也不假装精确**。

---

## Roadmap

- [ ] 接大模型做语言组织层（`Reading` 已结构化，模型只润色，prompt 硬约束禁用预测类词汇）
- [ ] 随仓库内置中文字体，摆脱对 `packages.txt` 的依赖
- [ ] 可选的多日对照视图（当前刻意只做今日）
- [ ] 补 LICENSE（需作者决定授权方式）

---

## 版本记录

| 版本 | 变更 |
|---|---|
| v1.2 | 更名「蒙卦 / Hex4」；出生日期改为年/月/日下拉（默认 2000，覆盖 1950+）；分享图；跨零点自动刷新；移动端堆叠；分享图缓存键纳入版式版本 |
| v1.1 | 分享图卡片、定时片段、移动端适配 |
| v1.0 | 规则引擎 + 8 项自检 + 基础界面 |

---

## 依赖与致谢

- [Streamlit](https://streamlit.io/) — 界面与热重载
- [lunar-python](https://github.com/6tail/lunar-python) — 农历与四柱排盘
- [Pillow](https://python-pillow.org/) — 分享图渲染
- [Shields.io](https://shields.io/) — README 徽章

本项目仅作个人学习与娱乐用途，不构成任何形式的建议。
