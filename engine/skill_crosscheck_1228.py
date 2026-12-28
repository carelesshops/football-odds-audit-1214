#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-28 周一4场：新技能 betting.devig(shin) 与本地引擎全量互校。
覆盖本批实际用到的全部赔率集：3 场双盘口×2 + 场4仅让球 1 = 7 组竞彩盘口，
另加 4 场各自最新独立欧系指数 = 4 组外部锚，合计 11 组。"""
import json, os, subprocess, sys, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_1228')
CLI = r'C:/Users/Gslovevip/.workbuddy/binaries/python/versions/3.13.12/Scripts/sports-skills.exe'
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(DATA, 'matches_1228.json'), encoding='utf-8'))
ext = json.load(open(os.path.join(SNAP, 'external_anchor_1228.json'), encoding='utf-8'))['matches']
out = []; max_diff = 0.0; n_sets = 0
for m in ms:
    row = {'no': m['no'], 'code': m['code'], 'home': m['home'], 'away': m['away'], 'pairs': {}}
    sets = []
    if m['jc']['p0']: sets.append(('竞彩不让球', m['jc']['p0']))
    sets.append(('竞彩让球', m['jc']['ph']))
    e = ext[m['code']]['eu_latest']
    if e: sets.append(('外部欧系指数锚', [e['home'], e['draw'], e['away']]))
    for tag, odds in sets:
        cmd = [CLI, 'betting', 'devig', '--odds=' + ','.join(str(x) for x in odds),
               '--format=decimal', '--method=shin']
        raw = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        doc = json.loads(raw.stdout)
        assert doc.get('status'), f"CLI失败 {m['no']} {tag}: {raw.stdout[:200]} {raw.stderr[:200]}"
        d = doc['data']
        gh = [o['fair_prob'] for o in d['outcomes']]
        GZ, GO = d.get('shin_z'), d.get('overround')
        lp, lz, lq = G.shin_devig(odds)
        diffs = [abs(a - b) for a, b in zip(gh, lp)]
        dz = abs(float(GZ) - float(lz)) if GZ is not None else None
        dq = abs(float(GO) - float(lq)) if GO is not None else None
        mx = max(diffs); max_diff = max(max_diff, mx); n_sets += 1
        row['pairs'][tag] = {
            'odds': odds,
            'github_fair': [round(x, 6) for x in gh],
            'local_fair': [round(x, 6) for x in lp],
            'max_abs_diff': round(mx, 8),
            'github_shin_z': GZ, 'local_shin_z': round(lz, 6),
            'shin_z_diff': None if dz is None else round(dz, 8),
            'github_overround': GO, 'local_overround': round(lq, 6),
            'overround_diff': None if dq is None else round(dq, 8),
            'match': mx < 1e-5 and (dz is None or dz < 1e-5) and (dq is None or dq < 1e-5),
        }
        print(f"场{m['no']:>2} {tag} 最大偏差={mx:.2e}")
    out.append(row)

summary = {
    'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
    'cli_version': subprocess.run([CLI, '--version'], capture_output=True, text=True, timeout=30).stdout.strip(),
    'local_engine': 'goals_engine_v2.shin_devig (Shin 1993)',
    'github_skill': 'machina-sports/sports-skills v0.45.4 betting.devig method=shin',
    'n_odds_sets': n_sets,
    'n_jc_sets': 7, 'n_external_sets': 4,
    'max_abs_prob_diff': round(max_diff, 8),
    'all_match': all(p['match'] for r in out for p in r['pairs'].values()),
    'note': ('7 组竞彩盘口 + 4 组独立欧系指数锚 = 11 组赔率全覆盖；属同源赔率的独立算法互校层，'
             '只升格工程实现正确性，不构成独立数据源对预测结论的验证（独立源一致性另见 external_check）。'),
    'rows': out,
}
json.dump(summary, open(os.path.join(DATA, 'skill_crosscheck_1228.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('SAVED skill_crosscheck_1228.json all_match=', summary['all_match'],
      'n_sets=', n_sets, 'max_diff=', summary['max_abs_prob_diff'])
