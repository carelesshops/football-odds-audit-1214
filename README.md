# 竞彩赛前研判 · 可复现性存档（2026-12-07）

本仓库托管 2026-12-07 竞彩 5 场赛前研判的**代码、原始数据、结果与报告**，目的是让任何第三方能够**独立复现**并审计结论，而不是要求你相信结论本身。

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
