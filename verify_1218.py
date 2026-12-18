#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-18 周五8场独立复现：让球方向试算 + 双约束逐字段重算 + 16组互校校验"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def find(fname, sub):
    for p in (os.path.join(HERE, 'snapshot_1218', fname),
              os.path.join(HERE, sub, fname), os.path.join(HERE, fname)):
        if os.path.exists(p): return p
    return os.path.join(HERE, sub, fname)
sys.path.insert(0, os.path.dirname(find('goals_engine_v2.py', 'engine')))
import goals_engine_v2 as G

ms = json.load(open(find('matches_1218.json', 'data'), encoding='utf-8'))
rs = json.load(open(find('preds_1218_result.json', 'data'), encoding='utf-8'))
cc = json.load(open(find('skill_crosscheck_1218.json', 'data'), encoding='utf-8'))
assert len(ms) == len(rs) == 8 and len(cc['rows']) == 8, '场次不符'
assert cc['n_odds_sets'] == 16 and cc['all_match'] is True, '互校未全通过'
assert cc['max_abs_prob_diff'] < 1e-5, '互校偏差超阈值'
checks = 0
for m, r, c in zip(ms, rs, cc['rows']):
    assert c['no'] == m['no'] and c['home'] == m['home'], '互校场次错配'
    jc = m['jc']; P0 = G.shin_devig(jc['p0'])[0]; P1 = G.shin_devig(jc['ph'])[0]
    # 互校两组
    for tag, odds in (('不让球', jc['p0']), ('让球', jc['ph'])):
        p = c['pairs'][tag]
        lp, _, _ = G.shin_devig(odds)
        for got, exp in zip(p['local_fair'], lp):
            assert abs(got - exp) < 5e-7, f"{m['no']} {tag} 本地去水存档不符"; checks += 1
        for a, b in zip(p['github_fair'], p['local_fair']):
            assert abs(a - b) < 1e-5, f"{m['no']} {tag} 新旧引擎不符"; checks += 1
        assert p['match'] is True; checks += 1
    # 让球方向试算验证：存档方向应为 RMSE 更低者
    trials = [(h, G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])['rmse']) for h in (-1, 1)]
    best_h = min(trials, key=lambda t: t[1])[0]
    assert r['hcap_chosen'] == best_h, f"{m['no']} 让球方向判定不符"; checks += 1
    assert abs(trials[0][1] - trials[1][1]) > 0.05, f"{m['no']} 方向判定不够显著"; checks += 1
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
    print(f"场{m['no']} {m['home']}-{m['away']} 让{h:+d} 双约束 RMSE={fit['rmse']:.4f} OK")
print(f"PASS: 8场双盘口互校+方向判定+主拟合复现，共{checks}项断言通过")
