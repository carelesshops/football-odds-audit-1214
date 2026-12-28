#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-28 周一4场：从本批实时平台快照抽取独立外部锚（欧系指数多时点 + 平台预测），供拟合与交叉核验。
输出 snapshot_1228/external_anchor_1228.json
口径：/soccerdreamai.com 公开接口 /api/odds、/api/predictions；与竞彩盘口非同源，属独立市场数据源。"""
import json, os, sys, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
SNAP = os.path.join(ROOT, 'snapshot_1228')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(ROOT, 'data', 'matches_1228.json'), encoding='utf-8'))
odds = json.load(open(os.path.join(SNAP, 'platform_odds.json'), encoding='utf-8'))['odds']
preds = json.load(open(os.path.join(SNAP, 'platform_predictions.json'), encoding='utf-8'))['predictions']

# 竞彩简称 -> 平台全称（逐场锚定，避免子串误配）
ALIAS = {
    '周一001': ('悉尼FC', '麦克阿瑟FC'),
    '周一002': ('马里迪莫', '布拉加'),
    '周一003': ('吉尔维森特', '阿罗卡'),
    '周一004': ('波尔图', '马德拉国民'),
}

def belongs(rec, m):
    h, a = ALIAS[m['code']]
    s = str(rec.get('match') or (str(rec.get('home', '')) + '|' + str(rec.get('away', ''))))
    return h in s and a in s

out = {'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
       'source': 'soccerdreamai.com 公开接口 /api/odds 与 /api/predictions（本批实时拉取）',
       'caliber': ('平台欧系指数与平台模型预测属独立于竞彩盘口的市场/模型数据源；'
                   '欧系指数为三向十进制赔率、含各自水位，与竞彩含返奖率定价不同口径，'
                   '仅作方向一致性检查与单盘口外生锚，不等同于竞彩官方非让球盘、不保证同概率。'),
       'matches': {}}

for m in ms:
    code = m['code']
    os_ = [r for r in odds if belongs(r, m)]
    ps_ = [r for r in preds if belongs(r, m)]
    os_.sort(key=lambda r: r.get('changed_at') or '')
    # 最新一条（全公司口径）与「流动性(英国)」首末迁移
    latest = os_[-1] if os_ else None
    liq = [r for r in os_ if r.get('company') == '流动性(英国)']
    # 迁移序列：优先「流动性(英国)」同公司首末；不足两条时退到该场记录最多的同公司口径
    seq = liq if len(liq) >= 2 else []
    if not seq:
        by_co = {}
        for r in os_: by_co.setdefault(r['company'], []).append(r)
        seq = max(by_co.values(), key=len, default=[])
    first, last = (seq[0], seq[-1]) if len(seq) >= 2 else (None, None)
    eu_probs = None
    if latest:
        eu_probs, eu_z, eu_q = G.shin_devig([latest['home'], latest['draw'], latest['away']])
    move = None
    if first and last:
        p_first = G.shin_devig([first['home'], first['draw'], first['away']])[0]
        p_last = G.shin_devig([last['home'], last['draw'], last['away']])[0]
        move = {'company': first['company'], 'from': first['changed_at'], 'to': last['changed_at'],
                'n_points': len(seq),
                'odds_from': [first['home'], first['draw'], first['away']],
                'odds_to': [last['home'], last['draw'], last['away']],
                'prob_from': [round(x, 4) for x in p_first],
                'prob_to': [round(x, 4) for x in p_last],
                'delta_pp': [round((b - a) * 100, 2) for a, b in zip(p_first, p_last)]}
    out['matches'][code] = {
        'no': m['no'], 'home': m['home'], 'away': m['away'],
        'platform_match': latest['match'] if latest else (ALIAS[code][0] + ' vs ' + ALIAS[code][1]),
        'platform_match_id': latest['match_id'] if latest else None,
        'n_odds_records': len(os_),
        'n_companies': len({r['company'] for r in os_}),
        'eu_latest': ({'company': latest['company'], 'home': latest['home'], 'draw': latest['draw'],
                       'away': latest['away'], 'changed_at': latest['changed_at']} if latest else None),
        'eu_latest_fair': [round(x, 5) for x in eu_probs] if eu_probs else None,
        'eu_liquidity_move': move,
        'eu_records': [{'t': r['changed_at'], 'company': r['company'],
                        'odds': [r['home'], r['draw'], r['away']]} for r in os_],
        'platform_predictions': [{'model': r['model'], 'predict_type': r['predict_type'],
                                  'home_predict': r['home_predict'], 'draw_predict': r['draw_predict'],
                                  'away_predict': r['away_predict'], 'confidence': r['confidence'],
                                  'predicted_at': r['predicted_at'], 'status': r['status']} for r in ps_],
    }
    e = out['matches'][code]
    print(f"{code} {m['home']}-{m['away']}: 欧指{len(os_)}条/{e['n_companies']}家 "
          f"最新{latest['company'] if latest else '—'} "
          f"{[latest['home'],latest['draw'],latest['away']] if latest else '—'} "
          f"去水{[round(x*100,1) for x in eu_probs] if eu_probs else '—'} "
          f"迁移{'有' if move else '无'} 平台预测{len(ps_)}条")

p = os.path.join(SNAP, 'external_anchor_1228.json')
json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SAVED', p)
