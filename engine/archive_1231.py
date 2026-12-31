#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-31 周四1场 归档到 GitHub（Git Data API，基于远程树增量提交）。"""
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
    'data/matches_1231.json',
    'data/preds_1231_result.json',
    'data/skill_crosscheck_1231.json',
    'data/final_scores_1231.json',
    'engine/predict_1231.py',
    'engine/skill_crosscheck_1231.py',
    'engine/extract_external_1231.py',
    'engine/gen_report_1231.py',
    'engine/apply_audit_1231.py',
    'engine/archive_1231.py',
    'snapshot_1231/external_anchor_1231.json',
    'snapshot_1231/platform_capability.json',
    'snapshot_1231/platform_kpi.json',
    'snapshot_1231/platform_leaderboard.json',
    'snapshot_1231/platform_leagues.json',
    'snapshot_1231/platform_predictions.json',
    'snapshot_1231/platform_odds.json',
    'snapshot_1231/member_eu_1231.json',
    'snapshot_1231/member_goals_1231.json',
    'snapshot_1231/member_upset_1231.json',
    'snapshot_1231/member_arb_1231.json',
    'snapshot_1231/member_audit_1231.json',
    'reports/竞彩1场赛前研判_20261231_技能互校版.html',
    'verify_1231.py',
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

msg = ('12-31 周四1场赛前研判（技能互校版）：双约束拟合让球+1与图中标注一致(RMSE 0.0101)；'
       '3组Shin去水独立算法互校(牛顿法vs二分法偏差0)+30项断言；'
       '多公司指数55条/28家28/28客向、严格同源1条竞*官方留痕；'
       '唯一比分0-1(12.64%)+胜平负客胜(56.68%)，两层结算口径分列；'
       '能力分层(优势层27/85.7%、澳超无联赛级背书)+专家团四维复核；'
       '质量审计HR1-HR7闭环、复审采信·观察级，禁用词复扫0命中')
new_commit = api('POST', '/git/commits', {'message': msg, 'tree': tree['sha'], 'parents': [head]})
print('commit', new_commit['sha'])
updated = api('PATCH', '/git/refs/heads/main', {'sha': new_commit['sha'], 'force': False})
print('ref updated ->', updated['object']['sha'])
print('ARCHIVE_OK', new_commit['sha'])
