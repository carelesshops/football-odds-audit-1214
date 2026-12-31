#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-31 周四1场：Shin 去水 + 双盘口双约束拟合 + 让球方向 -3/-2/-1/+1/+2 全候选试算。
本批 1 场，竞彩双盘口（不让球+让球），无单盘口欠定场；
候选让球方向 -3/-2/-1/+1/+2 全试算，外部平台欧系指数仅作方向一致性检查、不参与拟合；
全程分离 model_hcap（模型让球结果分布）与 P1（竞彩让球行去水概率）两层数值口径。
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_1231')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(DATA, 'matches_1231.json'), encoding='utf-8'))
ext_path = os.path.join(SNAP, 'external_anchor_1231.json')
ext = json.load(open(ext_path, encoding='utf-8'))['matches'] if os.path.exists(ext_path) else {}
CAND = [-3, -2, -1, 1, 2]
out = []

for m in ms:
    jc = m['jc']; ph = jc['ph']; p0 = jc['p0']
    P1 = G.shin_devig(ph)[0]
    P0 = G.shin_devig(p0)[0]
    marked = m['hcap_marked']
    trials = []
    for h in CAND:
        f = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
        trials.append({'h': h, 'rmse': round(f['rmse'], 5), 'lh': round(f['lh'], 3), 'la': round(f['la'], 3)})
    best = min(trials, key=lambda t: t['rmse'])
    h = best['h']
    fit = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
    mat = fit['mat']
    op = G.outcome_probs(mat)
    hc = G.hcap_outcome_probs(mat, h)
    tot = G.totals_from_mat(mat)
    top = G.top_scores(mat, k=6)
    ml = sum((i + j) * mat[i][j] for i in range(9) for j in range(9))
    srt = sorted(t['rmse'] for t in trials)
    e = ext.get(m['code']) or {}
    anchor = e.get('eu_latest_fair')
    excheck = {
        'eu_latest': e.get('eu_latest'),
        'eu_fair': anchor,
        'jc_fair': [round(x, 5) for x in P0],
        'n_odds_records': e.get('n_odds_records', 0),
        'n_companies': e.get('n_companies', 0),
        'max_abs_pp_vs_jc': (round(max(abs(a - b) for a, b in zip(anchor, P0)) * 100, 2) if anchor else None),
        'direction_agree': (anchor.index(max(anchor)) == P0.index(max(P0))) if anchor else None,
        'eu_move_delta_pp': (e.get('eu_liquidity_move') or {}).get('delta_pp'),
        'eu_move_company': (e.get('eu_liquidity_move') or {}).get('company'),
        'eu_move_window': [(e.get('eu_liquidity_move') or {}).get('from'), (e.get('eu_liquidity_move') or {}).get('to')],
        'platform_predict_types': sorted({p.get('predict_type') for p in e.get('platform_predictions', [])}),
        'n_platform_models': len(e.get('platform_predictions', [])), 'n_same_as_jc': e.get('n_same_as_jc', 0),
        'external_coverage': ('本场有平台多公司三向指数与/或模型预测记录' if e else '本批平台快照未覆盖本场'),
    }
    row = {
        'no': m['no'], 'code': m['code'], 'league': m['league'], 'home': m['home'], 'away': m['away'],
        'home_rank': m['home_rank'], 'away_rank': m['away_rank'], 'kickoff': m['kickoff'],
        'match_id': m['match_id'], 'jc': jc, 'board_type': m['board_type'], 'note': m['note'],
        'hcap_marked': marked, 'hcap_chosen': h, 'hcap_agree': (h == marked), 'hcap_trials': trials,
        'hcap_gap': round(srt[1] - srt[0], 5),
        'P0': [round(x, 4) for x in P0], 'P1': [round(x, 4) for x in P1],
        'fit': {'lh': round(fit['lh'], 3), 'la': round(fit['la'], 3),
                'rmse': round(fit['rmse'], 4), 'rho': fit['rho'], 'n_constraints': fit['n_constraints']},
        'model_1x2': [round(x, 4) for x in op],
        'model_pick': ['主', '平', '客'][list(op).index(max(op))],
        'model_hcap': [round(x, 4) for x in hc],
        'mu_home': round(sum(i * mat[i][j] for i in range(9) for j in range(9)), 3),
        'mu_away': round(sum(j * mat[i][j] for i in range(9) for j in range(9)), 3),
        'mu_total': round(ml, 3),
        'totals': {str(k): round(v, 4) for k, v in tot.items()},
        'top_scores': top,
        'ou25': round(sum(v for k, v in tot.items() if k >= 3), 4),
        'lead_pp': round((max(op) - sorted(op)[-2]) * 100, 1),
        'external_check': excheck,
        'identifiability': '双约束（竞彩不让球+让球）；平台外部源仅作方向一致性检查，不参与拟合',
    }
    out.append(row)
    print(f"{m['no']:>2} {m['home'][:6]}-{m['away'][:6]} 图中标{marked:+d} 试算选{h:+d}{'OK' if h==marked else 'XX分歧'} "
          f"(RMSE {best['rmse']:.4f} gap {row['hcap_gap']:.4f}) λ={fit['lh']:.2f}/{fit['la']:.2f} "
          f"1X2={op[0]*100:.0f}/{op[1]*100:.0f}/{op[2]*100:.0f} "
          f"让={hc[0]*100:.0f}/{hc[1]*100:.0f}/{hc[2]*100:.0f} TOP={top[0][0]} μ={ml:.2f} "
          f"外部覆盖={excheck['n_odds_records']}条/{excheck['n_platform_models']}模型")

json.dump(out, open(os.path.join(DATA, 'preds_1231_result.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('SAVED preds_1231_result.json; 方向一致', sum(r['hcap_agree'] for r in out), '/', len(out))
