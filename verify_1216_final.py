#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-16 20:02终盘5场独立复现：双盘口逐字段重算 + 单盘口不可辨识性验证 + 互校校验"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def find(fname, sub):
    for p in (os.path.join(HERE, 'snapshot_1216', fname),
              os.path.join(HERE, sub, fname), os.path.join(HERE, fname)):
        if os.path.exists(p): return p
    return os.path.join(HERE, sub, fname)
sys.path.insert(0, os.path.dirname(find('goals_engine_v2.py', 'engine')))
import goals_engine_v2 as G

ms = json.load(open(find('matches_1216_final.json', 'data'), encoding='utf-8'))
rs = json.load(open(find('preds_1216_final_result.json', 'data'), encoding='utf-8'))
cc = json.load(open(find('skill_crosscheck_1216_final.json', 'data'), encoding='utf-8'))
assert len(ms) == len(rs) == 5 and len(cc['rows']) == 5, '场次不符'
assert cc['n_odds_sets'] == 8 and cc['all_match'] is True, '互校未全通过'
assert cc['max_abs_prob_diff'] < 1e-5, '互校偏差超阈值'
checks = 0
for m, r, c in zip(ms, rs, cc['rows']):
    assert c['no'] == m['no'] and c['home'] == m['home'], '互校场次错配'
    jc = m['jc']; h = float(jc['hcap'])
    P1 = G.shin_devig(jc['ph'])[0]
    dual = jc['p0'] is not None
    for tag, odds in ([('不让球', jc['p0'])] if dual else []) + [('让球', jc['ph'])]:
        p = c['pairs'][tag]
        lp, _, _ = G.shin_devig(odds)
        for got, exp in zip(p['local_fair'], lp):
            assert abs(got - exp) < 5e-7, f"{m['no']} {tag} 本地去水存档不符"; checks += 1
        for a, b in zip(p['github_fair'], p['local_fair']):
            assert abs(a - b) < 1e-5, f"{m['no']} {tag} 新旧引擎不符"; checks += 1
        assert p['match'] is True; checks += 1
    targets = [('spf', tuple(G.shin_devig(jc['p0'])[0])), ('rq', h, tuple(P1))] if dual else [('rq', h, tuple(P1))]
    fit = G.fit_lambda(targets)
    mat = fit['mat']
    for got, exp in zip(r['model_hcap'], G.hcap_outcome_probs(mat, h)):
        assert abs(got - exp) < 5e-4, f"{m['no']} 让球概率不符"; checks += 1
    assert abs(r['fit']['lh'] - fit['lh']) < 5e-3 and abs(r['fit']['la'] - fit['la']) < 5e-3, f"{m['no']} λ不符"; checks += 1
    if dual:
        for got, exp in zip(r['model_1x2'], G.outcome_probs(mat)):
            assert abs(got - exp) < 5e-4, f"{m['no']} 1X2不符"; checks += 1
        assert r['model_pick'] == ['主','平','客'][list(G.outcome_probs(mat)).index(max(G.outcome_probs(mat)))], f"{m['no']} pick不符"; checks += 1
    else:
        assert r['model_1x2'] is None and r['model_pick'] is None, f"{m['no']} 单盘口不应给1X2"; checks += 1
        # 不可辨识性断言：至少两组不同 μ 的让球误差都 < 0.05
        good = [d for d in r['ident_diag'] if d['hcap_rmse'] < 0.05]
        assert len(good) >= 2, f"{m['no']} 不可辨识性未证实"; checks += 1
        mus = set(d['mu'] for d in good)
        assert len(mus) >= 2, f"{m['no']} 多μ断言不足"; checks += 1
    print(f"场{m['no']} {m['home']}-{m['away']} {'双约束' if dual else '单约束/不可辨识'} OK")
print(f"PASS: 5场（3双盘+2单盘）互校与主拟合复现，共{checks}项断言通过")
