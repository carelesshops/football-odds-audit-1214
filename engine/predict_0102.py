#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2027-01-02 周六16场：Shin 去水 + 双盘口双约束拟合 + 让球线 -3/-2/-1/+1/+2 全候选试算。
15 场为竞彩双盘口；周六017 不让球未开售，仅让+2 一行 → 单约束欠定场，
单独标注 identifiability，不与双约束场并列口径。
唯一比分规则：先取三向模型概率最高的赛果类别，再取该类别内概率最高的单一比分。
全程分离 model_hcap（模型让球结果分布）与 P1（竞彩让球行去水概率）两层口径。
"""
import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_0102')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(DATA, 'matches_0102.json'), encoding='utf-8'))['matches']
ext_path = os.path.join(SNAP, 'external_anchor_0102.json')
ext = json.load(open(ext_path, encoding='utf-8'))['matches'] if os.path.exists(ext_path) else {}
CAND = [-3, -2, -1, 1, 2]
CATS = ['主胜', '平局', '客胜']
out = []
finals = []

def cat_of(s):
    i, j = map(int, s.split('-'))
    return CATS[0] if i > j else (CATS[1] if i == j else CATS[2])

for m in ms:
    jc = m['jc']; ph = jc['ph']; p0 = jc['p0']
    P1 = G.shin_devig(ph)[0]
    marked = jc['hcap_marked']
    dual = p0 is not None
    P0 = G.shin_devig(p0)[0] if dual else None
    trials = []
    if dual:
        for h in CAND:
            f = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
            trials.append({'h': h, 'rmse': round(f['rmse'], 5), 'lh': round(f['lh'], 3), 'la': round(f['la'], 3)})
        best = min(trials, key=lambda t: t['rmse'])
        h = best['h']
        fit = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
        gap = round(sorted(t['rmse'] for t in trials)[1] - best['rmse'], 5)
    else:
        # 单约束欠定：固定图中标注让球线，仅以 rq 行拟合（两参数一约束，欠定，仅作观察）
        h = marked
        fit = G.fit_lambda([('rq', h, tuple(P1))])
        trials = [{'h': marked, 'rmse': round(fit['rmse'], 5), 'lh': round(fit['lh'], 3), 'la': round(fit['la'], 3)}]
        gap = None
    mat = fit['mat']
    op = G.outcome_probs(mat)
    hc = G.hcap_outcome_probs(mat, h)
    tot = G.totals_from_mat(mat)
    top = G.top_scores(mat, k=8)
    cells = sorted([(f'{i}-{j}', mat[i][j] * 100) for i in range(9) for j in range(9)], key=lambda kv: -kv[1])
    fav = CATS[list(op).index(max(op))]
    inb = [(s, p) for s, p in cells if cat_of(s) == fav]
    pick, pickp = inb[0]
    runner, runnerp = inb[1]
    e = ext.get(m['code']) or {}
    anchor = e.get('eu_latest_fair')
    excheck = {
        'eu_latest': e.get('eu_latest'),
        'eu_fair': anchor,
        'jc_fair': ([round(x, 5) for x in P0] if P0 else None),
        'n_odds_records': e.get('n_odds_records', 0),
        'n_companies': e.get('n_companies', 0),
        'n_same_as_jc': e.get('n_same_as_jc', 0),
        'same_companies': e.get('same_companies', []),
        'n_same_loose_2of3': e.get('n_same_loose_2of3', 0),
        'max_abs_pp_vs_jc': (round(max(abs(a - b) for a, b in zip(anchor, P0)) * 100, 2) if (anchor and P0) else None),
        'direction_agree': (anchor.index(max(anchor)) == P0.index(max(P0))) if (anchor and P0) else None,
        'eu_move_delta_pp': (e.get('eu_liquidity_move') or {}).get('delta_pp'),
        'eu_move_company': (e.get('eu_liquidity_move') or {}).get('company'),
        'eu_move_n_points': (e.get('eu_liquidity_move') or {}).get('n_points'),
        'eu_move_window': [(e.get('eu_liquidity_move') or {}).get('from'), (e.get('eu_liquidity_move') or {}).get('to')],
        'platform_predict_types': sorted({p.get('predict_type') for p in e.get('platform_predictions', [])}),
        'n_platform_models': len(e.get('platform_predictions', [])),
        'external_coverage': ('本场有平台多公司三向指数与模型预测记录' if e.get('n_odds_records')
                             else ('本场平台指数池未覆盖，仅有平台模型预测记录' if e else '本批平台快照未覆盖本场')),
    }
    row = {
        'no': m['no'], 'code': m['code'], 'league': m['league'], 'home': m['home'], 'away': m['away'],
        'home_rank': m['home_rank'], 'away_rank': m['away_rank'], 'deadline': m['deadline'],
        'jc': jc, 'note': m.get('note'),
        'hcap_marked': marked, 'hcap_chosen': h, 'hcap_agree': (h == marked), 'hcap_trials': trials,
        'hcap_gap': gap,
        'P0': ([round(x, 4) for x in P0] if P0 else None),
        'P1': [round(x, 4) for x in P1],
        'fit': {'lh': round(fit['lh'], 3), 'la': round(fit['la'], 3),
                'rmse': round(fit['rmse'], 4), 'rho': fit['rho'], 'n_constraints': fit['n_constraints']},
        'model_1x2': [round(x, 4) for x in op],
        'model_pick': fav,
        'model_hcap': [round(x, 4) for x in hc],
        'P1_pick': CATS[list(P1).index(max(P1))],
        'model_hcap_pick': CATS[list(hc).index(max(hc))],
        'mu_home': round(sum(i * mat[i][j] for i in range(9) for j in range(9)), 3),
        'mu_away': round(sum(j * mat[i][j] for i in range(9) for j in range(9)), 3),
        'mu_total': round(sum((i + j) * mat[i][j] for i in range(9) for j in range(9)), 3),
        'totals': {str(k): round(v, 4) for k, v in tot.items()},
        'top_scores': top,
        'ou25': round(sum(v for k, v in tot.items() if k >= 3), 4),
        'tail_ge7': round(sum(v for k, v in tot.items() if k >= 7) * 100, 2),
        'tail_0': round(tot.get(0, 0) * 100, 2),
        'lead_pp': round((max(op) - sorted(op)[-2]) * 100, 1),
        'final_score': pick, 'final_score_prob_pct': round(pickp, 2),
        'final_score_cat': fav, 'final_score_cat_prob_pct': round(max(op) * 100, 2),
        'final_runner_same_cat': runner, 'final_runner_same_cat_prob_pct': round(runnerp, 2),
        'global_mode': cells[0][0], 'global_mode_prob_pct': round(cells[0][1], 2),
        'external_check': excheck,
        'identifiability': ('双约束（竞彩不让球+让球）；平台外部源仅作方向一致性检查，不参与拟合' if dual
                            else '单约束欠定（不让球未开售，仅让+2 一行拟合，观察级）'),
        'dual_line': dual,
    }
    out.append(row)
    finals.append({'no': m['no'], 'code': m['code'], 'league': m['league'],
                   'home': m['home'], 'away': m['away'],
                   'final_score': pick, 'final_score_prob_pct': round(pickp, 2),
                   'spf_pick': fav, 'spf_prob_pct': round(max(op) * 100, 2),
                   'hcap_marked': marked, 'hcap_chosen': h,
                   'P1_pick': row['P1_pick'], 'P1': [round(x, 4) for x in P1],
                   'model_hcap_pick': row['model_hcap_pick'], 'model_hcap': [round(x, 4) for x in hc],
                   'cat_runner': runner, 'cat_runner_prob_pct': round(runnerp, 2),
                   'global_mode': cells[0][0], 'global_mode_prob_pct': round(cells[0][1], 2),
                   'dual_line': dual,
                   'rule': '三向模型概率最高类别内取概率最高单一比分'})
    gap_s = f"{gap:.4f}" if gap is not None else '单约束'
    print(f"{m['code']} {m['home'][:5]}-{m['away'][:5]} 图中标{marked:+d} 选{h:+d}{'OK' if h==marked else 'XX'} "
          f"(RMSE {fit['rmse']:.4f} gap {gap_s}) λ={fit['lh']:.2f}/{fit['la']:.2f} "
          f"1X2={op[0]*100:.0f}/{op[1]*100:.0f}/{op[2]*100:.0f} "
          f"让={hc[0]*100:.0f}/{hc[1]*100:.0f}/{hc[2]*100:.0f} "
          f"唯一={pick}({pickp:.2f}%) {fav} μ={row['mu_total']:.2f} 外部={excheck['n_odds_records']}条")

json.dump(out, open(os.path.join(DATA, 'preds_0102_result.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'generated_at': __import__('datetime').datetime.now().isoformat(timespec='seconds'),
           'rule': '三向模型概率最高类别内取概率最高单一比分；胜平负按不让球模型三向概率最大值',
           'caliber': ('唯一比分为单一比分格最高频代表点，其概率为约 9%~16% 量级（以本批实测为准），不等于高置信判断；'
                       '不让球胜平负与让球结算集合分列，P1 与 model_hcap 不得混用；'
                       '周六017 为单约束欠定场，结论仅观察级。'),
           'matches': finals},
          open(os.path.join(DATA, 'final_scores_0102.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
dual_n = sum(1 for r in out if r['dual_line'])
print('SAVED preds_0102_result.json & final_scores_0102.json; 双约束场', dual_n, '让球线一致',
      sum(r['hcap_agree'] for r in out if r['dual_line']), '/', dual_n)
