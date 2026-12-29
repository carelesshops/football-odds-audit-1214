#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-29 周二16场 归档到 GitHub（Git Data API，基于远程树增量提交）。"""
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
    'data/matches_1229.json',
    'data/preds_1229_result.json',
    'data/skill_crosscheck_1229.json',
    'engine/predict_1229.py',
    'engine/skill_crosscheck_1229.py',
    'engine/extract_external_1229.py',
    'engine/gen_report_1229.py',
    'engine/archive_1229.py',
    'snapshot_1229/external_anchor_1229.json',
    'snapshot_1229/report_tags_1229.json',
    'snapshot_1229/platform_capability.json',
    'snapshot_1229/platform_kpi.json',
    'snapshot_1229/platform_leaderboard.json',
    'snapshot_1229/platform_leagues.json',
    'snapshot_1229/platform_predictions.json',
    'snapshot_1229/platform_predictions_p2.json',
    'snapshot_1229/platform_predictions_p3.json',
    'snapshot_1229/platform_predictions_p4.json',
    'snapshot_1229/platform_odds.json',
    'snapshot_1229/platform_odds_p2.json',
    'snapshot_1229/platform_odds_p3.json',
    'snapshot_1229/platform_odds_p4.json',
    'snapshot_1229/member_eu_1229.json',
    'snapshot_1229/member_goals_1229.json',
    'snapshot_1229/member_upset_1229.json',
    'snapshot_1229/member_arb_1229.json',
    'snapshot_1229/member_audit_1229.json',
    'reports/竞彩16场赛前研判_20261229_技能互校版.html',
    'verify_1229.py',
]

missing = [f for f in files if not os.path.exists(os.path.join(ROOT, f))]
assert not missing, '归档文件缺失: ' + str(missing)

tree_entries = []
for f in files:
    path = os.path.join(ROOT, f)
    content = open(path, 'rb').read()
    blob = api('POST', '/git/blobs', {'content': content.decode('utf-8'), 'encoding': 'utf-8'})
    tree_entries.append({'path': f, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
    print('blob', f, blob['sha'][:10])

tree = api('POST', '/git/trees', {'base_tree': base_tree, 'tree': tree_entries})
print('tree', tree['sha'])

msg = ('12-29 周二16场赛前研判（技能互校版）：16/16让球方向试算一致+37组Shin去水互校+663项断言；'
       '多公司三向指数(5场)/平台预测(22条)作方向一致性检查与标签口径待核标注；'
       '实时能力分层(英超优势层/英冠短板层首位,本批11/16为英冠)+专家团5维复核；'
       '质量审计初审存疑(HR1-HR5)逐条修订后复审采信·观察级，PC1-PC8全部闭环')
new_commit = api('POST', '/git/commits', {'message': msg, 'tree': tree['sha'], 'parents': [head]})
print('commit', new_commit['sha'])
updated = api('PATCH', '/git/refs/heads/main', {'sha': new_commit['sha'], 'force': False})
print('ref updated ->', updated['object']['sha'])
print('ARCHIVE_OK', new_commit['sha'])
