#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-30 周三8场独立复现：盘口/方向试算/双约束逐字段重算/24组互校/外部锚一致性全量断言。"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def find(fname, sub):
    for p in (os.path.join(HERE, 'snapshot_1230', fname),
              os.path.join(HERE, sub, fname), os.path.join(HERE, fname)):
        if os.path.exists(p): return p
    return os.path.join(HERE, sub, fname)
sys.path.insert(0, os.path.dirname(find('goals_engine_v2.py', 'engine')))
import goals_engine_v2 as G

ms = json.load(open(find('matches_1230.json', 'data'), encoding='utf-8'))
rs = json.load(open(find('preds_1230_result.json', 'data'), encoding='utf-8'))
cc = json.load(open(find('skill_crosscheck_1230.json', 'data'), encoding='utf-8'))
ext = json.load(open(find('external_anchor_1230.json', 'snapshot_1230'), encoding='utf-8'))['matches']
CAND = [-3, -2, -1, 1, 2]
assert len(ms) == len(rs) == 8 and len(cc['rows']) == 8, '场次不符'
assert cc['n_odds_sets'] == 24 and cc['n_jc_sets'] == 16 and cc['n_external_sets'] == 8, '互校组数不符'
assert cc['all_match'] is True and cc['max_abs_prob_diff'] < 1e-5, '互校未全通过'
checks = 0
def ck(cond, msg):
    global checks
    assert cond, msg
    checks += 1

for m, r, c in zip(ms, rs, cc['rows']):
    ck(c['no'] == m['no'] and c['home'] == m['home'], '互校场次错配')
    jc = m['jc']; P0 = G.shin_devig(jc['p0'])[0]; P1 = G.shin_devig(jc['ph'])[0]
    ck(m['board_type'] == '双盘口' and jc['p0'] is not None, f"{m['no']} 盘口类型不符")
    e = ext[m['code']]
    anchor = e['eu_latest_fair']
    for tag, p in c['pairs'].items():
        odds = p['odds']
        lp, _, _ = G.shin_devig(odds)
        for got, exp in zip(p['local_fair'], lp): ck(abs(got - exp) < 5e-7, f"{m['no']} {tag} 本地去水存档不符")
        for a, b in zip(p['github_fair'], p['local_fair']): ck(abs(a - b) < 1e-5, f"{m['no']} {tag} 新旧引擎不符")
        ck(p['match'] is True, f"{m['no']} {tag} match 未通过")
    ck(set(c['pairs']) == {'竞彩不让球', '竞彩让球', '多公司三向指数锚'}, f"{m['no']} 互校组结构不符")
    if anchor:
        aodds = [e['eu_latest'][k] for k in ('home', 'draw', 'away')]
        ap, _, _ = G.shin_devig(aodds)
        for got, exp in zip(anchor, ap): ck(abs(got - exp) < 5e-5, f"{m['no']} 外部锚存档不符")
    marked = m['hcap_marked']
    trials = [(h, G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])['rmse']) for h in CAND]
    best_h = min(trials, key=lambda t: t[1])[0]
    ck(r['hcap_chosen'] == best_h, f"{m['no']} 让球方向试算不符")
    ck(r['hcap_marked'] == marked, f"{m['no']} 图中标注存档不符")
    ck(len(r['hcap_trials']) == len(CAND), f"{m['no']} 试算候选数不符")
    gap = sorted(t[1] for t in trials)[1] - sorted(t[1] for t in trials)[0]
    ck(abs(r['hcap_gap'] - gap) < 5e-4, f"{m['no']} hcap_gap 不符")
    h = best_h
    fit = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
    mat = fit['mat']
    ck(fit['n_constraints'] == 2, f"{m['no']} 约束数不符")
    for got, exp in zip(r['model_hcap'], G.hcap_outcome_probs(mat, h)):
        ck(abs(got - exp) < 5e-4, f"{m['no']} 让球概率不符")
    ck(abs(r['fit']['lh'] - fit['lh']) < 5e-3 and abs(r['fit']['la'] - fit['la']) < 5e-3, f"{m['no']} λ不符")
    op = G.outcome_probs(mat)
    for got, exp in zip(r['model_1x2'], op): ck(abs(got - exp) < 5e-4, f"{m['no']} 1X2不符")
    ck(r['model_pick'] == ['主', '平', '客'][list(op).index(max(op))], f"{m['no']} pick不符")
    ck(fit['rmse'] < 0.02, f"{m['no']} 双约束残差偏高")
    ck(abs(r['fit']['rmse'] - fit['rmse']) < 5e-4, f"{m['no']} rmse存档不符")
    mu = sum((i + j) * mat[i][j] for i in range(9) for j in range(9))
    ck(abs(r['mu_total'] - mu) < 5e-3, f"{m['no']} μtotal不符")
    ck(abs(r['ou25'] - sum(v for k, v in G.totals_from_mat(mat).items() if k >= 3)) < 5e-4, f"{m['no']} ≥3球不符")
    ck(r['top_scores'][0][0] == G.top_scores(mat, k=6)[0][0], f"{m['no']} TOP1比分不符")
    x = r['external_check']
    ck(x['n_odds_records'] == e['n_odds_records'] and x['n_companies'] == e['n_companies'], f"{m['no']} 外部覆盖计数不符")
    ck(x['n_platform_models'] == len(e['platform_predictions']), f"{m['no']} 平台模型计数不符")
    if anchor:
        d = max(abs(a - b) for a, b in zip(anchor, P0)) * 100
        ck(abs(x['max_abs_pp_vs_jc'] - d) < 5e-2, f"{m['no']} 外部pp差不符")
        ck(x['direction_agree'] == (anchor.index(max(anchor)) == P0.index(max(P0))), f"{m['no']} 方向一致性不符")
    # 本批 8 场全部有外部锚覆盖（比 12-29 的 5/16 显著更好），断言覆盖成立
    ck(anchor is not None, f"{m['no']} 缺外部锚")
    ck(x['max_abs_pp_vs_jc'] is not None and x['eu_fair'] is not None, f"{m['no']} 外部锚字段缺失")
    # 同源记录留痕：本批与竞彩标准三向完全一致者应为 0
    ck(e['n_same_as_jc'] == 0, f"{m['no']} 出现与竞彩三向完全一致的同源记录，需留痕")
    # 平台预测条数与覆盖
    ck(len(e['platform_predictions']) >= 1, f"{m['no']} 无平台预测记录")
    print(f"场{m['no']:>2} {m['home']}-{m['away']} 图中标{marked:+d} 试算选{h:+d}{'✓' if r['hcap_agree'] else '✗分歧'} "
          f"RMSE={fit['rmse']:.4f} gap={r['hcap_gap']} 外部锚={[round(v*100,1) for v in anchor] if anchor else '未覆盖'} OK")
print(f"PASS: 8场双盘口逐字段复现 + 24组互校 + 外部锚一致性核验，共{checks}项断言通过")
