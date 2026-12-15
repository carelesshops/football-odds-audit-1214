#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立复现检验 (2026-12-15 澳超1场)
================================
从原始赔率重新跑一遍拟合引擎，逐字段比对 preds_1215_result.json。
任何一项不一致 -> 退出码 1。
用法：python verify_1215.py （在 gh_repo 内运行时把数据路径改为 data/）
依赖：仅 Python 标准库。
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
# 兼容仓库归档布局与本地布局
def find(fname, sub):
    for p in [os.path.join(HERE, sub, fname), os.path.join(HERE, fname)]:
        if os.path.exists(p):
            return p
    return os.path.join(HERE, sub, fname)

ENG = find("goals_engine_v2.py", "engine")
sys.path.insert(0, os.path.dirname(ENG))
import goals_engine_v2 as G

TOL = 5e-4

def close(a, b, tol=TOL):
    return abs(float(a) - float(b)) <= tol

def main():
    raw = json.load(open(find("matches_1215.json", "data"), encoding="utf-8"))
    saved = json.load(open(find("preds_1215_result.json", "data"), encoding="utf-8"))
    saved_by_no = {r["no"]: r for r in saved}
    failures, checks = [], 0

    for m in raw:
        no = m["no"]; s = saved_by_no[no]; h = float(m["hcap"])
        P0 = G.shin_devig(m["p0"])[0] if m["p0"] else None
        P1 = G.shin_devig(m["ph"])[0]
        targets = []
        if P0: targets.append(("spf", tuple(P0)))
        targets.append(("rq", h, tuple(P1)))
        fit = G.fit_lambda(targets)
        mat = fit["mat"]
        p1x2 = G.outcome_probs(mat)
        hp_ = G.hcap_outcome_probs(mat, h)
        pick = ["主", "平", "客"][list(p1x2).index(max(p1x2))]
        top = G.top_scores(mat, k=6)
        ml = sum((i + j) * mat[i][j] for i in range(9) for j in range(9))
        tot = G.totals_from_mat(mat)
        ou25 = sum(v for k, v in tot.items() if k >= 3)
        ou35 = sum(v for k, v in tot.items() if k >= 4)
        mu_h = sum(i * mat[i][j] for i in range(9) for j in range(9))
        mu_a = sum(j * mat[i][j] for i in range(9) for j in range(9))

        for key, val in [("lh", fit["lh"]), ("la", fit["la"])]:
            checks += 1
            if not close(val, s["fit"][key]): failures.append(f"#{no} fit.{key}: {val:.4f} vs {s['fit'][key]}")
        for i, lab in enumerate(["主", "平", "客"]):
            checks += 1
            if not close(p1x2[i], s["model_1x2"][i]): failures.append(f"#{no} p1x2[{lab}]")
        for i, lab in enumerate(["主", "平", "客"]):
            checks += 1
            if not close(hp_[i], s["model_hcap"][i]): failures.append(f"#{no} hcap[{lab}]")
        checks += 1
        if pick != s["model_pick"]: failures.append(f"#{no} pick: {pick} vs {s['model_pick']}")
        for key, val in [("mu_home", mu_h), ("mu_away", mu_a), ("mu_total", ml), ("ou25", ou25), ("ou35", ou35)]:
            checks += 1
            if not close(val, s[key]): failures.append(f"#{no} {key}: {val:.4f} vs {s[key]}")
        checks += 1
        if top[0][0] != s["top_scores"][0][0]: failures.append(f"#{no} top1")
        lead = (max(p1x2) - sorted(p1x2)[-2]) * 100
        checks += 1
        if not close(lead, s["lead_pp"], tol=0.05): failures.append(f"#{no} lead_pp")
        # 概率归一
        checks += 1
        if not close(sum(p1x2), 1.0, tol=1e-3): failures.append(f"#{no} 1X2归一")

    print(f"场次: {len(raw)} | 断言数: {checks} | 失败: {len(failures)}")
    if failures:
        print("\n不一致项:")
        for f in failures: print("  ✗", f)
        print("\n结论: 复现检验未通过"); sys.exit(1)
    else:
        print("\n✓ 全部复现成功：从原始赔率重跑，方向/让球/概率/比分/总进球/大小球/领先优势与存档一致。")
        sys.exit(0)

if __name__ == "__main__":
    main()
