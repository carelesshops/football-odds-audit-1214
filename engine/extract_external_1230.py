#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-30 周三8场：从本批实时平台快照抽取外部锚。
输出 snapshot_1230/external_anchor_1230.json
口径：平台欧系指数与平台模型预测属多公司定价源，池内可能含与竞彩标准三向一致的同源记录，
故不作「完全独立源」表述；欧指仅作方向一致性检查，本批 8 场全部双盘口，不参与拟合。
"""
import json, os, sys, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
SNAP = os.path.join(ROOT, 'snapshot_1230')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(ROOT, 'data', 'matches_1230.json'), encoding='utf-8'))
odds = json.load(open(os.path.join(SNAP, 'platform_odds.json'), encoding='utf-8'))['odds']
preds = json.load(open(os.path.join(SNAP, 'platform_predictions.json'), encoding='utf-8'))['predictions']
odds = list({(r['match_id'], r['company'], r['changed_at']): r for r in odds}.values())
preds = list({r['id']: r for r in preds}.values())

# 竞彩简称 -> 平台全名（逐场精确锚定，禁止子串模糊匹配）
ALIAS = {
    '周三001': ('布里斯班狮吼', '珀斯光荣'),
    '周三002': ('曼彻斯特联', '桑德兰'),
    '周三003': ('考文垂', '布伦特福德'),
    '周三004': ('水晶宫', '伯恩茅斯'),
    '周三005': ('纽卡斯尔联', '诺丁汉森林'),
    '周三006': ('富勒姆', '阿森纳'),
    '周三007': ('阿斯顿维拉', '利物浦'),
    '周三008': ('伊普斯维奇', '切尔西'),
}

out = {'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
       'source': 'soccerdreamai.com 公开接口 /api/odds 与 /api/predictions（本批实时 8 页/4 页并集）',
       'pool': {'n_odds_records': len(odds), 'n_matches_in_odds': len({r['match_id'] for r in odds}),
                'n_companies': len({r['company'] for r in odds}), 'n_predictions': len(preds)},
       'caliber': ('平台欧系指数与模型预测属多公司定价源/模型源，池内可能含与竞彩标准三向一致的同源记录，'
                   '不宣称「完全独立」；欧系指数为三向十进制赔率、含各自水位，与竞彩含返奖率定价不同口径，'
                   '仅作方向一致性检查，不等于同概率，也不构成对本地结论的独立验证。'
                   '本批 8 场全部双盘口，外部源不参与拟合。'
                   '模型 confidence 为平台未校准输出，不作本地结论置信度。'),
       'matches': {}}

for m in ms:
    code = m['code']; h, a = ALIAS[code]
    full = h + ' vs ' + a
    os_ = [r for r in odds if r.get('match') == full]
    ps_ = [r for r in preds if r.get('home') == h and r.get('away') == a and r.get('status') == 'pending']
    os_.sort(key=lambda r: r.get('changed_at') or '')
    latest = os_[-1] if os_ else None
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
                'prob_from': [round(x, 5) for x in pf], 'prob_to': [round(x, 5) for x in pl],
                'delta_pp': [round((y - x) * 100, 2) for x, y in zip(pf, pl)]}
    jc0 = m['jc']['p0']
    jc_p0, _, _ = G.shin_devig(jc0)
    # 同源检测：平台三向与竞彩不让球三向完全一致（十进制等值）
    same = []
    for r in os_:
        if abs(r['home'] - jc0[0]) < 1e-9 and abs(r['draw'] - jc0[1]) < 1e-9 and abs(r['away'] - jc0[2]) < 1e-9:
            same.append(r['company'])
    out['matches'][code] = {
        'no': m['no'], 'home': m['home'], 'away': m['away'],
        'platform_match': full,
        'platform_match_id': (latest or {}).get('match_id'),
        'n_odds_records': len(os_),
        'n_companies': len({r['company'] for r in os_}),
        'n_same_as_jc': len(same), 'same_companies': sorted(set(same)),
        'eu_latest': (None if not latest else {
            'company': latest['company'], 'home': latest['home'], 'draw': latest['draw'],
            'away': latest['away'], 'changed_at': latest['changed_at']}),
        'eu_latest_fair': ([round(x, 5) for x in eu_probs] if eu_probs else None),
        'eu_liquidity_move': move,
        'eu_records': [{'t': r['changed_at'], 'company': r['company'],
                        'odds': [r['home'], r['draw'], r['away']]} for r in os_],
        'jc_fair_1x2': [round(x, 5) for x in jc_p0],
        'platform_predictions': [{'id': p['id'], 'model': p.get('model_name'), 'predict_type': p.get('predict_type'),
                                  'home_predict': p.get('home_predict'), 'draw_predict': p.get('draw_predict'),
                                  'away_predict': p.get('away_predict'), 'confidence': p.get('confidence'),
                                  'predicted_at': p.get('predicted_at'), 'status': p.get('status')}
                                 for p in ps_],
    }

json.dump(out, open(os.path.join(SNAP, 'external_anchor_1230.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
for m in ms:
    e = out['matches'][m['code']]
    print(f"{m['code']} {m['home']:6s}-{m['away']:6s} 指数{e['n_odds_records']:>3d}条/{e['n_companies']}家 "
          f"同源{e['n_same_as_jc']} 迁移={'有' if e['eu_liquidity_move'] else '无'} 平台预测{len(e['platform_predictions'])}条")
print('SAVED external_anchor_1230.json')
