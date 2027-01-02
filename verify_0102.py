#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2027-01-02 周六16场：独立复现断言（逐字段重算，不依赖预测脚本中间输出）。
15 场双约束 + 周六017 单约束欠定（不让球未开售）分列。
"""
import json, os, sys
BASE = os.path.abspath('gh_repo/engine')
ROOT = os.path.abspath('gh_repo')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

def L(p): return json.load(open(p, encoding='utf-8'))
ms = L(os.path.join(ROOT, 'data', 'matches_0102.json'))['matches']
rs = L(os.path.join(ROOT, 'data', 'preds_0102_result.json'))
fs = L(os.path.join(ROOT, 'data', 'final_scores_0102.json'))['matches']
cc = L(os.path.join(ROOT, 'data', 'skill_crosscheck_0102.json'))
ext = L(os.path.join(ROOT, 'snapshot_0102', 'external_anchor_0102.json'))['matches']
cap = L(os.path.join(ROOT, 'snapshot_0102', 'platform_capability.json'))
kpi = L(os.path.join(ROOT, 'snapshot_0102', 'platform_kpi.json'))
checks = 0
def ck(cond, msg):
    global checks
    assert cond, 'FAIL: ' + msg
    checks += 1

ck(len(ms) == len(rs) == len(fs) == 16, '场次数=16')
ck(len({m['code'] for m in ms}) == 16, '场次编号唯一')
ck(cc['n_odds_sets'] == 47 and cc['n_jc_sets'] == 31 and cc['n_external_sets'] == 16,
   '互校47组=31竞彩+16外部')
ck(cc['all_match'] and cc['all_main_dir_agree'] and cc['max_abs_prob_diff'] < 1e-8, '互校全通过')
ck('缺失' in cc['cli_status'], 'CLI缺失如实留痕')
ck(kpi['盲选主胜基准'] == 43.1, '盲选基准43.1')
ck(cap['strong_share'] > 80 and len(cap['weak']) > 0 and len(cap['strong_all']) > 0, '能力分层三层存在')

CAND = [-3, -2, -1, 1, 2]
CATS = ['主胜', '平局', '客胜']
def cat_of(s):
    i, j = map(int, s.split('-'))
    return CATS[0] if i > j else (CATS[1] if i == j else CATS[2])

for m, r, f in zip(ms, rs, fs):
    tag = m['code']
    dual = m['jc']['p0'] is not None
    ck(r['code'] == f['code'] == tag and r['home'] == m['home'] and r['away'] == m['away'], tag + ' 场次对齐')
    ck(r['dual_line'] == dual, tag + ' 单双行口径标记')
    P1, _, _ = G.shin_devig(m['jc']['ph'])
    ck(all(abs(a - b) < 1e-4 for a, b in zip(P1, r['P1'])), tag + ' P1 Shin去水')
    ck(abs(sum(P1) - 1) < 1e-9, tag + ' P1去水归一')
    if dual:
        P0, _, _ = G.shin_devig(m['jc']['p0'])
        ck(all(abs(a - b) < 1e-4 for a, b in zip(P0, r['P0'])), tag + ' P0 Shin去水')
        ck(abs(sum(P0) - 1) < 1e-9, tag + ' P0去水归一')
        trials = [(h, G.fit_lambda([('spf', tuple(P0)), ('rq', h, tuple(P1))])) for h in CAND]
        best_h, best_fit = min(trials, key=lambda t: t[1]['rmse'])
        ck(best_h == m['jc']['hcap_marked'] == r['hcap_chosen'] == f['hcap_chosen'], tag + ' 让球线最优且与图中一致')
        ck(abs(best_fit['rmse'] - r['fit']['rmse']) < 1e-4 and best_fit['rmse'] < 0.02, tag + ' 最优RMSE<0.02')
        second = sorted(t[1]['rmse'] for t in trials)[1]
        ck(abs(second - best_fit['rmse'] - r['hcap_gap']) < 1e-4, tag + ' 次优差')
        e = ext[tag]
        ck(e['n_same_loose_2of3'] == e['n_same_as_jc'], tag + ' 同场≥2/3放宽同源无新增')
        ck(len(cc['rows'][m['no']-1]['pairs']) == (2 if not e['eu_latest'] else 3), tag + ' 互校组数匹配覆盖')
    else:
        ck(tag == '周六017' and m['jc']['hcap_marked'] == 2, tag + ' 仅017单约束且让+2')
        best_fit = G.fit_lambda([('rq', 2, tuple(P1))])
        best_h = 2
        ck(r['hcap_chosen'] == 2 and '欠定' in r['identifiability'], tag + ' 单约束欠定标注')
        ck(r['fit']['rmse'] < 1e-6, tag + ' 欠定单行RMSE≈0')
        e = ext[tag]
        ck(e['n_same_as_jc'] == 0, tag + ' 无不让球行同源检测跳过')
        ck(len(cc['rows'][m['no']-1]['pairs']) == 2, tag + ' 017互校仅2组')
    mat = best_fit['mat']
    op = G.outcome_probs(mat); hc = G.hcap_outcome_probs(mat, best_h)
    tot = G.totals_from_mat(mat)
    ck(all(abs(a - b) < 1e-4 for a, b in zip(op, r['model_1x2'])), tag + ' 1X2模型概率')
    ck(all(abs(a - b) < 1e-4 for a, b in zip(hc, r['model_hcap'])), tag + ' 让球模型概率')
    ck(all(abs(a - b) < 1e-4 for a, b in zip(P1, r['P1'])), tag + ' P1层与model_hcap未混用')
    ck(abs(sum(tot.values()) - 1) < 1e-6, tag + ' 总进球归一')
    ck(abs(sum((i + j) * mat[i][j] for i in range(9) for j in range(9)) - r['mu_total']) < 1e-3,
       tag + ' μ_total与矩阵期望一致')
    ck(abs(sum(v for k, v in tot.items() if k >= 3) - r['ou25']) < 1e-4, tag + ' ou25与Σ(k>=3)一致')
    cells = sorted([(f'{i}-{j}', mat[i][j] * 100) for i in range(9) for j in range(9)], key=lambda kv: -kv[1])
    fav = CATS[list(op).index(max(op))]
    inb = [(s, p) for s, p in cells if cat_of(s) == fav]
    ck(f['final_score'] == inb[0][0] == r['final_score'], tag + ' 唯一比分=最高类别内最高频')
    ck(abs(f['final_score_prob_pct'] - inb[0][1]) < 1e-2, tag + ' 唯一比分概率复算')
    ck(f['spf_pick'] == fav == r['model_pick'] and abs(f['spf_prob_pct'] - max(op) * 100) < 1e-2,
       tag + ' 不让球胜平负=三向最大')
    ck(f['cat_runner'] == inb[1][0] and abs(f['cat_runner_prob_pct'] - inb[1][1]) < 1e-2,
       tag + ' 同类别次优比分')
    ck(f['global_mode'] == cells[0][0] and abs(f['global_mode_prob_pct'] - cells[0][1]) < 1e-2,
       tag + ' 全局众数比分')
    ck(f['P1_pick'] == CATS[list(P1).index(max(P1))] and f['model_hcap_pick'] == CATS[list(hc).index(max(hc))],
       tag + ' 让球两层主向分列')
    ck(abs(r['top_scores'][0][1] - cells[0][1]) < 1e-6, tag + ' TOP1与矩阵一致')
    ck(e['n_same_loose_2of3_pool'] >= e['n_same_loose_2of3'], tag + ' 全池扫描留痕')
    ck(all(x['n_points'] <= 13 and max(abs(d) for d in x['delta_pp']) <= 1.5
           for x in [e['eu_liquidity_move']] if x), tag + ' 短窗小幅迁移(≤1.5pp,≤13点)不构成趋势')

ck(sum(ext[k]['n_odds_records'] > 0 for k in ext) == 16, '外部指数覆盖16/16场')
ck(sum(ext[k]['n_same_as_jc'] for k in ext) == 11, '严格同源记录11条留痕')
ck(all(r['hcap_agree'] for r in rs if r['dual_line']), '15/15双约束场让球线与图中一致')
ck(ext['周六022']['n_odds_records'] == 2 and len(ext['周六022']['platform_predictions']) == 2,
   '周六022指数仅2条+预测2条观察级')

print(f'PASS: 16场（15双约束+1单约束欠定）逐字段复现 + 唯一比分规则独立重算 + 47组算法互校 + 外部锚同源留痕，共{checks}项断言通过')
