#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-18 周五8场：全部双盘口。让球方向自动判定（试 -1/+1 选双约束RMSE更低者）。"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import goals_engine_v2 as G

BASE = os.path.dirname(os.path.abspath(__file__))
ms = json.load(open(os.path.join(BASE, 'matches_1218.json'), encoding='utf-8'))
out = []
for m in ms:
    jc = m['jc']; ph = jc['ph']; p0 = jc['p0']
    P1 = G.shin_devig(ph)[0]      # 让球盘去水概率
    P0 = G.shin_devig(p0)[0]      # 不让球盘去水概率
    # ---- 让球方向自动判定：试 -1 / +1，选双约束 RMSE 更小者 ----
    trials = []
    for h in (-1, 1):
        f = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
        trials.append({'h': h, 'rmse': round(f['rmse'], 5), 'lh': f['lh'], 'la': f['la']})
    best = min(trials, key=lambda t: t['rmse'])
    h = best['h']
    fit = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
    mat = fit['mat']
    ph_, pd_, pa_ = G.outcome_probs(mat)
    hc = G.hcap_outcome_probs(mat, h)
    tot = G.totals_from_mat(mat)
    top = G.top_scores(mat, k=6)
    ml = sum((i + j) * mat[i][j] for i in range(9) for j in range(9))
    row = {
        'no': m['no'], 'code': m['code'], 'league': m['league'], 'home': m['home'], 'away': m['away'],
        'home_rank': m['home_rank'], 'away_rank': m['away_rank'], 'kickoff': m['kickoff'], 'match_id': m['match_id'],
        'jc': jc, 'board_type': m['board_type'], 'note': m['note'],
        'hcap_chosen': h,
        'hcap_trials': trials,
        'hcap_gap': round(sorted(t['rmse'] for t in trials)[1] - sorted(t['rmse'] for t in trials)[0], 5),
        'P0': [round(x, 4) for x in P0],
        'P1': [round(x, 4) for x in P1],
        'fit': {'lh': round(fit['lh'], 3), 'la': round(fit['la'], 3),
                'rmse': round(fit['rmse'], 4), 'rho': fit['rho']},
        'model_1x2': [round(x, 4) for x in (ph_, pd_, pa_)],
        'model_pick': ['主', '平', '客'][[ph_, pd_, pa_].index(max(ph_, pd_, pa_))],
        'model_hcap': [round(x, 4) for x in hc],
        'mu_home': round(sum(i * mat[i][j] for i in range(9) for j in range(9)), 3),
        'mu_away': round(sum(j * mat[i][j] for i in range(9) for j in range(9)), 3),
        'mu_total': round(ml, 3),
        'totals': {str(k): round(v, 4) for k, v in tot.items()},
        'top_scores': top,
        'ou25': round(sum(v for k, v in tot.items() if k >= 3), 4),
        'lead_pp': round((max(ph_, pd_, pa_) - sorted([ph_, pd_, pa_])[-2]) * 100, 1),
        'identifiability': '双约束（不让球+让球）',
    }
    out.append(row)
    tag = f"{m['no']:>2} {m['home'][:6]}-{m['away'][:6]}"
    other = next(t for t in trials if t['h'] != h)
    print(f"{tag} 让{h:+d}(RMSE {best['rmse']:.4f} vs 反向{other['h']:+d} {other['rmse']:.4f}) "
          f"λ={fit['lh']:.2f}/{fit['la']:.2f} 1X2={ph_*100:.0f}/{pd_*100:.0f}/{pa_*100:.0f} "
          f"让={hc[0]*100:.0f}/{hc[1]*100:.0f}/{hc[2]*100:.0f} TOP={top[0][0]} μ={ml:.2f}")

json.dump(out, open(os.path.join(BASE, 'preds_1218_result.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('SAVED preds_1218_result.json')
