#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-19 晚场终盘11场独立复现：让球方向试算 + 图中标注核验 + 双约束逐字段重算 + 早盘迁移 + 22组互校校验"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def find(fname, sub):
    for p in (os.path.join(HERE, 'snapshot_1219_late', fname),
              os.path.join(HERE, sub, fname), os.path.join(HERE, fname)):
        if os.path.exists(p): return p
    return os.path.join(HERE, sub, fname)
sys.path.insert(0, os.path.dirname(find('goals_engine_v2.py', 'engine')))
import goals_engine_v2 as G

ms = json.load(open(find('matches_1219_late.json', 'data'), encoding='utf-8'))
rs = json.load(open(find('preds_1219_late_result.json', 'data'), encoding='utf-8'))
cc = json.load(open(find('skill_crosscheck_1219_late.json', 'data'), encoding='utf-8'))
assert len(ms) == len(rs) == 11 and len(cc['rows']) == 11, '场次不符'
assert cc['n_odds_sets'] == 22 and cc['all_match'] is True, '互校未全通过'
assert cc['max_abs_prob_diff'] < 1e-5, '互校偏差超阈值'
checks = 0
for m, r, c in zip(ms, rs, cc['rows']):
    assert c['no'] == m['no'] and c['home'] == m['home'], '互校场次错配'
    jc = m['jc']; P0 = G.shin_devig(jc['p0'])[0]; P1 = G.shin_devig(jc['ph'])[0]
    for tag, odds in (('不让球', jc['p0']), ('让球', jc['ph'])):
        p = c['pairs'][tag]
        lp, _, _ = G.shin_devig(odds)
        for got, exp in zip(p['local_fair'], lp):
            assert abs(got - exp) < 5e-7, f"{m['no']} {tag} 本地去水存档不符"; checks += 1
        for a, b in zip(p['github_fair'], p['local_fair']):
            assert abs(a - b) < 1e-5, f"{m['no']} {tag} 新旧引擎不符"; checks += 1
        assert p['match'] is True; checks += 1
    marked = m['hcap_marked']
    cand = list(dict.fromkeys([marked, -2, -1, 1, 2]))
    trials = [(h, G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])['rmse']) for h in cand]
    best_h = min(trials, key=lambda t: t[1])[0]
    assert r['hcap_chosen'] == best_h, f"{m['no']} 让球方向试算不符"; checks += 1
    assert r['hcap_marked'] == marked, f"{m['no']} 图中标注存档不符"; checks += 1
    h = best_h
    fit = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
    mat = fit['mat']
    for got, exp in zip(r['model_hcap'], G.hcap_outcome_probs(mat, h)):
        assert abs(got - exp) < 5e-4, f"{m['no']} 让球概率不符"; checks += 1
    assert abs(r['fit']['lh'] - fit['lh']) < 5e-3 and abs(r['fit']['la'] - fit['la']) < 5e-3, f"{m['no']} λ不符"; checks += 1
    for got, exp in zip(r['model_1x2'], G.outcome_probs(mat)):
        assert abs(got - exp) < 5e-4, f"{m['no']} 1X2不符"; checks += 1
    op = G.outcome_probs(mat)
    assert r['model_pick'] == ['主','平','客'][list(op).index(max(op))], f"{m['no']} pick不符"; checks += 1
    assert fit['rmse'] < 0.02, f"{m['no']} 双约束残差偏高"; checks += 1
    assert abs(r['mu_total'] - sum((i+j)*mat[i][j] for i in range(9) for j in range(9))) < 5e-3, f"{m['no']} μtotal不符"; checks += 1
    # 早盘迁移复现
    if m.get('open'):
        P0o = G.shin_devig(m['open']['p0'])[0]; P1o = G.shin_devig(m['open']['ph'])[0]
        fo = G.fit_lambda([('spf', tuple(P0o)), ('rq', h, tuple(P1o))])
        oo = G.outcome_probs(fo['mat'])
        for got, exp in zip(r['drift']['open_1x2'], oo):
            assert abs(got - exp) < 5e-4, f"{m['no']} 早盘1X2不符"; checks += 1
        assert r['drift']['open_pick'] == ['主','平','客'][list(oo).index(max(oo))], f"{m['no']} 早盘pick不符"; checks += 1
    print(f"场{m['no']:>2} {m['home']}-{m['away']} 图中标{marked:+d} 试算选{h:+d}{'✓' if r['hcap_agree'] else '✗分时'} 双约束 RMSE={fit['rmse']:.4f} OK")
print(f"PASS: 11场双盘口互校+方向交叉核验+主拟合复现+早盘迁移，共{checks}项断言通过")
