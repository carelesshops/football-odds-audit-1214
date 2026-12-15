# 竞彩赛前研判 · 可复现性存档

本仓库托管多批竞彩赛前研判的**代码、原始数据、结果与报告**，目的是让任何第三方能够**独立复现**并审计结论，而不是要求你相信结论本身。

| 批次 | 场次 | 复现脚本 | 报告 |
|---|---|---|---|
| 2026-12-07 | 5 场 | `python verify.py`（55 项断言） | `reports/竞彩5场赛前研判_20261207.html` |
| 2026-12-14 | 6 场 | 见 `engine/predict_1214.py` | `reports/竞彩6场赛前研判_20261214.html` |
| 2026-12-15 | 1 场（澳超） | `python verify_1215.py`（17 项断言） | `reports/竞彩1场赛前研判_20261215.html` |
| **2026-12-15** | **8 场（比分页·第26125期）** | **`python verify_1215_8games.py`（152 项断言）** | **`reports/竞彩8场比分研判_20261215.html`** |

## 2026-12-15 澳超专场（阿德莱德联 vs 布里斯班狮吼，match_id 26144765）

- **性质**：方向分歧观察场，置信中等偏低。本地拟合 + 赔率 argmin 指主胜（43.5%，仅领先 11.6pp、噪音级），平台两条专精模型指客队/客不败（`away` / `away/draw`）但样本不可核验。
- **可复现**：`python verify_1215.py` → `场次: 1 | 断言数: 17 | 失败: 0`，17 项逐字段比对原始赔率与存档一致。
- **审计裁决**：采信（`snapshot_1215/audit_verdict.json`），四路交叉质证自洽；四个口径陷阱（双选字段≠argmin、同源≠独立验证、澳超样本不可核验不声称优势、conf=4 未校准不升格）全部拦截。
- **诚实声明**：澳超模型在公开 top10 榜单、能力画像 49 联赛分层、按澳超查询三处均无命中率与样本量，不给出可核验 Wilson 下界，标注"仅供参考"；严格澳超进球基准缺失（本地已完场 0 场）。
- **平台可复现证据**：88 条欧系指数（27 家公司）、2 条平台预测、KPI/能力画像快照均在 `snapshot_1215/`。

## 2026-12-15 第26125期 8 场比分玩法专场

- **数据特点**：截图为比分玩法页（仅对阵+排名、无竞彩赔率），故采用**平台欧赔最新中位**（每场 11~30 家公司）做单约束拟合；这是赔率驱动的概率分布研判，非确定结果。
- **可复现**：`python verify_1215_8games.py` → `场次: 8 | 断言数: 152 | 失败: 0`。
- **方向概览**：场6（邓弗姆林，主76%）、场8（曼城，主87%）方向确定性高但比分分散；场1（阿德莱德）、场7（博洛尼亚）为真分歧场；场2/场3 英甲客场方向踩历史高落空区（n=26 观察级）。
- **审计裁决**：采信（`snapshot_1215/audit_verdict_8games.json`），四个口径陷阱全部拦截：away/draw 双选≠argmin、同源≠独立验证、平台模型样本不可核验且 conf 未校准不升格、同名模型不跨赛事套命中率。
- **诚实声明**：本批 8 个平台模型无一进公开 top10、联赛无 big-sample 基线，命中率与样本量不可核验，一律"仅供参考"；平台榜单铁证 `avg_confidence=0 / high_conf_hit_rate=null` 说明 conf 无校准。冷门基率来自 n=510 结算台账的"平台方向落空率"代理口径（≠弱队胜率），n<30 均标观察级。
- **文件**：`data/matches_1215_8games.json`、`data/preds_1215_8games_result.json`、`engine/predict_1215_8games.py`、`verify_1215_8games.py`、`reports/竞彩8场比分研判_20261215.html`、`snapshot_1215/`（三成员研判 + 审计 + 8 场指数）。


## 这个仓库检验什么、不检验什么

