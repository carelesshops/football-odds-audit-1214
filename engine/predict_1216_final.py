#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-16 20:02终盘5场：双盘口双约束 / 仅让球盘单约束 + 可辨识性诊断"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import goals_engine_v2 as G

BASE = os.path.dirname(os.path.abspath(__file__))
ms = json.load(open(os.path.join(BASE, 'matches_1216_final.json'), encoding='utf-8'))
out = []
for m in ms:
    jc = m['jc']; ph = jc['ph']; h = float(jc['hcap'])
    P1 = G.shin_devig(ph)[0]
    dual = jc['p0'] is not None
    if dual:
        P0 = G.shin_devig(jc['p0'])[0]
        fit = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
        mat = fit['mat']
        ph_, pd_, pa_ = G.outcome_probs(mat)
        hc = G.hcap_outcome_probs(mat, h)
        tot = G.totals_from_mat(mat)
        top = G.top_scores(mat, k=6)
        ml = sum((i + j) * mat[i][j] for i in range(9) for j in range(9))
        ident = '双约束（不让球+让球）'
    else:
        P0 = None
        fit = G.fit_lambda([('rq', h, tuple(P1))])
        mat = fit['mat']
        ph_ = pd_ = pa_ = None  # 没有不让球盘，不给1X2方向
        hc = G.hcap_outcome_probs(mat, h)
        tot = G.totals_from_mat(mat)
        top = G.top_scores(mat, k=6)
        ml = sum((i + j) * mat[i][j] for i in range(9) for j in range(9))
        # 可辨识性诊断：让球盘只约束净胜球差，扫描不同总进球水平看让球误差
        diag = []
        for mu in (2.0, 2.5, 3.0, 3.5, 4.0, 4.5):
            # 固定比例 lh/la 使总进球≈mu，且净胜球差保持拟合值
            diff = fit['lh'] - fit['la']
            la = (mu - diff) / 2; lh = la + diff
            if 0.15 <= la <= 4.0 and 0.15 <= lh <= 4.5:
                m2 = G.sarmanov_matrix(lh, la, 0, 0, 0, kmax=8)
                pp = G.hcap_outcome_probs(m2, h)
                err = sum((a - b) ** 2 for a, b in zip(pp, P1)) ** 0.5
                diag.append({'mu': mu, 'lh': round(lh, 3), 'la': round(la, 3),
                             'hcap_rmse': round(err, 5),
                             'hcap_prob': [round(x, 4) for x in pp]})
        ident = '仅让球单约束；总进球与不让球方向不可辨识'
    row = {
        'no': m['no'], 'code': m['code'], 'league': m['league'], 'home': m['home'], 'away': m['away'],
        'home_rank': m['home_rank'], 'away_rank': m['away_rank'], 'kickoff': m['kickoff'],
        'match_id': m['match_id'], 'jc': jc, 'board_type': m['board_type'], 'note': m['note'],
        'P0': None if P0 is None else [round(x, 4) for x in P0],
        'P1': [round(x, 4) for x in P1],
        'fit': {'lh': round(fit['lh'], 3), 'la': round(fit['la'], 3),
                'rmse': round(fit['rmse'], 4), 'rho': fit['rho']},
        'model_1x2': None if not dual else [round(x, 4) for x in (ph_, pd_, pa_)],
        'model_pick': None if not dual else ['主', '平', '客'][[ph_, pd_, pa_].index(max(ph_, pd_, pa_))],
        'model_hcap': [round(x, 4) for x in hc],
        'mu_home': round(sum(i * mat[i][j] for i in range(9) for j in range(9)), 3),
        'mu_away': round(sum(j * mat[i][j] for i in range(9) for j in range(9)), 3),
        'mu_total': round(ml, 3),
        'totals': {str(k): round(v, 4) for k, v in tot.items()},
        'top_scores': top,
        'ou25': round(sum(v for k, v in tot.items() if k >= 3), 4),
        'lead_pp': None if not dual else round((max(ph_, pd_, pa_) - sorted([ph_, pd_, pa_])[-2]) * 100, 1),
        'identifiability': ident,
    }
    if not dual:
        row['ident_diag'] = diag
    out.append(row)
    tag = f"{m['no']:>2} {m['home'][:6]:<6}-{m['away'][:6]:<6}"
    if dual:
        print(f"{tag} 双约束 λ={fit['lh']:.2f}/{fit['la']:.2f} 1X2={ph_*100:.0f}/{pd_*100:.0f}/{pa_*100:.0f} "
              f"让{int(h):+d}={hc[0]*100:.0f}/{hc[1]*100:.0f}/{hc[2]*100:.0f} 比分={top[0][0]} μ={ml:.2f} RMSE={fit['rmse']:.4f}")
    else:
        print(f"{tag} 单约束 λ={fit['lh']:.2f}/{fit['la']:.2f} 让{int(h):+d}={hc[0]*100:.0f}/{hc[1]*100:.0f}/{hc[2]*100:.0f} "
              f"[1X2/比分不可辨识] RMSE={fit['rmse']:.4f}")
        print('    诊断(不同μ下让球误差):', [(d['mu'], d['hcap_rmse']) for d in row['ident_diag']])

json.dump(out, open(os.path.join(BASE, 'preds_1216_final_result.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('SAVED preds_1216_final_result.json')
