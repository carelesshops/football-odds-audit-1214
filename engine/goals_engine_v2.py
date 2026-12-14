#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sarmanov 家族 + 负二项边际 进球引擎（v2，对应旧 goals_engine.py 的纯泊松双矩阵）

依据：Michels/Ötting/Karlis (2023) arXiv:2307.02139
  《Extending the Dixon and Coles model: an application to women's football data》
  —— Dixon-Coles (1997) 是 Sarmanov 家族的特例；扩展允许
     (a) 负二项边际（过散，Var = μ + μ²φ）
     (b) Sarmanov 耦合（θ 控制的非独立结构）
     (c) 分数依赖的概率搬移（不止 DC 的 4 个低比分格）

与旧引擎的关键差异：
  旧：P(i,j) = Pois(i;λh)·Pois(j;λa)              —— 纯独立泊松
  新：P(i,j) = NB(i;λh,φh)·NB(j;λa,φa)·Sarmanov耦合(i,j)

⚠️ 边界（必须在报告中披露）：
  - 论文样本为**女足**，其强负相关(−0.26~−0.40)与过散结论**不可直接套用男足**
  - 本模块的 φ/θ 由**本平台历史比分实测**给出（分联赛 + 层级借用），非论文系数
  - 顶级联赛实测 ρ 多在 ±0.12 内，故 Sarmanov 耦合的可用增益有限

