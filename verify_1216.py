#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-16 5场研判独立复现检验：复用引擎重算，校验结果文件一致（双约束口径）"""
import json, os, sys
HERE=os.path.dirname(os.path.abspath(__file__))
def _find(fname, sub):
    for p in [os.path.join(HERE,sub,fname), os.path.join(HERE,fname)]:
        if os.path.exists(p): return p
    return os.path.join(HERE,sub,fname)
sys.path.insert(0, os.path.dirname(_find('goals_engine_v2.py','engine')))
import goals_engine_v2 as G
def data(fname): return _find(fname,'data')
ms=json.load(open(data('matches_1216.json'),encoding='utf-8'))
rs=json.load(open(data('preds_1216_result.json'),encoding='utf-8'))
assert len(ms)==len(rs)==5, '场次数不符'
checks=0
for m,r in zip(ms,rs):
    jc=m['jc']; h=float(jc['hcap'])
    P0=G.shin_devig(jc['p0'])[0]
    P1=G.shin_devig(jc['ph'])[0]
    assert abs(sum(P0)-1)<1e-6 and abs(sum(P1)-1)<1e-6, f"{m['no']} 去水未归一"
    fit=G.fit_lambda([('spf',tuple(P0)),('rq',h,tuple(P1))])
    mat=fit['mat']
    p=G.outcome_probs(mat)
    hc=G.hcap_outcome_probs(mat,h)
    tot=G.totals_from_mat(mat)
    ml=sum((i+j)*mat[i][j] for i in range(9) for j in range(9))
    # 逐项比对
    for got,exp in zip(r['model_1x2'],p): assert abs(got-exp)<5e-4, f"{m['no']} 1X2不符"; checks+=1
    for got,exp in zip(r['model_hcap'],hc): assert abs(got-exp)<5e-4, f"{m['no']} 让球不符"; checks+=1
    assert abs(r['mu_total']-ml)<5e-3, f"{m['no']} μ不符"; checks+=1
    assert abs(r['fit']['lh']-fit['lh'])<5e-3 and abs(r['fit']['la']-fit['la'])<5e-3, f"{m['no']} λ不符"; checks+=1
    for k in range(8): assert abs(r['totals'][str(k)]-tot[k])<5e-4, f"{m['no']} 总进球{k}不符"; checks+=1
    ou25=sum(v for k,v in tot.items() if k>=3)
    assert abs(r['ou25']-ou25)<5e-4, f"{m['no']} ou25不符"; checks+=1
    print(f"场{m['no']} {m['home']}-{m['away']}: λ={fit['lh']:.3f}/{fit['la']:.3f} RMSE={fit['rmse']:.4f} 1X2={[round(x,3) for x in p]} OK")
print(f"PASS: 5场全复现，共{checks}项断言通过")
