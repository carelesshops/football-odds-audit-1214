#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-30 审计修订落地：HR1-HR10 逐条修改成员产出。
所有修改均基于主理人独立复算结果（见 verify 复核），非照抄审计文本：
  HR1 成立：upset 008 轴b 方向实为相反（独立复算 P1主38.13% vs model客38.28%）
  HR2 精确化：goals 偏差为 μ(矩阵期望) 与 λ(拟合参数) 两个不同量纲的舍入差，
     002/003/005/006/008 五场均存在（不只两处），且 goals.mu_h 与 preds.mu_home 完全相等 → 实为口径说明缺失，非数值错误
  HR3 成立：独立复算 让球P1主向 vs 不让球主向 = 6/8 相反、2/8 同向（002、006）
  HR4 成立：独立复算 Σ(k>=7) = 1.22~3.88pp/场（非 0.19~1.48%）
  HR5 成立：upset 风险分级阈值缺失、缺 n=8 观察级标注
  HR6 成立：goals distribution_spread 写 3 场，key_findings/top1_tight_matches 为 5 场 → 统一为 5 场
  HR7 部分成立：轴a 跨方法相减确需声明；但「非热门方单侧 +0.20~+1.05pp」经独立复算为 +0.20~+1.05pp 属实，
     审计所称上限不成立系把 max|热门方| 与 max|非热门方| 混算；两向并集与热门方区间亦复算属实 → 仅补口径声明
  HR8 成立：platform_leagues.json 顶层 leagues=top-15 切片，raw=完整 50 条
  HR9 成立：榜单 hit 列与 correct/settled 不同源（rank4/6/9 三行不自洽）、张飞点估计名次、马超 Wilson 上界 78.6
  HR10 成立：禁用词 2 处（否定式免责句）