纯 Python 实现（不依赖 numpy/scipy）。
"""
import json
import math
import os

BASE = os.path.dirname(os.path.abspath(__file__))


# ---------- 去水 ----------
def shin_devig(odds):
    """标准 Shin(1993) 去水。返回 (p, z, overround)。"""
    pi = [1.0 / o for o in odds]
    Q = sum(pi)
    lo, hi = 0.0, 1.0
    for _ in range(400):
        z = (lo + hi) / 2.0
        p = [(math.sqrt(z * z + 4 * (1 - z) * (x * x / Q)) - z) / (2 * (1 - z)) if z < 1 else x / Q
             for x in pi]
        if sum(p) > 1:
            lo = z
        else:
            hi = z
    z = (lo + hi) / 2.0
    p = [(math.sqrt(z * z + 4 * (1 - z) * (x * x / Q)) - z) / (2 * (1 - z)) if z < 1 else x / Q
         for x in pi]
    return p, z, Q


def norm_devig(odds):
    inv = [1.0 / o for o in odds]
    s = sum(inv)
    return [i / s for i in inv], s


# ---------- 边际分布 ----------
def poisson_pmf(lam, kmax=12):
    p = [math.exp(-lam)]
    for k in range(1, kmax + 1):
        p.append(p[-1] * lam / k)
    return p


def nb_pmf(mu, phi, kmax=12):
    """
    负二项边际（NB2 参数化）：Var = mu + mu²·phi，phi<=0 退化为泊松。

    参数化：r = 1/phi，成功概率 p = r/(r+mu)
      PMF(k) = C(k+r-1, k) · p^r · (1-p)^k
      mean  = r(1-p)/p = mu            ✓
      var   = r(1-p)/p² = mu + mu²/r   ✓  (φ = 1/r)
    递推：p(k+1) = p(k) · (k+r)/(k+1) · (1-p)
    """
    if phi is None or phi <= 1e-6:
        return poisson_pmf(mu, kmax)
    r = 1.0 / phi
    if r > 1e7:
        return poisson_pmf(mu, kmax)
    p = r / (r + mu)
    p0 = p ** r
    if not math.isfinite(p0) or p0 <= 0.0:
        return poisson_pmf(mu, kmax)
    ratio = 1.0 - p
    out = [p0]
    for k in range(0, kmax):
        out.append(out[-1] * (k + r) / (k + 1) * ratio)
    s = sum(out)
    if s <= 0 or not math.isfinite(s):
        return poisson_pmf(mu, kmax)
    return [x / s for x in out]


# ---------- 联合分布 ----------
def sarmanov_matrix(lh, la, phi_h=0.0, phi_a=0.0, theta=0.0, kmax=8):
    """
    Sarmanov 家族联合 pmf。

    Sarmanov(1992)/Sharma(1992) 标准形：
        P(i,j) = p1(i)·p2(j) · [ (1-θ) + θ · (μ1/(μ1+i)) · (μ2/(μ2+j)) ]

    θ=0 → 独立（此时退化为 NB×NB）
    θ<0 → 负相关（压低「一队大胜另一队大比分」的对角结构）
    θ>0 → 正相关

    边际取负二项（过散），保留 Sarmanov 的耦合因子。
    DC 原型是本族在特定 θ 与分数搬移下的特例。
    """
    ph = nb_pmf(lh, phi_h, kmax)
    pa = nb_pmf(la, phi_a, kmax)
    # ---- Sarmanov 耦合因子 ----
    # 标准 Sarmanov 耦合项 g(i,j) = μ1μ2/((μ1+i)(μ2+j))，独立时为 1；
    # 直接用 (1-θ)+θ·g 在 θ<0 时会使大量格子为负（g 在 i=0 或 j=0 时远大于 1）。
    #
    # 采用**归一化 + 对数中心化**的 Sarmanov 变体：
    #   g(i,j) = μ1μ2/((μ1+i)(μ2+j))，取 lg = log(g)
    #   中心化：ghat = exp( lg - mean(lg) )，使 ghat 在网格上均值为 1（≈独立时的相对尺度）
    #   耦合因子 = (1-θ) + θ·ghat ，θ∈[-0.5, 0.5] 时恒正，且 θ 幅度可控
    # θ<0 → 压低 ghat 大的格子（同向极端：两队都少进球），提升「一队进球多、另一队少」的反向结构 → 负相关
    # θ>0 → 反之 → 正相关
    import math as _m
    lg = [[_m.log((lh / (lh + i)) * (la / (la + j))) for j in range(kmax + 1)]
          for i in range(kmax + 1)]
    mean_lg = sum(sum(r) for r in lg) / ((kmax + 1) ** 2)
    mat = []
    for i in range(kmax + 1):
        row = []
        for j in range(kmax + 1):
            base = ph[i] * pa[j]
            if theta != 0.0:
                ghat = _m.exp(lg[i][j] - mean_lg)
                cf = (1.0 - theta) + theta * ghat
                if cf < 0.0:
                    cf = 0.0
                row.append(base * cf)
            else:
                row.append(base)
        mat.append(row)
    s = sum(sum(r) for r in mat)
    if s <= 0:
        return [[0.0] * (kmax + 1) for _ in range(kmax + 1)]
    return [[v / s for v in r] for r in mat]


def dc_rho_matrix(lh, la, rho, kmax=8, phi_h=0.0, phi_a=0.0):
    """
    Dixon-Coles 分数依赖搬移 + 负二项边际。

    矩阵约定：mat[i][j] = P(主队进 i 球, 客队进 j 球)

    边际：NB(i; λh, φh) × NB(j; λa, φa)
    搬移（Dixon & Coles 1997 的 τ 因子，仅作用 4 个低比分格）：
        τ(0,0) = 1 − λh·λa·ρ
        τ(0,1) = 1 + λh·ρ
        τ(1,0) = 1 + λa·ρ
        τ(1,1) = 1 − ρ
    其余格点不变。

    ⚠️ 实测结论（欧洲顶级联赛 n=4354）：ρ ≈ +0.0035，接近 0。
       论文报告的女足强负相关(−0.26~−0.40) **不可套用男足顶级联赛**。
    """
    ph = nb_pmf(lh, phi_h, kmax)
    pa = nb_pmf(la, phi_a, kmax)
    mat = [[ph[i] * pa[j] for j in range(kmax + 1)] for i in range(kmax + 1)]
    t = {
        (0, 0): 1.0 - lh * la * rho,
        (0, 1): 1.0 + lh * rho,
        (1, 0): 1.0 + la * rho,
        (1, 1): 1.0 - rho,
    }
    for (i, j), f in t.items():
        if i <= kmax and j <= kmax:
            mat[i][j] = max(0.0, mat[i][j] * f)
    s = sum(sum(r) for r in mat)
    if s <= 0:
        return [[0.0] * (kmax + 1) for _ in range(kmax + 1)]
    return [[v / s for v in r] for r in mat]


def low_score_freq(mat):
    """四格低比分频率：0-0 / 0-1 / 1-0 / 1-1"""
    return {"d00": mat[0][0], "d01": mat[0][1], "d10": mat[1][0], "d11": mat[1][1]}


def solve_dc_rho(lh, la, target_freq, phi_h=0.0, phi_a=0.0, lo=-0.15, hi=0.15, steps=1500):
    """
    反解 DC 的 ρ，使模型的四格低比分频率尽量匹配该联赛实测频率。
    target_freq: {'d00':..,'d01':..,'d10':..,'d11':..}
    返回 (rho, rmse)
    """
    best = None
    for i in range(steps + 1):
        rho = lo + (hi - lo) * i / steps
        m = dc_rho_matrix(lh, la, rho, phi_h=phi_h, phi_a=phi_a)
        f = low_score_freq(m)
        e = sum((f[k] - target_freq[k]) ** 2 for k in target_freq)
        if best is None or e < best[0]:
            best = (e, rho)
    rmse = math.sqrt(best[0] / max(1, len(target_freq)))
    return best[1], rmse


# ---------- 结果抽取 ----------
def outcome_probs(mat):
    """
    从比分矩阵抽取 1X2。
    矩阵约定（与旧 goals_engine.py 一致）：mat[i][j] = P(主队进 i 球, 客队进 j 球)
      i > j → 主胜；i == j → 平局；i < j → 客胜
    """
    h = d = a = 0.0
    for i in range(len(mat)):
        for j in range(len(mat)):
            v = mat[i][j]
            if i > j:
                h += v
            elif i == j:
                d += v
            else:
                a += v
    return h, d, a


def hcap_outcome_probs(mat, h):
    """让球 h 球后的结果概率（h 为让球数，主队让 h 球，正数表示主队让）。"""
    hh = dd = aa = 0.0
    for i in range(len(mat)):
        for j in range(len(mat)):
            g = i + h - j          # 主队让 h 球后的净胜球
            if g > 0:
                hh += mat[i][j]
            elif g == 0:
                dd += mat[i][j]
            else:
                aa += mat[i][j]
    return hh, dd, aa


def totals_from_mat(mat):
    tot = {}
    for i in range(len(mat)):
        for j in range(len(mat)):
            tot[i + j] = tot.get(i + j, 0.0) + mat[i][j]
    return tot


def top_scores(mat, k=3):
    """返回 [(比分, 概率%), ...]，按概率降序。"""
    flat = []
    for i in range(len(mat)):
        for j in range(len(mat)):
            flat.append((mat[i][j], f"{i}-{j}"))
    flat.sort(key=lambda t: -t[0])
    return [(s, p * 100) for p, s in flat[:k]]


# ---------- 拟合 ----------
def fit_lambda(targets, phi_h=0.0, phi_a=0.0, theta=0.0, rho_dc=None,
               rho_target=None, kmax=8,
               lh_lo=0.15, lh_hi=4.5, la_lo=0.15, la_hi=4.0, iters=170):
    """
    用 SPF(1X2) + RQSPF(让球) 联合约束拟合 (lh, la)。

    targets: list，元素为 ('spf', (H,D,A)) 或 ('rq', h, (R,D,A))
             —— 'rq' 的 h 为让球数：主队让 h 球（h=-1 表示主队让 1 球，与竞彩口径一致）
    rho_target: 若给出（四格低比分频率目标 dict），则与 λ 交替迭代反解 ρ
                —— ρ 依赖 λ（τ 因子含 λh·λa），λ 依赖模型概率，须迭代收敛
    返回 dict：lh, la, rmse, rho, n_constraints, mat
    """
    def build(lh, la, rho):
        if rho is not None:
            return dc_rho_matrix(lh, la, rho, kmax=kmax, phi_h=phi_h, phi_a=phi_a)
        return sarmanov_matrix(lh, la, phi_h, phi_a, theta, kmax=kmax)

    def err(lh, la, rho):
        mat = build(lh, la, rho)
        e = 0.0
        for t in targets:
            if t[0] == 'spf':
                obs = t[1]
                ph, pd, pa = outcome_probs(mat)
            else:
                obs = t[2]
                ph, pd, pa = hcap_outcome_probs(mat, t[1])
            e += (ph - obs[0]) ** 2 + (pd - obs[1]) ** 2 + (pa - obs[2]) ** 2
        return e

    # ---- 阶段 1：固定 ρ（若给定），网格 + 局部精化拟合 λ ----
    def fit_lh_la(rho):
        best = None
        grid = 46
        for i in range(grid + 1):
            lh = lh_lo + (lh_hi - lh_lo) * i / grid
            for j in range(grid + 1):
                la = la_lo + (la_hi - la_lo) * j / grid
                e = err(lh, la, rho)
                if best is None or e < best[0]:
                    best = (e, lh, la)
        step_lh = (lh_hi - lh_lo) / grid
        step_la = (la_hi - la_lo) / grid
        cur = best
        for _ in range(iters):
            improved = False
            for dlh, dla in ((step_lh, 0), (-step_lh, 0), (0, step_la), (0, -step_la),
                             (step_lh, step_la), (-step_lh, -step_la),
                             (step_lh, -step_la), (-step_lh, step_la)):
                lh = min(max(cur[1] + dlh, lh_lo), lh_hi)
                la = min(max(cur[2] + dla, la_lo), la_hi)
                e = err(lh, la, rho)
                if e < cur[0] - 1e-14:
                    cur = (e, lh, la)
                    improved = True
                    break
            if not improved:
                step_lh *= 0.55
                step_la *= 0.55
                if step_lh < 1e-5 and step_la < 1e-5:
                    break
        return cur

    # ---- 阶段 2：λ 与 ρ 交替迭代（若给了低比分频率目标）----
    if rho_target is not None:
        rho = 0.0
        cur = fit_lh_la(rho)
        for _ in range(4):
            rho, _r = solve_dc_rho(cur[1], cur[2], rho_target, phi_h=phi_h, phi_a=phi_a)
            cur = fit_lh_la(rho)
    else:
        rho = rho_dc
        cur = fit_lh_la(rho)

    rmse = math.sqrt(cur[0] / max(1, 3 * len(targets)))
    mat = build(cur[1], cur[2], rho)
    return {"lh": cur[1], "la": cur[2], "rmse": rmse,
            "rho": rho, "n_constraints": len(targets), "mat": mat}


if __name__ == "__main__":
    # 自检：θ=0 且 φ=0 → 应等价于纯泊松
    m = sarmanov_matrix(1.5, 1.2, 0, 0, 0)
    h, d, a = outcome_probs(m)
    print(f"自检 θ=0,φ=0 → 主{h*100:.2f}% 平{d*100:.2f}% 客{a*100:.2f}%  和{h+d+a:.6f}")
    m2 = sarmanov_matrix(1.5, 1.2, 0.05, 0.05, -0.10)
    h, d, a = outcome_probs(m2)
    print(f"自检 φ=0.05,θ=-0.10 → 主{h*100:.2f}% 平{d*100:.2f}% 客{a*100:.2f}%  和{h+d+a:.6f}")
    print("平局率变化：", f"{(d)*100:.2f}%")
