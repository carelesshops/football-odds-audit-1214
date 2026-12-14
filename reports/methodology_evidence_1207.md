# 方法学可靠度文献佐证（磐石 ScienceOra 检索）

> 检索工具：`mcp__scienceora__search_web_batch`（文献联网工具域）
> 检索时间：2026-12-07 09:35 GMT+8
> 检索式：4 条互补查询，返回 16 条，provider=serpapi/google_scholar
> 性质：外部文献证据，佐证"方法有没有学术依据"，**不等于**本研究已验证的预测能力

## 检索轨迹

| # | 检索式 | 命中条数 | 关键文献 |
|---|---|---|---|
| Q1 | Dixon Coles 1997 modelling association football scores... JRSS | 1 | Dixon & Coles (1997), 被引 954 |
| Q2 | Shin 1993 measuring incidence insider trading... devigging odds | 5 | Dmochowski (2026) arXiv:2609.06739；Srivastav (2026) SSRN |
| Q3 | negative binomial regression football goals overdispersion Dixon Coles | 5 | Lazarou (2025)；Theodorakis (2025)；Karimov et al. (2026) Annals of OR |
| Q4 | bookmaker odds implied probabilities comparing prediction accuracy football | 5 | Franck et al. (2010) IJF；Spann & Skiera (2009) Journal of Forecasting；Forrest et al. (2005) |

## 逐方法佐证

### 1. 比分模型 = Dixon-Coles + 负二项（NB2）✅ 有充分学术依据

- **Dixon, M. J. & Coles, S. G. (1997)**. *Modelling Association Football Scores and Inefficiencies in the Football Betting Market*. Journal of the Royal Statistical Society: Series C, 46(2), 265-280. DOI: 10.1111/1467-9876.00065. 被引 954。
  - 摘要原文：模型基于泊松回归，用 1992-1995 英格兰联赛杯赛数据拟合，用 1995-1996 博彩公司赔率检验效率。
  - **对应我们的实现**：`dc_rho_matrix`（低比分相关修正）、`sarmanov_matrix`。
- **NB2 的必要性**——多篇 2025-2026 文献印证"进球数据过度离散，负二项比纯泊松拟合更好"：
  - Lazarou (2025), *Dixon and Coles Negative Binomial Model for Football*, Athens University of Economics and Business. 摘要：负二项"can handle better the overdispersion in football scores data"。
  - Theodorakis (2025), *Testing for the Assumptions of the Poisson-based Football Models*. 摘要："Negative Binomial distribution proves to be the best fit for the data, effectively capturing overdispersion"。
  - Karimov, Koshkin & Butusov (2026), *Finite mixture models for modeling football goal distributions*, Annals of Operations Research. 摘要：双分量负二项混合描述"overdispersion and heavy tails"，且"Dixon-Coles model retains..."（DC 仍有价值）。
  - **对应我们的实现**：`nb_pmf(mu, phi)`、`fit_lambda(phi_h, phi_a)`——用 NB2 而非纯泊松处理过度离散，方向正确。

### 2. Shin 去水 ✅ 有学术依据（含 2026 最新应用）

- **Shin, H. S. (1993)**. *Measuring the Incidence of Insider Trading in a Market for State-Contingent Claims*. Economic Journal, 103(420), 1141-1153.（本次检索未直接返回原文，但被多篇文献引用为 ζ estimator / 去水理论基础）
- 2026 年最新应用佐证：
  - Dmochowski, J. P. (2026), *The profit-bias identity in sports betting: bookmaker profit as the public's prediction error*, arXiv:2609.06739. 摘要明确引用 "[Shin, 1991, 1992, 1993]" 并 "operationalize 'line' to the devigged..."。
  - Dias, A. C. (2016), *Live Betting Markets Efficiency: the NBA case*, ISCTE. 摘要："identifies sources claiming bookmakers have... insider activity via Shin (1993)'s ζ estimator"。
  - Srivastav, A. (2026), *Arbitrage Bounds and Kelly-Optimal Hedging in Fixed-Odds Sports Betting Markets*, SSRN:7114860. 摘要讨论 "devigged consensus probability" 及 "the circularity of testing a strategy against the same odds used to construct it"。
  - **对应我们的实现**：`shin_devig(odds)`。
  - **⚠️ 重要方法学警示（Srivastav 2026）**：不能用"构造策略所用的同一组赔率"去检验该策略——这正是我们反复强调的"方向=赔率argmin的概率化表达，平台argmin同源、不构成独立验证"的学术版本。这条文献佐证了我们的口径纪律是对的。

### 3. 赔率隐含概率 vs 模型预测 ✅ 有学术依据，且印证平局盲区论断

- **Spann, M. & Skiera, B. (2009)**. *Sports forecasting: a comparison of the forecast accuracy of prediction markets, betting odds and tipsters*. Journal of Forecasting, 28(1), 55-72. 被引 277。
  - 摘要原文（关键）："**the bookmaker never assigns a draw with the highest probability**"——博彩公司从不把平局设为最高概率项。
  - **这直接从学术上印证**：我们报告里"平局无一场列首选是三选一 argmin 的结构性必然，不是漏判"的论断。这是本次检索最有价值的发现。
- **Franck, E., Verbeek, E. & Nüesch, S. (2010)**. *Prediction accuracy of different market structures—bookmakers versus a betting exchange*. International Journal of Forecasting, 26(2), 336-345. 被引 144。
- **Forrest, D., Goddard, J. & Simmons, R. (2005)**. *Odds-setters as forecasters: The case of English football*. International Journal of Forecasting, 21(3), 551-564. 被引 342。
- **Egidi, L., Pauli, F. & Torelli, N. (2018)**. *Combining historical data and bookmakers' odds in modelling football scores*. Statistical Modelling, 18(5-6), 436-459. 被引 48. arXiv:1802.08848。
  - **对应我们的做法**：用赔率反推概率 + 让球盘双约束，与"combining historical data and bookmakers' odds"思路一致。

## 可靠度结论（方法层）

| 方法环节 | 学术依据 | 强度 |
|---|---|---|
| Dixon-Coles 低比分修正 | Dixon & Coles 1997（被引 954） | 强 |
| NB2 处理过度离散 | Lazarou 2025 / Theodorakis 2025 / Karimov 2026 | 强（近年共识） |
| Shin 去水 | Shin 1993 + 2026 两篇应用 | 中强 |
| 赔率反推概率 | Spann & Skiera 2009 / Franck 2010 / Egidi 2018 | 强 |
| 平局无首选的结构性 | Spann & Skiera 2009 摘要直接印证 | 强 |
| 同源不构成独立验证 | Srivastav 2026 方法论警示 | 中强 |

**边界声明**：以上只检验"方法有没有学术依据"，**不检验**"本批 5 场方向对不对"（比赛未开赛，无赛果）或"模型长期预测能力"（单批 5 场无统计意义，全量口径另见 cap_1207.json，n=6913）。文献是外部证据，不代表本研究已验证的结论。

## 待落地：GitHub 可复现性存档

本地已备好 `gh_repo/`（引擎 + 原始数据 + `verify.py` 55 项断言 + 报告 + README），`python verify.py` 在本地跑通（断言 55/55，退出码 0）。推送到 GitHub 账号 `carelesshops` 时，创建仓库与写文件均被 GitHub App integration 权限拒绝（403 Resource not accessible by integration）——属连接器授权范围问题，需用户在连接器中授予 repo 写权限后才能推送。本地存档完整可用。
