#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-15 澳超1场：赔率双约束拟合 + 比分推演（复用1214口径）"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import goals_engine_v2 as G

BASE = os.path.dirname(os.path.abspath(__file__))
ms = json.load(open(os.path.join(BASE,'matches_1215.json'),encoding='utf-8'))
out=[]
for m in ms:
    p0=m['p0']; ph=m['ph']; h=float(m['hcap'])
    P0=G.shin_devig(p0)[0] if p0 else None
    P1=G.shin_devig(ph)[0]
    targets=[]
    if P0: targets.append(('spf',tuple(P0)))
    targets.append(('rq',h,tuple(P1)))
    fit=G.fit_lambda(targets)
    mat=fit['mat']
    ph_,pd_,pa_=G.outcome_probs(mat)
    phc,pdc,pac=G.hcap_outcome_probs(mat,h)
    tot=G.totals_from_mat(mat)
    top=G.top_scores(mat,k=6)
    ml=sum((i+j)*mat[i][j] for i in range(9) for j in range(9))
    ou25=sum(v for k,v in tot.items() if k>=3)
    ou35=sum(v for k,v in tot.items() if k>=4)
    plat=m.get('plat',[])
    latest=max(plat,key=lambda x:x['at']) if plat else None
    plat_pick=['主','平','客'][latest['p'].index(min(latest['p']))] if latest else None
    plat_pts=sorted(set(p['pt'] for p in plat)) if plat else []
    m2=dict(m)
    m2.update({
        'P0':[round(x,4) for x in P0] if P0 else None,
        'P1':[round(x,4) for x in P1],
        'fit':{'lh':round(fit['lh'],3),'la':round(fit['la'],3),'rmse':round(fit['rmse'],4),'rho':fit['rho']},
        'model_1x2':[round(x,4) for x in (ph_,pd_,pa_)],
        'model_hcap':[round(x,4) for x in (phc,pdc,pac)],
        'model_pick':['主','平','客'][[ph_,pd_,pa_].index(max(ph_,pd_,pa_))],
        'mu_home':round(sum(i*mat[i][j] for i in range(9) for j in range(9)),3),
        'mu_away':round(sum(j*mat[i][j] for i in range(9) for j in range(9)),3),
        'mu_total':round(ml,3),
        'top_scores':top,'ou25':round(ou25,4),'ou35':round(ou35,4),
        'totals':{str(k):round(v,4) for k,v in sorted(tot.items())},
        'plat_latest':latest,'plat_pick':plat_pick,'plat_pts':plat_pts,
        'lead_pp':round((max(ph_,pd_,pa_)-sorted([ph_,pd_,pa_])[-2])*100,1)
    })
    out.append(m2)
    print(f"{m['no']:2d} {m['home'][:6]:<6}-{m['away'][:6]:<6} λ={fit['lh']:.2f}/{fit['la']:.2f} "
          f"1X2={ph_*100:.1f}/{pd_*100:.1f}/{pa_*100:.1f} pick={m2['model_pick']} lead={m2['lead_pp']}pp "
          f"让球={phc*100:.1f}/{pdc*100:.1f}/{pac*100:.1f} 比分={top[0][0]} 总={ml:.2f} RMSE={fit['rmse']:.4f} "
          f"平台argmin={plat_pick} pt={'/'.join(plat_pts)}")
    print('  比分TOP6:',top)

json.dump(out,open(os.path.join(BASE,'preds_1215_result.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('SAVED preds_1215_result.json')
