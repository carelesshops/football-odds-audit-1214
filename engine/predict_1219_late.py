#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-19 晚场终盘11场：双盘口双约束拟合 + 让球方向 -2/-1/+1/+2 试算选优 + 早盘→终盘迁移对比。"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, '..', 'data')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(DATA, 'matches_1219_late.json'), encoding='utf-8'))
out = []
for m in ms:
    jc = m['jc']; ph = jc['ph']; p0 = jc['p0']
    P1 = G.shin_devig(ph)[0]
    P0 = G.shin_devig(p0)[0]
    # 早盘迁移：早盘两组 Shin 公平概率，用于对比方向是否动摇
    op = m.get('open')
    P0o = G.shin_devig(op['p0'])[0] if op else None
    P1o = G.shin_devig(op['ph'])[0] if op else None
    marked = m.get('hcap_marked')
    cand = list(dict.fromkeys([marked, -2, -1, 1, 2]))
    cand = [c for c in cand if c is not None]
    trials = []
    for h in cand:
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
    srt = sorted(t['rmse'] for t in trials)
    # 早盘同方向拟合，用于对比 1X2 漂移
    drift = None
    if P0o and P1o:
        fo = G.fit_lambda([('spf', tuple(P0o)), ('rq', h, tuple(P1o))])
        oo = G.outcome_probs(fo['mat'])
        drift = {
            'open_1x2': [round(x, 4) for x in oo],
            'late_1x2': [round(x, 4) for x in (ph_, pd_, pa_)],
            'open_pick': ['主', '平', '客'][list(oo).index(max(oo))],
            'late_pick': ['主', '平', '客'][[ph_, pd_, pa_].index(max(ph_, pd_, pa_))],
            'pick_flip': ['主', '平', '客'][list(oo).index(max(oo))] != ['主', '平', '客'][[ph_, pd_, pa_].index(max(ph_, pd_, pa_))],
            'open_p0_fair': [round(x, 4) for x in P0o],
            'late_p0_fair': [round(x, 4) for x in P0],
            'open_rmse': round(fo['rmse'], 4),
        }
    row = {
        'no': m['no'], 'code': m['code'], 'league': m['league'], 'home': m['home'], 'away': m['away'],
        'home_rank': m['home_rank'], 'away_rank': m['away_rank'], 'kickoff': m['kickoff'], 'match_id': m['match_id'],
        'jc': jc, 'open': op, 'board_type': m['board_type'], 'note': m['note'],
        'hcap_marked': marked, 'hcap_chosen': h, 'hcap_agree': (h == marked),
        'hcap_trials': trials,
        'hcap_gap': round(srt[1] - srt[0], 5) if len(srt) > 1 else None,
        'P0': [round(x, 4) for x in P0], 'P1': [round(x, 4) for x in P1],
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
        'drift': drift,
        'identifiability': '双约束（不让球+让球）',
    }
    out.append(row)
    tag = f"{m['no']:>2} {m['home'][:6]}-{m['away'][:6]}"
    flip = f"迁移{'翻转' if drift and drift['pick_flip'] else '一致'}" if drift else ''
    print(f"{tag} 图中标{marked:+d} 试算选{h:+d}{'✓' if h==marked else '✗分歧'} "
          f"(RMSE {best['rmse']:.4f} gap {row['hcap_gap']}) λ={fit['lh']:.2f}/{fit['la']:.2f} "
          f"1X2={ph_*100:.0f}/{pd_*100:.0f}/{pa_*100:.0f} 让={hc[0]*100:.0f}/{hc[1]*100:.0f}/{hc[2]*100:.0f} "
          f"TOP={top[0][0]} μ={ml:.2f} {flip}")

json.dump(out, open(os.path.join(DATA, 'preds_1219_late_result.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('SAVED preds_1219_late_result.json')
