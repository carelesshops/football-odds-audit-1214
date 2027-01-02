#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2027-01-02 周六16场 归档到 GitHub（Git Data API，基于远程树增量提交）。"""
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
    'data/matches_0102.json',
    'data/preds_0102_result.json',
    'data/skill_crosscheck_0102.json',
    'data/final_scores_0102.json',
    'engine/predict_0102.py',
    'engine/skill_crosscheck_0102.py',
    'engine/extract_external_0102.py',
    'engine/gen_report_0102.py',
    'engine/archive_0102.py',
    'verify_0102.py',
    'snapshot_0102/external_anchor_0102.json',
    'snapshot_0102/platform_capability.json',
    'snapshot_0102/platform_kpi.json',
    'snapshot_0102/platform_leaderboard.json',
    'snapshot_0102/platform_leagues.json',
    'snapshot_0102/platform_predictions.json',
    'snapshot_0102/platform_odds.json',
    'snapshot_0102/fetch_platform.py',
    'snapshot_0102/member_eu_0102.json',
    'snapshot_0102/member_goals_0102.json',
    'snapshot_0102/member_upset_0102.json',
    'snapshot_0102/member_arb_0102.json',
    'snapshot_0102/member_audit_0102.json',
    'reports/竞彩16场赛前研判_20270102_技能互校版.html',
]

entries = []
for f in files:
    p = os.path.join(ROOT, f)
    blob = api('POST', '/git/blobs', {'content': open(p, encoding='utf-8').read(), 'encoding': 'utf-8'})
    entries.append({'path': f, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
    print('blob', f, blob['sha'][:8])

tree = api('POST', '/git/trees', {'base_tree': base_tree, 'tree': entries})
msg = ('2027-01-02 周六16场赛前研判：15场双约束+017单约束欠定，让球线15/15一致，'
       '47组互校偏差0，425项断言通过；四维专家复核+质量审计终审采信·观察级（HR1-HR3闭环）；'
       '唯一比分与胜平负+能力分层画像')
c = api('POST', '/git/commits', {'message': msg, 'tree': tree['sha'], 'parents': [head]})
api('PATCH', '/git/refs/heads/main', {'sha': c['sha'], 'force': False})
print('ARCHIVE_OK', c['sha'])
