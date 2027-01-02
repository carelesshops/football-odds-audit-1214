import json, os, subprocess, sys, datetime
CLI = r'C:/Users/Gslovevip/.workbuddy/plugins/marketplaces/experts/plugins/fenghuang-football-analyst-team/skills/fenghuang-api-access/scripts/fenghuang_client.py'
OUT = os.path.dirname(os.path.abspath(__file__))
env = dict(os.environ, PYTHONIOENCODING='utf-8')

def call(*args):
    r = subprocess.run([sys.executable, CLI, *args, '--json'], capture_output=True, text=True, encoding='utf-8', env=env)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:500])
    return json.loads(r.stdout)

odds, preds = [], []
for p in range(1, 41):
    d = call('odds', '--page-size', '100', '--page', str(p))
    if not d.get('ok'):
        print('odds stop at page', p, d.get('error')); break
    odds.extend(d['odds'])
for p in range(1, 31):
    d = call('predictions', '--limit', '100', '--page', str(p))
    if not d.get('ok'):
        print('preds stop at page', p, d.get('error')); break
    preds.extend(d['predictions'])
odds = list({(r['match_id'], r['company'], r['changed_at']): r for r in odds}.values())
preds = list({r['id']: r for r in preds}.values())
json.dump({'odds': odds, 'fetched_at': datetime.datetime.now().isoformat(timespec='seconds'),
           'pages_odds': 40, 'pages_preds': 30},
          open(os.path.join(OUT, 'platform_odds.json'), 'w', encoding='utf-8'), ensure_ascii=False)
json.dump({'predictions': preds, 'fetched_at': datetime.datetime.now().isoformat(timespec='seconds')},
          open(os.path.join(OUT, 'platform_predictions.json'), 'w', encoding='utf-8'), ensure_ascii=False)
ts = sorted(r['changed_at'] for r in odds)
print('odds', len(odds), 'matches', len({r['match'] for r in odds}), 'companies', len({r['company'] for r in odds}), 'range', ts[0], ts[-1])
print('preds', len(preds), 'teams', len({(r['home'], r['away']) for r in preds}))
