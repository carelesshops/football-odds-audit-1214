#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-31 周四1场：赔率去水独立算法互校。
覆盖本批实际用到的全部赔率集：1 场双盘口×2 = 2 组竞彩盘口，
另加平台多公司三向指数最新锚 1 组，合计 3 组。

环境留痕：本轮 sports-skills CLI 在运行时环境中缺失（Scripts 目录为空、SDK 未安装），
故以独立牛顿法 Shin(1993) 求解器替代 CLI 做独立算法互校；求解路径与本地引擎二分法不同，
可复现地核验工程实现正确性。不宣称外部独立数据源验证。
"""
import json, os, sys, datetime, math
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_1231')
sys.path.insert(0, BASE)
import goals_engine_v2 as G


def shin_newton(odds, tol=1e-14, itmax=200):
    """独立实现：用牛顿法解 Shin(1993) 均衡方程 Σp_i(z)=1（本地引擎为二分法）。"""
    pi = [1.0 / o for o in odds]
    Q = sum(pi)
    def probs(z):
        if abs(1.0 - z) < 1e-12:
            return [x / Q for x in pi]
        return [(math.sqrt(z * z + 4 * (1 - z) * (x * x / Q)) - z) / (2 * (1 - z)) for x in pi]
    def f(z):
        return sum(probs(z)) - 1.0
    lo, hi = 0.0, 0.999999
    z = 0.5
    for _ in range(itmax):
        fz = f(z)
        if abs(fz) < tol:
            break
        if fz > 0: lo = z
        else: hi = z
        h = 1e-7
        a, b = max(lo, z - h), min(hi, z + h)
        df = (f(b) - f(a)) / max(1e-12, b - a)
        zn = z - fz / df if abs(df) > 1e-12 else (lo + hi) / 2
        z = zn if lo < zn < hi else (lo + hi) / 2
    return probs(z), z, Q


def power_devig(odds):
    """幂去水作为第三路径交叉对照（不参与拟合）。"""
    pi = [1.0 / o for o in odds]
    lo, hi = 0.1, 3.0
    for _ in range(200):
        k = (lo + hi) / 2
        if sum(x ** k for x in pi) > 1: lo = k
        else: hi = k
    k = (lo + hi) / 2
    return [x ** k for x in pi], k


ms = json.load(open(os.path.join(DATA, 'matches_1231.json'), encoding='utf-8'))
ext = json.load(open(os.path.join(SNAP, 'external_anchor_1231.json'), encoding='utf-8'))['matches']
out = []; max_diff = 0.0; n_sets = 0; n_jc = 0; n_ext = 0
for m in ms:
    row = {'no': m['no'], 'code': m['code'], 'home': m['home'], 'away': m['away'], 'pairs': {}}
    sets = [('竞彩不让球', m['jc']['p0']), ('竞彩让球', m['jc']['ph'])]
    e = ext[m['code']]['eu_latest']
    if e: sets.append(('多公司三向指数锚', [e['home'], e['draw'], e['away']]))
    else: raise AssertionError(f"{m['code']} 缺多公司三向指数锚，需补抓快照")
    for tag, odds in sets:
        gn, gz, gq = shin_newton(odds)
        gp, gk = power_devig(odds)
        lp, lz, lq = G.shin_devig(odds)
        diffs = [abs(a - b) for a, b in zip(gn, lp)]
        mx = max(diffs); max_diff = max(max_diff, mx); n_sets += 1
        if tag.startswith('竞彩'): n_jc += 1
        else: n_ext += 1
        row['pairs'][tag] = {
            'odds': odds,
            'newton_shin_fair': [round(x, 8) for x in gn],
            'local_fair': [round(x, 8) for x in lp],
            'power_fair': [round(x, 8) for x in gp],
            'max_abs_diff': round(mx, 10),
            'newton_shin_z': round(gz, 8), 'local_shin_z': round(lz, 8),
            'shin_z_diff': round(abs(gz - lz), 10),
            'newton_overround': round(gq, 8), 'local_overround': round(lq, 8),
            'power_k': round(gk, 6),
            'main_dir_agree': (gn.index(max(gn)) == lp.index(max(lp)) == gp.index(max(gp))),
            'match': mx < 1e-8 and abs(gz - lz) < 1e-8 and abs(gq - lq) < 1e-12,
        }
    out.append(row)
    print(f"场{m['no']:>2} {len(sets)}组 最大偏差={max(p['max_abs_diff'] for p in row['pairs'].values()):.2e}")

cli_ver = None
prev = os.path.join(DATA, 'skill_crosscheck_1230.json')
if os.path.exists(prev):
    cli_ver = json.load(open(prev, encoding='utf-8')).get('cli_version')

summary = {
    'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
    'cli_status': ('本轮 sports-skills CLI 与 SDK 在环境中缺失，未调用；改用独立牛顿法 Shin 求解器互校，'
                   '该实现与本地二分法求解路径不同，仅升格工程实现正确性，不构成独立数据源验证。'),
    'cli_version_prev_batch': cli_ver,
    'local_engine': 'goals_engine_v2.shin_devig (Shin 1993, 二分法)',
    'independent_check': 'shin_newton (Shin 1993, 牛顿法) + power_devig 第三路径对照',
    'n_odds_sets': n_sets, 'n_jc_sets': n_jc, 'n_external_sets': n_ext,
    'max_abs_prob_diff': round(max_diff, 10),
    'all_match': all(p['match'] for r in out for p in r['pairs'].values()),
    'all_main_dir_agree': all(p['main_dir_agree'] for r in out for p in r['pairs'].values()),
    'note': ('2 组竞彩盘口 + 1 组多公司三向指数锚 = 3 组赔率全覆盖；属同源赔率的独立算法互校层，'
             '只升格工程实现正确性，不构成独立数据源对预测结论的验证。'
             '本批平台指数池内检出 1 条「竞*官方」与竞彩标准三向完全一致的同源记录，已留痕，不宣称完全独立。'),
    'rows': out,
}
json.dump(summary, open(os.path.join(DATA, 'skill_crosscheck_1231.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('SAVED skill_crosscheck_1231.json all_match=', summary['all_match'],
      'n_sets=', n_sets, 'max_diff=', summary['max_abs_prob_diff'])
