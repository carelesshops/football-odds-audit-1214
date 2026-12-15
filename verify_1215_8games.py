#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立复现检验（12-15 第26125期8场）：从平台欧赔重跑拟合，逐字段比对存档。"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
def find(fname, sub):
    for p in [os.path.join(HERE, sub, fname), os.path.join(HERE, fname)]:
        if os.path.exists(p): return p
    return os.path.join(HERE, sub, fname)
ENG = find("goals_engine_v2.py", "engine")
sys.path.insert(0, os.path.dirname(ENG))
import goals_engine_v2 as G

TOL = 5e-4
def close(a, b, tol=TOL): return abs(float(a)-float(b)) <= tol

def main():
    raw = json.load(open(find("matches_1215_8games.json", "data"), encoding="utf-8"))
    saved = json.load(open(find("preds_1215_8games_result.json", "data"), encoding="utf-8"))
    by = {r["no"]: r for r in saved}
    failures, checks = [], 0
    for m in raw:
        no = m["no"]; s = by[no]
        P0 = G.shin_devig(m["p0"])[0]
        fit = G.fit_lambda([("spf", tuple(P0))])
        mat = fit["mat"]
        p1x2 = G.outcome_probs(mat)
        pick = ["主","平","客"][list(p1x2).index(max(p1x2))]
        top = G.top_scores(mat, k=6)
        ml = sum((i+j)*mat[i][j] for i in range(9) for j in range(9))
        tot = G.totals_from_mat(mat)
        ou25 = sum(v for k,v in tot.items() if k>=3)
        ou35 = sum(v for k,v in tot.items() if k>=4)
        for key in ("lh","la"):
            checks+=1
            if not close(fit[key], s["fit"][key]): failures.append(f"#{no} fit.{key}")
        for i,lab in enumerate(["主","平","客"]):
            checks+=1
            if not close(p1x2[i], s["model_1x2"][i]): failures.append(f"#{no} p1x2[{lab}]")
        checks+=1
        if pick != s["model_pick"]: failures.append(f"#{no} pick")
        checks+=1
        if not close(ml, s["mu_total"]): failures.append(f"#{no} mu_total")
        checks+=1
        if top[0][0] != s["top_scores"][0][0]: failures.append(f"#{no} top1")
        for key,val in [("ou25",ou25),("ou35",ou35)]:
            checks+=1
            if not close(val, s[key]): failures.append(f"#{no} {key}")
        for k in range(8):
            checks+=1
            if not close(tot.get(k,0), s["totals_0_7"][str(k)]): failures.append(f"#{no} totals[{k}]")
        checks+=1
        if not close(sum(p1x2),1.0,tol=1e-3): failures.append(f"#{no} 归一")
    print(f"场次: {len(raw)} | 断言数: {checks} | 失败: {len(failures)}")
    if failures:
        for f in failures: print("  ✗",f)
        print("结论: 复现检验未通过"); sys.exit(1)
    else:
        print("✓ 全部复现成功：8场方向/比分/总进球/大小球与存档逐字段一致。")
        sys.exit(0)

if __name__ == "__main__": main()
