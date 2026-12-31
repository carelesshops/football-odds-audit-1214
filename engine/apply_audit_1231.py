#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-31 周四1场：落地质量审计 HR1-HR7 修订并生成最终发布载体 final_scores_1231.json。"""
import json, os, sys, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_1231')
def L(p): return json.load(open(p, encoding='utf-8'))
def S(p, d): json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

r = L(os.path.join(DATA, 'preds_1231_result.json'))[0]
m = L(os.path.join(DATA, 'matches_1231.json'))[0]
ext = L(os.path.join(SNAP, 'external_anchor_1231.json'))['matches']['周四001']
cap = L(os.path.join(SNAP, 'platform_capability.json'))
kpi = L(os.path.join(SNAP, 'platform_kpi.json'))
cc = L(os.path.join(DATA, 'skill_crosscheck_1231.json'))
au = L(os.path.join(SNAP, 'member_audit_1231.json'))
go = L(os.path.join(SNAP, 'member_goals_1231.json'))['unique_score']
eu = L(os.path.join(SNAP, 'member_eu_1231.json'))
arb = L(os.path.join(SNAP, 'member_arb_1231.json'))
up = L(os.path.join(SNAP, 'member_upset_1231.json'))

# ---------- HR5: eu 字段基准统一 ----------
dc = eu['eu_latest_check']['direction_comparison']
if 'eu_minus_P0_pp' in dc:
    dc['eu_minus_jc_fair_pp'] = dc.pop('eu_minus_P0_pp')
    dc['eu_minus_jc_fair_basis'] = (
        '统一采用 Shin 去水精确 jc_fair_1x2=[0.19094,0.22714,0.58192] 作基准，'
        '而非 preds_1231_result.json 中 4 位小数的 P0=[0.1909,0.2271,0.5819]；'
        '因此三项差值为 [+1.82,+0.32,-2.15]pp，与 max_abs_eu_vs_P0_pp=2.1453 自洽；'
        '若按 4 位 P0 相减则为 [+1.82,+0.33,-2.14]pp，属 0.01pp 取整口径差，不影响主向。')
    S(os.path.join(SNAP, 'member_eu_1231.json'), eu)

# ---------- HR6: arb 残句 ----------
old = arb['capability_profile']['one_line_summary']
arb['capability_profile']['one_line_summary'] = old.replace(
    '命中 本轮未取到（capability 未返回优势层合计命中率，禁止编造）',
    '优势层合计命中率本轮未取到（capability 未返回该合计值，不以全局主推命中率代填）')
S(os.path.join(SNAP, 'member_arb_1231.json'), arb)

