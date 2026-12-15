#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-16 技能互校独立复现：校验 crosscheck 存档、证据存档与本地引擎重算一致"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))

def find(fname, sub):
    # 本地：snapshot_1216/ 或根目录；仓库：snapshot_1216/ 或 data/
    for p in (os.path.join(HERE, 'snapshot_1216', fname),
              os.path.join(HERE, sub, fname),
              os.path.join(HERE, fname)):
        if os.path.exists(p): return p
    return os.path.join(HERE, 'snapshot_1216', fname)

sys.path.insert(0, os.path.dirname(find('goals_engine_v2.py', 'engine')))
import goals_engine_v2 as G

ms = json.load(open(find('matches_1216.json', 'data'), encoding='utf-8'))
rs = json.load(open(find('preds_1216_result.json', 'data'), encoding='utf-8'))
cc = json.load(open(find('skill_crosscheck_1216.json', 'data'), encoding='utf-8'))
ev = json.load(open(find('skill_evidence.json', 'data'), encoding='utf-8'))
assert len(ms) == len(rs) == 5 and len(cc['rows']) == 5, '场次不符'
assert cc['n_odds_sets'] == 10 and cc['all_match'] is True, '互校未全通过'
assert cc['max_abs_prob_diff'] < 1e-5, '互校偏差超阈值'
checks = 0
for m, r, c in zip(ms, rs, cc['rows']):
    assert c['no'] == m['no'] and c['home'] == m['home'] and c['away'] == m['away'], '互校场次错配'
    for tag, odds in [('不让球', m['jc']['p0']), ('让球', m['jc']['ph'])]:
        p = c['pairs'][tag]
        lp, lz, lq = G.shin_devig(odds)
        for got, exp in zip(p['local_fair'], lp):
            assert abs(got - exp) < 5e-7, f"{m['no']} {tag} 本地公平概率存档不符"; checks += 1
        for a, b in zip(p['github_fair'], p['local_fair']):
            assert abs(a - b) < 1e-5, f"{m['no']} {tag} 新旧引擎不符"; checks += 1
        assert abs(float(p['local_shin_z']) - lz) < 1e-6, f"{m['no']} {tag} z不符"; checks += 1
        assert p['match'] is True, f"{m['no']} {tag} 未标记一致"; checks += 1
    # 主拟合结果仍复现
    h = float(m['jc']['hcap'])
    P0 = G.shin_devig(m['jc']['p0'])[0]; P1 = G.shin_devig(m['jc']['ph'])[0]
    fit = G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])
    for got, exp in zip(r['model_1x2'], G.outcome_probs(fit['mat'])):
        assert abs(got - exp) < 5e-4, f"{m['no']} 1X2不符"; checks += 1
print(f"PASS: 5场10组赔率技能互校 + 主拟合复现，共{checks}项断言通过")
print('证据覆盖声明:', ev['independent_data_claim'])
