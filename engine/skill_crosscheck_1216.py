#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-16 五场：新技能 betting.devig(shin) 与本地 goals_engine_v2.shin_devig 全量互校"""
import json, os, subprocess, sys

BASE = os.path.dirname(os.path.abspath(__file__))
CLI = r'C:/Users/Gslovevip/.workbuddy/binaries/python/versions/3.13.12/Scripts/sports-skills.exe'
sys.path.insert(0, BASE)
import goals_engine_v2 as G

ms = json.load(open(os.path.join(BASE, 'matches_1216.json'), encoding='utf-8'))
out = []
max_diff = 0.0
for m in ms:
    row = {'no': m['no'], 'home': m['home'], 'away': m['away'], 'pairs': {}}
    for tag, odds in [('不让球', m['jc']['p0']), ('让球', m['jc']['ph'])]:
        cmd = [CLI, 'betting', 'devig', '--odds=' + ','.join(str(x) for x in odds),
               '--format=decimal', '--method=shin']
        raw = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        doc = json.loads(raw.stdout)
        assert doc.get('status'), f"CLI失败 {m['no']} {tag}: {raw.stdout[:200]}"
        d = doc['data']
        gh = [o['fair_prob'] for o in d['outcomes']]
        GZ = d.get('shin_z')
        GO = d.get('overround')
        lp, lz, lq = G.shin_devig(odds)
        diffs = [abs(a - b) for a, b in zip(gh, lp)]
        dz = abs(float(GZ) - float(lz)) if GZ is not None else None
        dq = abs(float(GO) - float(lq)) if GO is not None else None
        mx = max(diffs)
        max_diff = max(max_diff, mx)
        row['pairs'][tag] = {
            'odds': odds,
            'github_fair': [round(x, 6) for x in gh],
            'local_fair': [round(x, 6) for x in lp],
            'max_abs_diff': round(mx, 8),
            'github_shin_z': GZ, 'local_shin_z': round(lz, 6), 'shin_z_diff': None if dz is None else round(dz, 8),
            'github_overround': GO, 'local_overround': round(lq, 6), 'overround_diff': None if dq is None else round(dq, 8),
            'match': mx < 1e-5 and (dz is None or dz < 1e-5) and (dq is None or dq < 1e-5),
        }
        print(f"场{m['no']:>2} {tag} 最大偏差={mx:.2e} z偏差={dz} overround偏差={dq}")
    out.append(row)

summary = {
    'generated_at': __import__('datetime').datetime.now().isoformat(timespec='seconds'),
    'cli_version': subprocess.run([CLI, '--version'], capture_output=True, text=True, timeout=30).stdout.strip(),
    'local_engine': 'goals_engine_v2.shin_devig (Shin 1993)',
    'github_skill': 'machina-sports/sports-skills betting.devig method=shin',
    'n_odds_sets': sum(len(r['pairs']) for r in out),
    'max_abs_prob_diff': round(max_diff, 8),
    'all_match': all(p['match'] for r in out for p in r['pairs'].values()),
    'rows': out,
}
fp = os.path.join(BASE, 'skill_crosscheck_1216.json')
json.dump(summary, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SAVED', fp, 'all_match=', summary['all_match'], 'max_diff=', summary['max_abs_prob_diff'])