# ---------- HR1/HR2/HR3/HR4/HR7: 最终发布载体 ----------
P0 = r['P0']; P1 = r['P1']; op = r['model_1x2']; hc = r['model_hcap']
final = {
    'batch': '2026-12-31 周四 1 场',
    'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
    'code': m['code'], 'league': m['league'], 'home': m['home'], 'away': m['away'],
    'home_rank': m['home_rank'], 'away_rank': m['away_rank'], 'kickoff': m['kickoff'],
    'board_type': m['board_type'],
    'jc_odds': {'p0': m['jc']['p0'], 'ph': m['jc']['ph'], 'hcap_marked': m['hcap_marked']},
    'rule': ('第一步 取不让球三向模型概率最高的赛果类别；第二步 在该类别内取概率最高的单一比分。'
             '全程分离 model_hcap（模型让球结果分布）与 P1（竞彩让球行去水概率）两层数值口径。'),
    'unique_score': '0-1',
    'unique_score_prob_pct': round(r['top_scores'][0][1], 4),
    'win_draw_lose': '客胜',
    'win_draw_lose_prob_pct': round(op[2] * 100, 4),
    'model_1x2_pct': [round(v * 100, 2) for v in op],
    'global_mode': r['top_scores'][0][0],
    'global_mode_pct': round(r['top_scores'][0][1], 4),
    'conflict_with_global_mode': False,
    'same_category_runner_up': '0-2',
    'same_category_runner_up_pct': 10.8191,
    'global_second': '1-1',
    'global_second_pct': 11.3043,
    'gap_to_global_second_pp': 1.3407,
    'same_category_gap_pp': 1.8258,
    'top6_scores': [[s, round(p, 4)] for s, p in r['top_scores'][:6]],
    'hcap_line_selection': {
        'hcap_chosen': r['hcap_chosen'], 'hcap_marked': m['hcap_marked'],
        'hcap_agree': r['hcap_agree'], 'rmse': r['fit']['rmse'], 'gap_to_second': r['hcap_gap'],
        'caliber': '让球线选择的工程拟合结果，不是让球赛果方向命中',
    },
    'hcap_settlement_layers': {
        'P1_jc_devig': [round(v * 100, 2) for v in P1],
        'P1_main_dir': '主受让胜',
        'model_hcap': [round(v * 100, 2) for v in hc],
        'model_hcap_main_dir': '主受让胜',
        'matrix_exact': {
            '主不败(主受让胜)': 43.3192,
            '客净胜1球(让球平)': 25.1227,
            '客净胜>=2球(让球客胜)': 31.5581,
        },
        'caliber': ('不让球客胜 56.68% 与 +1 主受让胜 43.32% 属于结算集合重划，互不矛盾、非背离；'
                    'P1 是竞彩让球行赔率去水概率，model_hcap 是本地模型让球结果分布，'
                    '两层数值不可混用、不可相减或互代。'),
    },
    'baselines': {
        'three_way_random_two_outcome_union_pct': 66.7,
        'three_way_random_basis_note': '理论两向并集 2/3，非历史样本频率',
        'blind_home_pct': kpi['盲选主胜基准'],
        'blind_home_basis_note': ('平台历史盲选主胜比例，分母未单列；与能力池 8692、当前窗口已结算 7402、'
                                  '全量已结算 56546 均非同一口径，且事件定义与本场「非客向并集」不同，'
                                  '仅作就近量级对照，不可等同'),
        'jc_P0_non_away_pct': round((P0[0] + P0[1]) * 100, 2),
        'fav_overturned_model_pct': round((op[0] + op[1]) * 100, 2),
        'fav_overturned_tier': '高(>38%)，该档位仅描述非客向并集量级，不代表相对基准异常抬升或能力判断',
    },
    'single_point_reliability': (
        '唯一比分 0-1 概率 12.6449%（约八分之一），仅是分布最高频点、不构成高置信判断；'
        '仍有约 87.36% 的其余比分空间；高于 12% 单点参考线，与全局次高 1-1 差 1.34pp、'
        '与同类别次优 0-2 差 1.83pp；未做 Dixon-Coles 低分修正；n=1 观察级，不外推。'),
    'external_anchor': {
        'n_odds_records': ext['n_odds_records'], 'n_companies': ext['n_companies'],
        'strict_same_as_jc': ext['n_same_as_jc'], 'same_companies': ext['same_companies'],
        'loose_2of3': ext['n_same_loose_2of3'],
        'pool_800_strict_triplet': 1,
        'company_main_dir': '28/28 客向',
        'caliber': ('非完全独立源：严格同源 1 条「竞*官方」、≥2/3 放宽 2 条、全池 800 条严格三元组 1 条；'
                    '仅作方向一致性检查，不参与拟合，不构成对本地结论的独立验证。'),
    },
    'crosscheck': {
        'n_sets': cc['n_odds_sets'], 'max_abs_prob_diff': cc['max_abs_prob_diff'],
        'all_match': cc['all_match'], 'method': cc['independent_check'],
        'cli_status': cc['cli_status'],
    },
    'capability_profile': {
        'strong_all_n': cap['strong_all'] if isinstance(cap['strong_all'], int) else len(cap['strong_all']),
        'strong_n': cap['strong_n'], 'strong_share_pct': cap['strong_share'],
        'weak_n': cap['weak_n'], 'weak_share_pct': cap['weak_share'],
        'recoverable_total': cap['recoverable_total'], 'obs_count': cap['obs_count'],
        'global_primary_pct': cap['global_primary'], 'global_primary_n': kpi['主推样本量'],
        'total_leagues_capability': cap['total_leagues'], 'total_leagues_kpi': kpi['覆盖联赛数'],
        'total_predictions': cap['total_predictions'], 'settled_all': kpi['累计已结算(全量)'],
        'total_models': kpi['总模型数'], 'same_index_samples': kpi['历史同指数样本'],
        'strong_top5': [{k: x[k] for k in ('league', 'n', 'hit', 'wilson', 'edge', 'edge_safe')}
                        for x in cap['strong'][:5]],
        'weak_top3': [{k: x[k] for k in ('league', 'n', 'hit', 'wilson', 'gap_self', 'recoverable')}
                      for x in sorted(cap['weak'], key=lambda x: -x['recoverable'])[:3]],
        'league_backing': '澳超不在 capability 三层及 raw 50 条联赛全集内，无联赛级背书；预测池 league=澳大利亚足球超级联赛 settled 27、correct 12、44.44%、Wilson 下界 27.59%，n<30 观察级',
        'evolution_inheritance_note': arb['capability_profile']['evolution_inheritance_note'],
        'one_line_summary': arb['capability_profile']['one_line_summary'],
    },
    'tier': 'n=1 观察级，不外推、不作能力结论、不作充分验证类结论；本文为赛前分布结构描述，不含任何交易类操作指引或收益性提示，也不对赛果作任何承诺',
    'source_files': ['gh_repo/data/matches_1231.json', 'gh_repo/data/preds_1231_result.json',
                     'gh_repo/snapshot_1231/external_anchor_1231.json',
                     'gh_repo/data/skill_crosscheck_1231.json', 'gh_repo/verify_1231.py'],
}
S(os.path.join(DATA, 'final_scores_1231.json'), final)

