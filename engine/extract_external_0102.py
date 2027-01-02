#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2027-01-02 周六16场：从本批实时平台快照抽取外部锚。
输出 snapshot_0102/external_anchor_0102.json
口径：平台欧系指数与平台模型预测属多公司定价源/模型源，逐条三层同源复核（严格等值 / >=2/3 / 全池扫描），
不宣称「完全独立」；欧指仅作方向一致性检查，不参与拟合。
周六017 不让球未开售（p0=None），同源三层检测跳过本场。
"""
import json, os, sys, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
SNAP = os.path.join(ROOT, 'snapshot_0102')
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(ROOT, 'data', 'matches_0102.json'), encoding='utf-8'))['matches']
odds = json.load(open(os.path.join(SNAP, 'platform_odds.json'), encoding='utf-8'))['odds']
preds = json.load(open(os.path.join(SNAP, 'platform_predictions.json'), encoding='utf-8'))['predictions']
odds = list({(r['match_id'], r['company'], r['changed_at']): r for r in odds}.values())
preds = list({r['id']: r for r in preds}.values())

# 竞彩简称 -> 平台全名（已核对本批指数池，精确锚定）
ALIAS = {
 '周六001': ('悉尼FC', '布里斯班狮吼'),
 '周六002': ('卡利亚里', '热那亚'),
 '周六003': ('巴列卡诺', '马德里竞技'),
 '周六004': ('佛罗伦萨', '拉齐奥'),
 '周六005': ('都灵', '威尼斯'),
 '周六011': ('莱万特', '瓦伦西亚'),
 '周六012': ('布雷斯特', '马赛'),
 '周六013': ('罗马', '弗罗西诺内'),
 '周六015': ('皇家社会', '奥萨苏纳'),
 '周六016': ('蒙扎', 'AC米兰'),
 '周六017': ('西班牙人', '巴塞罗那'),
 '周六018': ('图卢兹', '昂热'),
 '周六019': ('特鲁瓦', '雷恩'),
 '周六020': ('洛里昂', '欧塞尔'),
 '周六021': ('摩纳哥', '尼斯'),
 '周六022': ('葡萄牙体育', '圣克拉拉'),
}

out = {'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
       'source': 'soccerdreamai.com 公开接口 /api/odds（40页×100）与 /api/predictions（30页×100）本批实时并集',
       'pool': {'n_odds_records': len(odds), 'n_matches_in_odds': len({r['match_id'] for r in odds}),
                'n_companies': len({r['company'] for r in odds}), 'n_predictions': len(preds)},
       'caliber': ('平台欧系指数与模型预测属多公司定价源/模型源，逐条同源复核并留痕，不宣称「完全独立」；'
                   '欧系指数为三向十进制赔率、含各自水位，与竞彩含返奖率定价不同口径，仅作方向一致性检查，'
                   '不等于同概率，也不构成对本地结论的独立验证。'
                   '模型 confidence 为平台未校准输出，不作本地结论置信度。'
                   '周六017 不让球未开售，同源检测跳过。'),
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
    same, same_loose, same_loose_pool = [], [], []
    jc_p0 = None
    if jc0:
        jc_p0, _, _ = G.shin_devig(jc0)
        for r in odds:
            if abs(r['home'] - jc0[0]) < 1e-9 and abs(r['draw'] - jc0[1]) < 1e-9 and abs(r['away'] - jc0[2]) < 1e-9:
                same.append((r['company'], r['match'], r['changed_at']))
        for r in odds:
            if sum(abs(x - y) < 1e-9 for x, y in zip([r['home'], r['draw'], r['away']], jc0)) >= 2:
                same_loose_pool.append((r['company'], r['match']))
                if r.get('match') == full:
                    same_loose.append((r['company'], r['match']))
    out['matches'][code] = {
        'no': m['no'], 'home': m['home'], 'away': m['away'],
        'platform_match': full,
        'platform_match_id': (latest or {}).get('match_id'),
        'n_odds_records': len(os_),
        'n_companies': len({r['company'] for r in os_}),
        'n_same_as_jc': len(same), 'same_companies': sorted({x[0] for x in same}),
        'same_details': [{'company': a, 'match': b, 't': c} for a, b, c in same],
        'n_same_loose_2of3': len(same_loose),
        'n_same_loose_2of3_pool': len(same_loose_pool),
        'eu_latest': (None if not latest else {
            'company': latest['company'], 'home': latest['home'], 'draw': latest['draw'],
            'away': latest['away'], 'changed_at': latest['changed_at']}),
        'eu_latest_fair': ([round(x, 5) for x in eu_probs] if eu_probs else None),
        'eu_liquidity_move': move,
        'eu_records': [{'t': r['changed_at'], 'company': r['company'],
                        'odds': [r['home'], r['draw'], r['away']]} for r in os_],
        'jc_fair_1x2': ([round(x, 5) for x in jc_p0] if jc_p0 else None),
        'platform_predictions': [{'id': p['id'], 'model': p.get('model') or p.get('model_name'),
                                  'predict_type': p.get('predict_type'),
                                  'confidence': p.get('confidence'),
                                  'predicted_at': p.get('predicted_at'), 'status': p.get('status')}
                                 for p in ps_],
    }

json.dump(out, open(os.path.join(SNAP, 'external_anchor_0102.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
for m in ms:
    e = out['matches'][m['code']]
    print(f"{m['code']} {m['home']:6s}-{m['away']:6s} 指数{e['n_odds_records']:>3d}条/{e['n_companies']:>2d}家 "
          f"同源{e['n_same_as_jc']}条({e['same_companies']}) 迁移={'有' if e['eu_liquidity_move'] else '无'} "
          f"平台预测{len(e['platform_predictions'])}条")
print('SAVED external_anchor_0102.json')
