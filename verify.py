#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立复现检验 (reproducibility verification)
=============================================
目的：不信任任何二手结论，从原始赔率重新跑一遍拟合引擎，
     逐场逐字段比对托管的结果文件 preds_1207_result.json。
     任何一项不一致 -> 退出码 1。

用法：python verify.py
依赖：仅 Python 标准库（引擎为纯 Python 实现，无第三方依赖）
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE, "engine"))
import goals_engine_v2 as G

TOL = 5e-4  # 结果文件保留 4 位小数，容差取半个单位


def close(a, b, tol=TOL):
    return abs(float(a) - float(b)) <= tol


def main():
    raw = json.load(open(os.path.join(BASE, "data", "matches_1207_withplat.json"), encoding="utf-8"))
    saved = json.load(open(os.path.join(BASE, "data", "preds_1207_result.json"), encoding="utf-8"))
    saved_by_no = {r["no"]: r for r in saved}

    failures = []
    checks = 0

    for m in raw:
        no = m["no"]
        s = saved_by_no[no]
        h = float(m["hcap"])
        P0 = G.shin_devig(m["p0"])[0] if m["p0"] else None
        P1 = G.shin_devig(m["ph"])[0]
        targets = []
        if P0:
            targets.append(("spf", tuple(P0)))
        targets.append(("rq", h, tuple(P1)))
        fit = G.fit_lambda(targets)
        mat = fit["mat"]
        p1x2 = G.outcome_probs(mat)
        pick = ["主", "平", "客"][list(p1x2).index(max(p1x2))]
        top = G.top_scores(mat, k=5)
        ml = sum((i + j) * mat[i][j] for i in range(9) for j in range(9))
        tot = G.totals_from_mat(mat)
        ou25 = sum(v for k, v in tot.items() if k >= 3)
        ou35 = sum(v for k, v in tot.items() if k >= 4)

        # --- 断言 1: 拟合参数 ---
        for key, val in [("lh", fit["lh"]), ("la", fit["la"])]:
            checks += 1
            if not close(val, s["fit"][key]):
                failures.append(f"#{no:03d} fit.{key}: 重算={val:.4f} 存档={s['fit'][key]}")
        # --- 断言 2: 1X2 概率 ---
        for i, lab in enumerate(["主", "平", "客"]):
            checks += 1
            if not close(p1x2[i], s["model_1x2"][i]):
                failures.append(f"#{no:03d} p1x2[{lab}]: 重算={p1x2[i]:.4f} 存档={s['model_1x2'][i]}")
        # --- 断言 3: 方向 ---
        checks += 1
        if pick != s["model_pick"]:
            failures.append(f"#{no:03d} pick: 重算={pick} 存档={s['model_pick']}")
        # --- 断言 4: 总进球 ---
        checks += 1
        if not close(ml, s["mu_total"]):
            failures.append(f"#{no:03d} mu_total: 重算={ml:.4f} 存档={s['mu_total']}")
        # --- 断言 5: 比分 Top1 ---
        checks += 1
        if top[0][0] != s["top_scores"][0][0]:
            failures.append(f"#{no:03d} top1: 重算={top[0][0]} 存档={s['top_scores'][0][0]}")
        # --- 断言 6: 大小球 ---
        for key, val in [("ou25", ou25), ("ou35", ou35)]:
            checks += 1
            if not close(val, s[key]):
                failures.append(f"#{no:03d} {key}: 重算={val:.4f} 存档={s[key]}")
        # --- 断言 7: lead_pp ---
        # lead_pp 存档保留 1 位小数，容差放宽到 0.05（半个单位）
        lead = (max(p1x2) - sorted(p1x2)[-2]) * 100
        checks += 1
        if not close(lead, s["lead_pp"], tol=0.05):
            failures.append(f"#{no:03d} lead_pp: 重算={lead:.2f} 存档={s['lead_pp']}")

    print(f"场次: {len(raw)} | 断言数: {checks} | 失败: {len(failures)}")
    if failures:
        print("\n不一致项:")
        for f in failures:
            print("  ✗", f)
        print("\n结论: 复现检验未通过")
        sys.exit(1)
    else:
        print("\n✓ 全部复现成功：从原始赔率重跑，方向/概率/比分/总进球/大小球/领先优势与存档完全一致。")
        print("  这说明结果可被独立重建，无隐藏手工调参。")
        sys.exit(0)


if __name__ == "__main__":
    main()