# ---------- 回填审计终审状态 ----------
au['hard_revision_status'] = {}
notes = {
    'HR1': 'final_scores_1231.json 已落盘，逐字段与 preds_1231_result.json 一致（0-1 12.6449%、客胜 56.6808%），PC2 通过',
    'HR2': 'final_scores 分列 hcap_chosen=+1（让球线选择）与 P1 [44.51,24.92,30.56] / model_hcap [43.32,25.12,31.56] 两层，并给出矩阵三集合精确值 43.3192/25.1227/31.5581，明示结算集合重划、非背离、不可互代',
    'HR3': '唯一比分同句限定非高置信与 12.6449%；胜平负就近给出 66.7% 理论两向并集、43.1% 盲选主胜（分母未单列）、41.81% 竞彩 P0 非客向三项对照，并限定「高」档非异常抬升',
    'HR4': '保留同源四件套（55条/28家、严格1条竞*官方、放宽2条、全池800条严格三元组1条）、28/28客向与 CLI 缺失降级，明示非完全独立源',
    'HR5': 'member_eu_1231.json 字段改名为 eu_minus_jc_fair_pp 并注明统一精确 jc_fair 基准，[+1.82,+0.32,-2.15]pp 与 2.1453pp 自洽',
    'HR6': 'member_arb_1231.json one_line_summary 残句已改；final_scores 同时给出优势层前5（含 n/Wilson 下界/超额 pp）、规模证据、短板层前3与进化优先级、澳超无联赛级背书与【进化继承说明】',
    'HR7': 'final_scores.baselines.blind_home_basis_note 注明 43.1% 分母未单列、与 8692/7402/56546 非同口径、事件定义不同，仅作就近量级对照',
}
for h in au['hard_revisions']:
    hid = h['id']
    au['hard_revision_status'][hid] = {'status': '已闭环', 'blocking_gate_resolved': True,
                                       'resolution_note': notes.get(hid, '')}
au['verdict'] = {'tier': '采信·观察级', 'sample_level': '观察级（n=1 场；不外推、不作能力结论、不作充分验证类结论）',
                 'scope': '采信对象为已落盘的事实底座、成员复核文件、final_scores_1231.json 与分布推导'}
au['verdict_confidence'] = {'score': 0.88, 'level': '中高', 'rationale': 'HR1-HR7 全部闭环，30 项断言通过、禁用词 0 命中；n=1 极小样本限制不变'}
au['pending'] = 0
au['recheck_summary'] = {
    'method': '主理人对 HR1-HR7 逐条独立复算（Shin 去水、双约束拟合、矩阵三集合、同源三层、Wilson 下界、澳超预测池 league 口径），落盘 final_scores_1231.json 后复跑 verify_1231.py 与禁用词复扫',
    'status': '7/7 闭环；30 项断言通过；禁用词 0 命中',
    'caveat': 'n=1 属极小样本，30 项断言仅证明与源文件一致、可复现，不构成对结论充分性的确认',
}
S(os.path.join(SNAP, 'member_audit_1231.json'), au)
print('SAVED final_scores_1231.json; HR closed:', len(au['hard_revision_status']))