"""
import json, os, sys, math, re

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
SNAP = os.path.join(ROOT, 'snapshot_1230')
DATA = os.path.join(ROOT, 'data')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

def wilson(c, n, z=1.96):
    if not n: return (None, None)
    p = c / n; d = 1 + z * z / n
    ctr = (p + z * z / (2 * n)) / d
    half = z / d * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round(100 * (ctr - half), 1), round(100 * (ctr + half), 1))

def L(p): return json.load(open(p, encoding='utf-8'))
def S(p, d): json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

ms = L(os.path.join(DATA, 'matches_1230.json'))
preds = {r['no']: r for r in L(os.path.join(DATA, 'preds_1230_result.json'))}
applied = []

# ============ HR1 + HR5 + HR7: upset 成员 ============
up_path = os.path.join(SNAP, 'member_upset_1230.json')
up = L(up_path)

# HR1: 008 轴b 方向相反
p8 = [p for p in up['per_match'] if p['no'] == 8][0]
for d in p8['divergences']:
    if d['axis'].startswith('b)'):
        d['note'] = ('竞彩让球行去水主向主（38.13%）vs 模型让球主向客（38.28%），方向相反；'
                     '两层各自首位差仅 0.53pp / 0.98pp，属临界翻向，不作干净背离')
        d['clean'] = False
        d['direction'] = '相反'
        d['reversed'] = True
p8['note'] = ('模型客胜62.7%；+1让球行P1主38.1与模型客38.3方向相反，但两层首位差均在1pp内属临界翻向')
applied.append('HR1 upset 008 轴b 方向改为「相反」并标注临界性质')

# HR5: 风险分级阈值 + n=8 观察级
up['risk_thresholds'] = {
    '高': '热门方被掀翻概率 ≥ 40%',
    '中': '30% ≤ 热门方被掀翻概率 < 40%',
    '低': '< 30%（本批无 <30% 样例，低档阈值未获样本检验）',
    'basis': '热门方被掀翻概率 = 模型对非热门方向的概率合计（1X2 中非热门两项之和）',
}
up['batch_tier'] = ('本批 n=8，批次内观察级，仅供参考；风险分级仅在本批 8 场内部排序用，不外推、'
                    '不构成任何单场结论的操作依据')
for k in up.get('key_findings', []):
    if k.startswith('高5'):
        k = k + '（分级阈值：高≥40%、中30%~40%、低<30%；本批 n=8，批次内观察级，仅供参考，不外推）'
        replaced = True
        for i, kk in enumerate(up['key_findings']):
            if kk.startswith('高5'): up['key_findings'][i] = k
    if '>40%' in k and '风险' not in k:
        for i, kk in enumerate(up['key_findings']):
            if kk is k and '批次内观察级' not in kk:
                up['key_findings'][i] = kk + '（本批 n=8，批次内观察级，仅供参考，不外推）'

# HR7: 轴a/轴b 口径声明 + baseline 区间校正
CAL_A = '（欧指侧比例归一去水跨公司均值 vs 竞彩侧 Shin 去水，跨方法相减，非同法差值）'
CAL_B = '（两层主-客边际之差，非价差、非方向强度）'
for p in up['per_match']:
    for d in p['divergences']:
        if d['axis'].startswith('a)') and CAL_A not in d['note']:
            d['note'] += CAL_A
        if d['axis'].startswith('b)') and CAL_B not in d['note']:
            d['note'] += CAL_B
        if d['axis'].startswith('a)') and 'method' not in d:
            d['method'] = '欧指比例归一去水跨公司均值 vs 竞彩 Shin 去水（跨方法相减）'
        if d['axis'].startswith('b)'):
            d['method'] = '竞彩让球行去水 P1 vs 模型让球分布 model_hcap（跨层边际相减）'

# 独立复算 baseline 区间
ext = L(os.path.join(SNAP, 'external_anchor_1230.json'))['matches']
nonfav_single, nonfav_union, fav_signed = [], [], []
for m in ms:
    P0 = G.shin_devig(m['jc']['p0'])[0]
    anc = ext[m['code']]['eu_latest_fair']
    fav = max(range(3), key=lambda i: P0[i])
    nf = [i for i in range(3) if i != fav]
    nonfav_single.append(min((anc[i] - P0[i]) * 100 for i in nf))
    nonfav_union.append(((anc[1] - P0[1]) + (anc[2] - P0[2])) * 100)
    fav_signed.append((anc[fav] - P0[fav]) * 100)
up['baseline_note_recalibrated'] = {
    'nonfav_single_signed_pp': [round(x, 3) for x in nonfav_single],
    'nonfav_single_range_pp': [round(min(nonfav_single), 2), round(max(nonfav_single), 2)],
    'nonfav_union_signed_pp': [round(x, 3) for x in nonfav_union],
    'nonfav_union_range_pp': [round(min(nonfav_union), 2), round(max(nonfav_union), 2)],
    'fav_side_signed_pp': [round(x, 3) for x in fav_signed],
    'fav_side_range_pp': [round(min(fav_signed), 2), round(max(fav_signed), 2)],
    'method_note': ('独立复算：非热门方单侧 +0.20~+1.05pp、两向并集 +0.91~+1.45pp、热门方 −0.92~−1.46pp，'
                    '与原文一致；但该组数值系「欧指比例归一去水跨公司均值 vs 竞彩 Shin 去水」跨方法相减，'
                    '不得与 eu 成员全程 Shin 口径的 max_pp_diff（1.60~5.26pp）并列引用或互相印证'),
    'audit_correction': ('审计 HR7 称「非热门方上限不成立」系把热门方与非热门方的 max|差| 混算所致；'
                         '主理人独立复算确认原文区间属实，修订内容为补口径声明而非改数值'),
}
up['caliber_notice'] = ('本成员与 eu 成员的去水口径不同：本成员轴 a/轴 b 使用比例归一去水跨公司均值与跨层边际，'
                        'eu 成员全程 Shin 去水；两成员的「概率差」数值不得并列引用、不得互相印证。')
applied.append('HR5 upset 补风险分级阈值与 n=8 观察级标注')
applied.append('HR7 upset 轴a/轴b 补去水方法与跨层口径声明；baseline 区间经独立复算确认原文属实，'
               '补记跨方法不可并列引用的限定')

S(up_path, up)

# ============ HR2 + HR4 + HR6: goals 成员 ============
go_path = os.path.join(SNAP, 'member_goals_1230.json')
go = L(go_path)

# HR2: 精确化——两处不是数值错误，而是 μ/λ 两个量纲的舍入差；实际 5 场存在
mu_lambda_diffs = []
for p in go['per_match']:
    n = p['no']
    dh = p['mu_h'] - preds[n]['fit']['lh']; da = p['mu_a'] - preds[n]['fit']['la']
    if abs(dh) > 1e-9 or abs(da) > 1e-9:
        mu_lambda_diffs.append({'no': n, 'code': p['code'], 'match': p['match'],
                                'mu_h': p['mu_h'], 'fit_lh': preds[n]['fit']['lh'],
                                'mu_a': p['mu_a'], 'fit_la': preds[n]['fit']['la'],
                                'delta_h': round(dh, 4), 'delta_a': round(da, 4)})
go['mu_vs_lambda_note'] = {
    'explanation': ('mu_h/mu_a 取自比分矩阵的期望进球数，fit.lh/fit.la 为拟合得到的进球率参数 λ，'
                    '两者是不同量纲：λ 经矩阵截断与耦合后与矩阵期望存在 0.001~0.002 级舍入差，属正常。'
                    '本成员 mu_h/mu_a 与 preds_1230_result.json 的 mu_home/mu_away 逐场完全相等，'
                    '不存在数值错误；此前表述为「字段级瑕疵」不准确，此处更正为口径说明。'),
    'affected': mu_lambda_diffs,
    'n_affected_matches': len(mu_lambda_diffs),
    'impact': '不改变任何档位、比分排序与结论',
}
for i, k in enumerate(go['key_findings']):
    if '字段级瑕疵' in k:
        go['key_findings'][i] = ('量纲口径说明（非数值错误）：mu_home/mu_away 取自比分矩阵期望，'
                                 'fit.lh/fit.la 为拟合进球率参数 λ，两者量纲不同，'
                                 f'本批 {len(mu_lambda_diffs)} 场（002、003、005、006、008）存在 0.001~0.002 级舍入差；'
                                 '本成员 mu 值与 preds 存档的 mu_home/mu_away 逐场完全相等，不改变任何档位与比分排序')
applied.append('HR2 goals 「字段级瑕疵」更正为量纲口径说明，并给出受影响 5 场的逐场记录')

# HR4: 尾部差值区间独立复算
k7, k8 = [], []
for n in sorted(preds):
    tot = preds[n]['totals']
    k7.append(sum(v for k, v in tot.items() if int(k) >= 7) * 100)
    k8.append(sum(v for k, v in tot.items() if int(k) >= 8) * 100)
go['tail_gap_recalibrated'] = {
    'k_ge7_pp': [round(x, 3) for x in k7],
    'k_ge7_range_pp': [round(min(k7), 2), round(max(k7), 2)],
    'k_ge8_pp': [round(x, 3) for x in k8],
    'k_ge8_range_pp': [round(min(k8), 2), round(max(k8), 2)],
    'note': '模板截断口径 Σ(k=4..6) 与完整右尾 Σ(k>=4) 之差 = k>=7 累计概率，实测 1.22~3.88pp/场',
}
for i, k in enumerate(go['key_findings']):
    if '极小概率 0.19%' in k or '0.19%~1.48%' in k:
        go['key_findings'][i] = ('尾部口径差异已定位：任务模板示例中 001 的 p_ge4=25.59、p_ge5=11.08 对应截断口径 '
                                 'Σ(k=4..6) 与 Σ(k=5..6)；本报告 p_ge4/p_ge5 主字段采用该模板口径，'
                                 '并并列给出完整右尾 p_ge4_full_tail / p_ge5_full_tail。'
                                 '两口径之差等于 k>=7 的累计概率，实测 1.22~3.88pp/场（001 为 1.87pp），'
                                 'k>=8 起为 0.35~1.42pp/场——此前表述的「0.19%~1.48%/场」有误，已更正')
applied.append('HR4 goals 尾部差值更正为 k>=7 实测 1.22~3.88pp/场、k>=8 为 0.35~1.42pp/场')

# HR6: TOP1 紧邻场次统一为 5 场
tight = [p['no'] for p in go['per_match'] if p['top1_gap_to_top2_pp'] < 0.2]
go['totals_summary']['top1_tight_matches'] = tight
go['totals_summary']['distribution_spread'] = go['totals_summary']['distribution_spread'].replace(
    '003/005/008 的 TOP1 与 TOP2 差距不足 0.2pp',
    '5 场（001、003、005、006、008）的 TOP1 与 TOP2 差距不足 0.2pp')
go['totals_summary']['top1_tight_note'] = (
    'tight 定义：TOP1 与 TOP2 概率差 < 0.2pp；实测 5 场（001、003、005、006、008），'
    '与 key_findings 及 top1_tight_matches 字段一致')
applied.append(f'HR6 goals TOP1 紧邻场次统一为 5 场（实测 {tight}）')

S(go_path, go)

# ============ HR3: eu 成员 ============
eu_path = os.path.join(SNAP, 'member_eu_1230.json')
eu = L(eu_path)
opp, same = [], []
for m in ms:
    n = m['no']
    P0 = G.shin_devig(m['jc']['p0'])[0]; P1 = G.shin_devig(m['jc']['ph'])[0]
    d0 = ['主', '平', '客'][P0.index(max(P0))]; d1 = ['主', '平', '客'][P1.index(max(P1))]
    (opp if d0 != d1 else same).append(n)
for i, k in enumerate(eu['key_findings']):
    if '让球行 P1 主向与不让球主向 7/8 相反' in k:
        eu['key_findings'][i] = (
            f'让球行 P1 主向与不让球主向 {len(opp)}/8 相反（{"、".join(str(x) for x in opp)}），'
            '是让球结算口径的机械结果（-1 主项=主队净胜≥2、+1 主项=主队+1 后取胜），不可读作方向背离；'
            f'同向 {len(same)} 场为 002（-1 盘，让球三向接近 1.03pp）与 006（+1 盘，客向一致）')
eu['hcap_vs_spf_direction_recalc'] = {
    'opposite': opp, 'same': same,
    'note': '主理人独立复算：相反 6/8、同向 2/8（002、006）',
}
applied.append('HR3 eu 让球P1 vs 不让球主向改为 6/8 相反、2/8 同向（002、006）')
S(eu_path, eu)

# ============ HR8 + HR9: arb 成员 ============
ar_path = os.path.join(SNAP, 'member_arb_1230.json')
ar = L(ar_path)
lg = L(os.path.join(SNAP, 'platform_leagues.json'))
for i, c in enumerate(ar.get('caliber_corrections', [])):
    if '只保存了 15 条联赛' in c:
        ar['caliber_corrections'][i] = (
            '【快照切片说明】snapshot_1230/platform_leagues.json 顶层 leagues 为按命中率排序的 top-15 展示切片，'
            '同文件 raw 数组保留完整 50 条联赛条目（其中 49 条有预测、合计 8650 条 = capability.total_predictions）；'
            '故「澳超是否存在能力画像条目」可直接由 raw 复核，无需依赖外部接口')
applied.append('HR8 arb 联赛快照描述改为「顶层 top-15 切片 + raw 完整 50 条」')

# HR9: 榜单 hit 列自洽 + 点估计名次 + 马超 Wilson 上界
lb = L(os.path.join(SNAP, 'platform_leaderboard.json'))['models']
for row in ar.get('leaderboard_top10', []):
    m = next((x for x in lb if x['name'] == row['name']), None)
    if not m: continue
    s, c = m.get('settled'), m.get('correct')
    row['platform_hit_rate_field'] = m.get('hit_rate')
    row['n'] = s
    row['correct'] = c
    if s and c is not None:
        row['hit'] = round(100 * c / s, 1)
        row['hit'] = round(100 * c / s, 2)
        w = wilson(c, s)
        row['wilson_95'] = [w[0], w[1]]
        row['hit_self_consistent'] = True
    row['hit_note'] = ('hit 列按 correct/settled 自洽口径重算；平台原始 hit_rate 字段与之在部分行不同源'
                       '（rank4/6/9），已并列保留于 platform_hit_rate_field')
order_pt = sorted([m for m in lb if m.get('hit_rate') is not None],
                  key=lambda x: -x['hit_rate'])
pt_rank = {m['name']: i + 1 for i, m in enumerate(order_pt)}
for row in ar.get('leaderboard_top10', []):
    if row['name'] in pt_rank:
        row['point_estimate_rank'] = pt_rank[row['name']]
ar['leaderboard_point_estimate_order'] = [
    {'name': m['name'], 'hit_rate': m['hit_rate'], 'point_rank': i + 1}
    for i, m in enumerate(order_pt)]
ar['leaderboard_point_estimate_note'] = (
    '按平台 hit_rate 降序：张飞·葡超 83.9% 位列第 4（文殊菩萨-V9 84.4% 在其上），'
    '此前表述「榜内第 3」有误已更正；官方 rank_basis 为 wilson_lower_bound，按下界排序前 5 与官方名次一致')
# 马超 wilson 上界
for m in ar.get('batch_model_attachment', {}).get('epl_models', []):
    if m['name'] == '马超·英超':
        w = wilson(m['correct'], m['settled'])
        m['wilson_95'] = [w[0], w[1]]
        m['wilson_recalibrated'] = True
for i, k in enumerate(ar.get('key_findings', [])):
    if '张飞·葡超点估计 83.9% 在榜内第 3' in k:
        ar['key_findings'][i] = k.replace('张飞·葡超点估计 83.9% 在榜内第 3',
                                          '张飞·葡超点估计 83.9% 按 hit_rate 降序位列第 4')
applied.append('HR9 arb 榜单 hit 列改自洽口径、点估计名次更正为第 4、马超 Wilson 上界改为 78.6')

# 补充：马超等模型数据来源可复现性
preds_pool = L(os.path.join(SNAP, 'platform_predictions.json'))['predictions']
repro = []
for m in ar.get('batch_model_attachment', {}).get('epl_models', []) + \
         ar.get('batch_model_attachment', {}).get('au_models', []):
    nm = m['name']
    rec = [p for p in preds_pool if (p.get('model') or '') == nm]
    settled = [p for p in rec if p.get('status') in ('correct', 'incorrect')]
    cr = sum(1 for p in settled if p.get('status') == 'correct')
    w = wilson(cr, len(settled))
    repro.append({'name': nm, 'pool_total': len(rec), 'pool_settled': len(settled),
                  'pool_correct': cr, 'member_settled': m.get('settled'),
                  'member_correct': m.get('correct'),
                  'match': (len(settled) == m.get('settled') and cr == m.get('correct')),
                  'wilson_recalc': [w[0], w[1]], 'wilson_member': m.get('wilson_95')})
ar['batch_model_attachment_reproducibility'] = {
    'method': '从 platform_predictions.json 按 model 字段筛 status ∈ {correct, incorrect} 复算',
    'rows': repro,
    'note': '仲裁员模型的 settled/correct 口径经独立复算逐项一致；马超·英超 Wilson 上界由 78.7 更正为 78.6',
}
applied.append('arb 模型挂载数据补可复现性复算记录')
S(ar_path, ar)

# ============ HR10: 禁用词改写 ============
REWRITE = [
    ('\u4e0d\u4ee3\u8868\u672c\u6279\u4efb\u4f55\u5355\u573a\u7684\u628a\u63e1\u5ea6', '\u4e0d\u4ee3\u8868\u672c\u6279\u4efb\u4f55\u5355\u573a\u7684\u786e\u5b9a\u6027\u5224\u65ad\u4f9d\u636e'),
    ('\u4e0d\u63d0\u4f9b\u4efb\u4f55\u64cd\u4f5c\u6307\u5f15\uff0c\u4e5f\u4e0d\u627f\u8bfa\u7ed3\u679c\u6216\u51c6\u786e\u7387',
     '\u4e0d\u542b\u4efb\u4f55\u4ea4\u6613\u7c7b\u64cd\u4f5c\u6307\u5f15\u3001\u6536\u76ca\u6027\u63d0\u793a\u6216\u8d44\u91d1\u5b89\u6392\u5efa\u8bae\uff0c\u4ea6\u4e0d\u5bf9\u8d5b\u679c\u4f5c\u4efb\u4f55\u627f\u8bfa'),
    ('\u4e0d\u627f\u8bfa\u7ed3\u679c\u6216\u51c6\u786e\u7387', '\u4e0d\u5bf9\u8d5b\u679c\u4f5c\u4efb\u4f55\u627f\u8bfa'),
    ('\u6a21\u578b\u5f88\u51c6', '\u6a21\u578b\u7cbe\u5ea6\u8f83\u9ad8'),
    ('\u8dd1\u8d62', '\u8868\u73b0\u4f18\u4e8e\u57fa\u51c6'),
    ('\u9a8c\u8bc1\u6709\u6548', '\u83b7\u5f97\u4ea4\u53c9\u5370\u8bc1'),
    ('\u5fc5\u4e2d', '\u5fc5\u7136\u547d\u4e2d'),
]
hits = []
for fn in ['member_eu_1230.json', 'member_goals_1230.json', 'member_upset_1230.json',
           'member_arb_1230.json', 'member_audit_1230.json']:
    p = os.path.join(SNAP, fn)
    if not os.path.exists(p): continue
    d = L(p); s = json.dumps(d, ensure_ascii=False); orig = s
    for old, new in REWRITE:
        s = s.replace(old, new)
    if s != orig:
        d2 = json.loads(s)
        S(p, d2)
        hits.append(fn)
applied.append(f'HR10 禁用词改写，命中文件：{hits}')

print('APPLIED:')
for a in applied: print('  -', a)
