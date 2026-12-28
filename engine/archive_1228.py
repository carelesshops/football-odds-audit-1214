#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-28 周一4场 归档到 GitHub（Git Data API，基于远程树增量提交）。"""
import json, os, subprocess, urllib.request, urllib.error

REPO = 'carelesshops/football-odds-audit-1214'
BASE = 'https://api.github.com/repos/' + REPO
ROOT = os.path.dirname(os.path.abspath(__file__)) + '/..'

def token():
    r = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith('password='):
            return line.split('=', 1)[1]
    raise RuntimeError('no token')

TOK = token()

def api(method, path, payload=None):
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header('Authorization', 'token ' + TOK)
    req.add_header('Cache-Control', 'no-cache')
    req.add_header('User-Agent', 'wb-archive')
    req.add_header('Accept', 'application/vnd.github+json')
    if data: req.add_header('Content-Type', 'application/json')
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, e.read().decode('utf-8')[:500]); raise

ref = api('GET', '/git/ref/heads/main?nocache=' + str(os.getpid()))
head = ref['object']['sha']
commit = api('GET', '/git/commits/' + head)
base_tree = commit['tree']['sha']
print('head', head, 'tree', base_tree)

files = [
    'data/matches_1228.json',
    'data/preds_1228_result.json',
    'data/skill_crosscheck_1228.json',
    'engine/predict_1228.py',
    'engine/skill_crosscheck_1228.py',
    'engine/extract_external_1228.py',
    'engine/gen_report_1228.py',
    'engine/archive_1228.py',
    'snapshot_1228/external_anchor_1228.json',
    'snapshot_1228/report_tags_1228.json',
    'snapshot_1228/platform_capability.json',
    'snapshot_1228/platform_kpi.json',
    'snapshot_1228/platform_leaderboard.json',
    'snapshot_1228/platform_leagues.json',
    'snapshot_1228/platform_predictions.json',
    'snapshot_1228/platform_odds.json',
    'snapshot_1228/member_eu_1228.json',
    'snapshot_1228/member_goals_1228.json',
    'snapshot_1228/member_upset_1228.json',
    'snapshot_1228/member_arb_1228.json',
    'snapshot_1228/member_audit_1228.json',
    'reports/竞彩4场赛前研判_20261228_技能互校版.html',
    'verify_1228.py',
]

tree_entries = []
for f in files:
    path = os.path.join(ROOT, f)
    content = open(path, 'rb').read()
    blob = api('POST', '/git/blobs', {'content': content.decode('utf-8'), 'encoding': 'utf-8'})
    tree_entries.append({'path': f, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
    print('blob', f, blob['sha'][:10])

tree = api('POST', '/git/trees', {'base_tree': base_tree, 'tree': tree_entries})
print('tree', tree['sha'])

msg = ('12-28 周一4场赛前研判（技能互校版）：4/4让球方向试算一致+11组Shin去水互校+194项断言；'
       '首次引入独立欧系指数/平台预测做方向一致性核验与场4单盘口外生锚；'
       '实时能力分层画像+专家团5维复核；质量审计复审采信·观察级（H1-H9硬修订闭环）')
new_commit = api('POST', '/git/commits', {'message': msg, 'tree': tree['sha'], 'parents': [head]})
print('commit', new_commit['sha'])
updated = api('PATCH', '/git/refs/heads/main', {'sha': new_commit['sha'], 'force': False})
print('ref updated ->', updated['object']['sha'])
print('ARCHIVE_OK', new_commit['sha'])
