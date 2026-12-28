#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-28 周一4场：Shin 去水 + 双约束拟合 + 让球方向试算 + 独立外部锚交叉核验。
与既往批次差异：
  1) 3 场双盘口（不让球+让球）按 -3/-2/-1/+1/+2 全候选试算选优，不盲信图中标记；
  2) 场 4 竞彩非让球未开售、仅 -2 让球盘，单约束欠定 → 以本批实时平台欧系指数
     （/api/odds 最新三向，独立市场源）Shin 去水后作外生 1X2 锚，构成双约束；
     同时保留「无锚单约束」对照，明确标注锚的外生性与口径差异；
  3) 每场记录独立外部源一致性检查（欧系指数去水概率 vs 竞彩去水概率，pp 差异）与
     同公司迁移 delta_pp、平台模型预测方向，均不参与拟合、只作方向一致性检查。
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_1228')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(DATA, 'matches_1228.json'), encoding='utf-8'))
ext = json.load(open(os.path.join(SNAP, 'external_anchor_1228.json'), encoding='utf-8'))['matches']
CAND = [-3, -2, -1, 1, 2]
out = []

for m in ms:
    jc = m['jc']; ph = jc['ph']; p0 = jc['p0']
    P1 = G.shin_devig(ph)[0]
    P0 = G.shin_devig(p0)[0] if p0 else None
    e = ext[m['code']]
    anchor = e['eu_latest_fair']
    marked = m['hcap_marked']
    dual = P0 is not None
    # 拟合目标：双盘口用竞彩 SPF + RQ；单盘口用外部欧指锚 + RQ
    trials = []
    for h in CAND:
        f = G.fit_lambda([('spf', tuple(P0 if dual else anchor)), ('rq', h, tuple(P1))])
        trials.append({'h': h, 'rmse': round(f['rmse'], 5), 'lh': round(f['lh'], 3), 'la': round(f['la'], 3)})
    best = min(trials, key=lambda t: t['rmse'])
    h = best['h']
    fit = G.fit_lambda([('spf', tuple(P0 if dual else anchor)), ('rq', h, tuple(P1))])
    mat = fit['mat']
    op = G.outcome_probs(mat)
    hc = G.hcap_outcome_probs(mat, h)
    tot = G.totals_from_mat(mat)
    top = G.top_scores(mat, k=6)
    ml = sum((i + j) * mat[i][j] for i in range(9) for j in range(9))
    srt = sorted(t['rmse'] for t in trials)
    # 无锚单约束对照（仅单盘口场需要，用于证明欠定）
    underdet = None
    if not dual:
        u = G.fit_lambda([('rq', marked, tuple(P1))])
        uo = G.outcome_probs(u['mat'])
        underdet = {'rmse': round(u['rmse'], 5), 'lh': round(u['lh'], 3), 'la': round(u['la'], 3),
                    'model_1x2': [round(x, 4) for x in uo],
                    'note': '仅让球单约束时 λ 由网格起点决定、残差近 0，方向不可识别；不采用为结论'}
    # 外部一致性（不参与拟合）
    mv = e['eu_liquidity_move'] or {}
    excheck = {
        'eu_latest': e['eu_latest'], 'eu_fair': anchor,
        'jc_fair': [round(x, 5) for x in P0] if dual else None,
        'max_abs_pp_vs_jc': round(max(abs(a - b) for a, b in zip(anchor, P0)) * 100, 2) if dual else None,
        'direction_agree': (anchor.index(max(anchor)) == P0.index(max(P0))) if dual else None,
        'eu_move_delta_pp': mv.get('delta_pp'), 'eu_move_company': mv.get('company'),
        'eu_move_window': [mv.get('from'), mv.get('to')],
        'platform_predict_types': sorted({p['predict_type'] for p in e['platform_predictions']}),
        'n_platform_models': len(e['platform_predictions']),
    }
    row = {
        'no': m['no'], 'code': m['code'], 'league': m['league'], 'home': m['home'], 'away': m['away'],
        'home_rank': m['home_rank'], 'away_rank': m['away_rank'], 'kickoff': m['kickoff'],
        'match_id': m['match_id'], 'jc': jc, 'board_type': m['board_type'], 'note': m['note'],
        'hcap_marked': marked, 'hcap_chosen': h, 'hcap_agree': (h == marked), 'hcap_trials': trials,
        'hcap_gap': round(srt[1] - srt[0], 5),
        'P0': [round(x, 4) for x in P0] if dual else None, 'P1': [round(x, 4) for x in P1],
        'anchor_fair': anchor,
        'anchor_source': (None if dual else '平台 /api/odds 最新三向欧系指数 Shin 去水（独立外生锚）'),
        'underdetermined_single_board': underdet,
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
        'identifiability': '双约束（竞彩不让球+让球）' if dual else '双约束（外部欧指锚+竞彩让球；竞彩非让球未开售）',
    }
    out.append(row)
    print(f"{m['no']:>2} {m['home'][:6]}-{m['away'][:6]} 图中标{marked:+d} 试算选{h:+d}{'✓' if h==marked else '✗分歧'} "
          f"(RMSE {best['rmse']:.4f} gap {row['hcap_gap']}) λ={fit['lh']:.2f}/{fit['la']:.2f} "
          f"1X2={op[0]*100:.0f}/{op[1]*100:.0f}/{op[2]*100:.0f} "
          f"让={hc[0]*100:.0f}/{hc[1]*100:.0f}/{hc[2]*100:.0f} TOP={top[0][0]} μ={ml:.2f} "
          f"外部pp差={excheck['max_abs_pp_vs_jc']}")

json.dump(out, open(os.path.join(DATA, 'preds_1228_result.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('SAVED preds_1228_result.json')
