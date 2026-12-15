#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-15 第26125期8场（比分页/北单口径）：平台欧赔单约束拟合 + 比分推演"""
import json, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import goals_engine_v2 as G

BASE = os.path.dirname(os.path.abspath(__file__))
ms = json.load(open(os.path.join(BASE,'matches_1215_8games.json'),encoding='utf-8'))
out=[]
for m in ms:
    p0=m['p0']
    P0=G.shin_devig(p0)[0]
    # 只有不让球一组约束（北单比分页无让球盘赔率）
    fit=G.fit_lambda([('spf',tuple(P0))])
    mat=fit['mat']
    ph_,pd_,pa_=G.outcome_probs(mat)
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
        'P0':[round(x,4) for x in P0],
        'fit':{'lh':round(fit['lh'],3),'la':round(fit['la'],3),'rmse':round(fit['rmse'],4),'rho':fit['rho']},
        'model_1x2':[round(x,4) for x in (ph_,pd_,pa_)],
        'model_pick':['主','平','客'][[ph_,pd_,pa_].index(max(ph_,pd_,pa_))],
        'mu_total':round(ml,3),
        'top_scores':top,'ou25':round(ou25,4),'ou35':round(ou35,4),
        'totals_0_7':{str(k):round(tot.get(k,0),4) for k in range(8)},
        'plat_pick':plat_pick,'plat_pts':plat_pts,'plat_latest':latest,
        'lead_pp':round((max(ph_,pd_,pa_)-sorted([ph_,pd_,pa_])[-2])*100,1)
    })
    out.append(m2)
    print(f"场{m['no']} {m['home'][:5]:<5}-{m['away'][:5]:<5} λ={fit['lh']:.2f}/{fit['la']:.2f} "
          f"1X2={ph_*100:.0f}/{pd_*100:.0f}/{pa_*100:.0f} pick={m2['model_pick']} lead={m2['lead_pp']:.1f} "
          f"比分={top[0][0]}({top[0][1]:.1f}%)/{top[1][0]}/{top[2][0]} 总={ml:.2f} 平台={'/'.join(plat_pts)} argmin={plat_pick}")

json.dump(out,open(os.path.join(BASE,'preds_1215_8games_result.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('SAVED preds_1215_8games_result.json')
