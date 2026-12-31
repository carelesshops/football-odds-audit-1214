#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-31 周四1场：独立复现断言（逐字段重算，不依赖预测脚本中间输出）。"""
import json, os, sys, math
BASE = os.path.abspath('gh_repo/engine')
ROOT = os.path.abspath('gh_repo')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

def L(p): return json.load(open(p, encoding='utf-8'))
ms = L(os.path.join(ROOT, 'data', 'matches_1231.json'))
rs = L(os.path.join(ROOT, 'data', 'preds_1231_result.json'))
cc = L(os.path.join(ROOT, 'data', 'skill_crosscheck_1231.json'))
ext = L(os.path.join(ROOT, 'snapshot_1231', 'external_anchor_1231.json'))['matches']
cap = L(os.path.join(ROOT, 'snapshot_1231', 'platform_capability.json'))
kpi = L(os.path.join(ROOT, 'snapshot_1231', 'platform_kpi.json'))
checks = 0
def ck(cond, msg):
    global checks
    assert cond, 'FAIL: ' + msg
    checks += 1

ck(len(ms) == len(rs) == 1, '场次数=1')
m, r = ms[0], rs[0]
e = ext[m['code']]
ck(m['code'] == '周四001' and m['league'] == '澳超', '场次编号与联赛')
ck(m['jc']['p0'] == [4.3, 3.7, 1.57] and m['jc']['ph'] == [2.02, 3.42, 2.85], '截图赔率原值')
ck(m['hcap_marked'] == 1 and m['board_type'] == '双盘口', '让球标记+1与双盘口')

P0, z0, q0 = G.shin_devig(m['jc']['p0'])
P1, z1, q1 = G.shin_devig(m['jc']['ph'])
ck(all(abs(a-b) < 1e-4 for a, b in zip(P0, r['P0'])), 'P0 Shin去水')
ck(all(abs(a-b) < 1e-4 for a, b in zip(P1, r['P1'])), 'P1 Shin去水')
ck(abs(sum(P0)-1) < 1e-9 and abs(sum(P1)-1) < 1e-9, '去水概率归一')

CAND = [-3, -2, -1, 1, 2]
trials = [(h, G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])) for h in CAND]
best_h, best_fit = min(trials, key=lambda t: t[1]['rmse'])
ck(best_h == 1 == r['hcap_chosen'] == m['hcap_marked'], '让球方向试算最优=+1且与图中一致')
ck(abs(best_fit['rmse'] - r['fit']['rmse']) < 1e-4 and best_fit['rmse'] < 0.02, '最优拟合RMSE')
second = sorted(t[1]['rmse'] for t in trials)[1]
ck(abs(second - best_fit['rmse'] - r['hcap_gap']) < 1e-4, '次优差')

mat = best_fit['mat']
op = G.outcome_probs(mat); hc = G.hcap_outcome_probs(mat, 1); tot = G.totals_from_mat(mat)
ck(all(abs(a-b) < 1e-4 for a, b in zip(op, r['model_1x2'])), '1X2 模型概率')
ck(all(abs(a-b) < 1e-4 for a, b in zip(hc, r['model_hcap'])), '让球模型概率(model_hcap层)')
ck(r['model_pick'] == '客' and op[2] == max(op), '不让球模型主向=客')
ck(['主','平','客'][hc.index(max(hc))] == '主' and ['主','平','客'][P1.index(max(P1))] == '主',
   '让球两层(P1与model_hcap)主向一致=主受让胜')
ck(all(abs(k - v) < 1e-4 for k, v in zip(r['P1'], P1)) and all(abs(k - v) < 1e-4 for k, v in zip(r['model_hcap'], hc)),
   'P1与model_hcap两层未混用')
ck(abs(sum(tot.values()) - 1) < 1e-6, '总进球分布归一')
ck(abs(sum(k*v for k,v in tot.items()) - r['mu_total']) < 1e-3, 'μ_total与分布期望一致')
ck(abs(sum(v for k,v in tot.items() if k>=3) - r['ou25']) < 1e-4, 'ou25与Σ(k>=3)一致')
ck(r['top_scores'][0][0] == '0-1', '全局最高频比分0-1')
ck(abs(r['top_scores'][0][1] - 100*mat[0][1]) < 1e-9, 'TOP1概率与矩阵一致')

# 外部锚与同源留痕
ck(e['n_odds_records'] == 55 and e['n_companies'] == 28, '外部指数覆盖55条/28家')
ck(e['n_same_as_jc'] == 1 and e['same_companies'] == ['竞*官方'], '同源记录1条留痕')
ck(e['eu_latest_fair'] is not None and e['eu_latest_fair'].index(max(e['eu_latest_fair'])) == 2, '欧指主向=客')
ck(len(e['platform_predictions']) == 2 and all(p['predict_type'] == 'away' for p in e['platform_predictions']),
   '平台2条模型预测均away')
ck(e['eu_liquidity_move']['n_points'] == 2, '迁移仅2点，不构成趋势')

# 独立算法互校
ck(cc['n_odds_sets'] == 3 and cc['n_jc_sets'] == 2 and cc['n_external_sets'] == 1, '互校3组')
ck(cc['all_match'] and cc['all_main_dir_agree'] and cc['max_abs_prob_diff'] < 1e-8, '互校全通过')
ck('缺失' in cc['cli_status'], 'CLI缺失如实留痕')

# 平台能力快照口径
ck(cap['total_leagues'] == 49 and cap['total_predictions'] == 8692 and kpi['盲选主胜基准'] == 43.1,
   '能力快照规模与盲选基准')
ck(not any('澳' in str(x.get('league_name','')) for x in L(os.path.join(ROOT,'snapshot_1231','platform_leagues.json'))['raw']),
   '澳超不在49联赛画像全集内')

print(f'PASS: 1场双盘口逐字段复现 + 3组独立算法互校 + 外部锚同源留痕 + 能力快照口径，共{checks}项断言通过')