| 维度 | 能否检验 | 说明 |
|---|---|---|
| **可复现性** | ✅ 能 | `python verify.py` 从原始赔率重跑全部拟合，55 项断言逐字段比对存档 |
| **方法学依据** | ✅ 能 | 引擎为 Dixon-Coles / NB2 / Shin 去水的公开模型，文献见下 |
| **方向"准不准"** | ❌ 不能（此时此刻） | 比赛尚未开赛（12-08 凌晨），无赛果。这是赛前研判，不是结果预测 |
| **模型长期能力** | ⚠️ 另论 | 单批 5 场无统计意义；平台全量口径见 `data/cap_1207.json`（n=6913） |

## 快速复现

```bash
cd gh_repo
python verify.py
```

预期输出：`断言数: 55 | 失败: 0`，退出码 0。

依赖：Python 3.x 标准库，无第三方包。引擎 `engine/goals_engine_v2.py` 为纯 Python 实现。

## 方法摘要

1. **去水**：Shin 方法从竞彩赔率反推无水的真实概率（`shin_devig`）。
2. **双约束拟合**：同时用「不让球（1X2）」+「让球（-1/+1）」两组赔率约束主客进球率 λ，避免单用 1X2 反推造成的总进球系统性偏差（`fit_lambda`）。
3. **比分矩阵**：NB2（负二项）处理过度离散 + Dixon-Coles 低比分相关修正（`sarmanov_matrix` / `dc_rho_matrix`）。
4. **输出**：方向概率、比分 Top5、总进球均值、大小球概率、领先优势（lead_pp）。

## 关键口径（审计已确认，勿误读）

- 模型方向 = 赔率 argmin 的概率化表达，**不是独立选方向的能力**；平台 argmin 与模型方向同源，4 场可比对全部一致，不构成"双重验证"。
- 平台 `predict_type` 字段（`away`、`home/draw`）是**双选防冷提示**，与赔率 argmin 不是同一口径，字面不同≠方向相反。
- 让球盘最低赔率（如主队让1球后客胜赔率低）是**盘口数学结构**，不是方向信号。
- 平局无一场列首选是三选一 argmin 的结构性必然，不是漏判。
- 004 塞维利亚 lead=49.3pp，但平台有双模型交叉验证（conf=4/5），**不满足"强热门裸奔"标签**（该标签要求 lead>40pp 且缺平台验证）。且 004 联赛归属存疑（截图西甲/排名组合疑似西乙），**不用西甲历史命中率背书**。

## 文件清单

- `engine/goals_engine_v2.py` — 核心模型引擎（纯 Python）
- `engine/predict_1207.py` — 本批拟合脚本
- `verify.py` — **独立复现检验脚本**（55 项断言）
- `data/matches_1207_manual.json` — 截图录入的原始赔率
- `data/matches_1207_withplat.json` — 匹配平台预测后的数据
- `data/preds_1207_result.json` — 拟合结果（被 verify.py 校验的目标）
- `data/audit_1207.json` — 独立质量审计裁决（采信，零阻塞）
- `data/cap_1207.json` — 平台能力分层快照
- `reports/竞彩5场赛前研判_20261207.html` — 研判报告
- `reports/audit_1207.md` — 质量审计报告

## 方法学文献

- Dixon, M. J. & Coles, S. G. (1997). Modelling Association Football Scores and Inefficiencies in the Football Betting Market. *Journal of the Royal Statistical Society: Series C*, 46(2), 265-280.
- Shin, H. S. (1993). Measuring the Incidence of Insider Trading in a Market for State-Contingent Claims. *Economic Journal*, 103(420), 1141-1153.（Shin 去水的理论基础）
- 补充：Dixon-Coles 全文预印本见项目内 `football_tools/papers/dixon_coles_2307.02139.pdf`（含对原模型局限的讨论）。

## 免责

本仓库为数据分析与研究存档，不含任何投注建议或收益承诺。所有概率为模型估计值，存在不确定性。
