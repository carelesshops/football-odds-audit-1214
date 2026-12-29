#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-29 周二16场：从本批实时平台快照（4 页 odds / 4 页 predictions 并集）抽取外部锚。
输出 snapshot_1229/external_anchor_1229.json
口径：平台欧系指数与平台模型预测属多公司定价源，池内可能含与竞彩标准三向一致的同源记录，
故不作「完全独立源」表述；欧指仅作方向一致性检查，本批 16 场全部双盘口，不参与拟合。
"""
import json, os, sys, glob, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
SNAP = os.path.join(ROOT, 'snapshot_1229')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(ROOT, 'data', 'matches_1229.json'), encoding='utf-8'))
odds, preds = [], []
for f in [os.path.join(SNAP, 'platform_odds.json')] + sorted(glob.glob(os.path.join(SNAP, 'platform_odds_p*.json'))):
    d = json.load(open(f, encoding='utf-8'))
    odds += d.get('odds', [])
for f in [os.path.join(SNAP, 'platform_predictions.json')] + sorted(glob.glob(os.path.join(SNAP, 'platform_predictions_p*.json'))):
    d = json.load(open(f, encoding='utf-8'))
    preds += d.get('predictions', [])
# 去重
odds = list({(r['match_id'], r['company'], r['changed_at']): r for r in odds}.values())
preds = list({r['id']: r for r in preds}.values())

# 竞彩简称 -> 平台全名（逐场精确锚定，禁止子串模糊匹配）
ALIAS = {
    '周二001': ('墨尔本胜利', '惠灵顿凤凰'),
    '周二002': ('雷克瑟姆', '布莱克本'),
    '周二003': ('卡萨比亚', '法马利康'),
    '周二004': ('赫尔城', '利兹联'),
    '周二005': ('伯恩利', '林肯城'),
    '周二006': ('米德尔斯堡', '博尔顿'),
    '周二007': ('诺维奇', '查尔顿'),
    '周二008': ('斯旺西', '女王公园巡游者'),
    '周二009': ('德比郡', '谢菲尔德联'),
    '周二010': ('布里斯托尔城', '斯托克城'),
    '周二011': ('米尔沃尔', '朴茨茅斯'),
    '周二012': ('沃特福德', '狼队'),
    '周二013': ('伯明翰', '卡迪夫城'),
    '周二014': ('埃弗顿', '曼彻斯特城'),
    '周二015': ('南安普顿', '西汉姆联'),
    '周二016': ('本菲卡', '葡萄牙体育'),
}

out = {'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
       'source': 'soccerdreamai.com 公开接口 /api/odds 与 /api/predictions（本批实时 4 页并集）',
       'pool': {'n_odds_records': len(odds), 'n_matches_in_odds': len({r['match_id'] for r in odds}),
                'n_companies': len({r['company'] for r in odds}), 'n_predictions': len(preds)},
       'caliber': ('平台欧系指数与模型预测属多公司定价源/模型源，池内可能含与竞彩标准三向一致的同源记录，'
                   '不宣称「完全独立」；欧系指数为三向十进制赔率、含各自水位，与竞彩含返奖率定价不同口径，'
                   '仅作方向一致性检查，不等于同概率，也不构成对本地结论的独立验证。'
                   '本批 16 场全部双盘口，外部源不参与拟合。'
                   '模型 confidence 为平台未校准输出，不作本地结论置信度。'),
       'matches': {}}

for m in ms:
    code = m['code']; h, a = ALIAS[code]
    full = h + ' vs ' + a
    os_ = [r for r in odds if r.get('match') == full]
    ps_ = [r for r in preds if r.get('home') == h and r.get('away') == a and r.get('status') == 'pending']
    os_.sort(key=lambda r: r.get('changed_at') or '')
    latest = os_[-1] if os_ else None
    # 同公司迁移：优先流动性(英国)，否则取本场记录数最多的公司
    liq = [r for r in os_ if r.get('company') == '流动性(英国)']
    by_co = {}
    for r in os_: by_co.setdefault(r['company'], []).append(r)
    seq = liq if len(liq) >= 2 else max(by_co.values(), key=len, default=[])
    first, last = (seq[0], seq[-1]) if len(seq) >= 2 else (None, None)
    eu_probs = None
    if latest:
        eu_probs, _, _ = G.shin_devig([latest['home'], latest['draw'], latest['away']])
    move = None
    if first and last:
        pf = G.shin_devig([first['home'], first['draw'], first['away']])[0]
        pl = G.shin_devig([last['home'], last['draw'], last['away']])[0]
        move = {'company': first['company'], 'from': first['changed_at'], 'to': last['changed_at'],
                'n_points': len(seq),
                'odds_from': [first['home'], first['draw'], first['away']],
                'odds_to': [last['home'], last['draw'], last['away']],
                'prob_from': [round(x, 4) for x in pf], 'prob_to': [round(x, 4) for x in pl],
                'delta_pp': [round((y - x) * 100, 2) for x, y in zip(pf, pl)]}
    # 同源记录检查：与竞彩不让球三向完全一致
    same = [r for r in os_ if [r['home'], r['draw'], r['away']] == m['jc']['p0']]
    out['matches'][code] = {
        'no': m['no'], 'home': m['home'], 'away': m['away'], 'platform_match': full,
        'platform_match_id': latest['match_id'] if latest else None,
        'n_odds_records': len(os_), 'n_companies': len({r['company'] for r in os_}),
        'n_same_as_jc': len(same), 'same_companies': sorted({r['company'] for r in same}),
        'eu_latest': ({'company': latest['company'], 'home': latest['home'], 'draw': latest['draw'],
                       'away': latest['away'], 'changed_at': latest['changed_at']} if latest else None),
        'eu_latest_fair': [round(x, 5) for x in eu_probs] if eu_probs else None,
        'eu_liquidity_move': move,
        'eu_records': [{'t': r['changed_at'], 'company': r['company'],
                        'odds': [r['home'], r['draw'], r['away']]} for r in os_],
        'platform_predictions': [{'id': r['id'], 'model': r['model'], 'predict_type': r['predict_type'],
                                  'home_predict': r['home_predict'], 'draw_predict': r['draw_predict'],
                                  'away_predict': r['away_predict'], 'confidence': r['confidence'],
                                  'predicted_at': r['predicted_at'], 'status': r['status']} for r in ps_],
    }
    e = out['matches'][code]
    print(f"{code} {m['home']}-{m['away']}: 欧指{len(os_)}条/{e['n_companies']}家 同源{len(same)}条 "
          f"最新{latest['company'] if latest else '—'} "
          f"{[latest['home'],latest['draw'],latest['away']] if latest else '—'} "
          f"去水{[round(x*100,1) for x in eu_probs] if eu_probs else '—'} "
          f"迁移{'有' if move else '无'} 平台pending预测{len(ps_)}条")

p = os.path.join(SNAP, 'external_anchor_1229.json')
json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SAVED', p)
