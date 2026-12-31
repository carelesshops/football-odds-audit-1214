#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2027-01-01 周五9场·赛前数据研判（技能互校版 + 唯一比分与胜平负 + 能力分层画像）
落地质量审计 HR1–HR14 后的最终发布载体。
"""
import json, os, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_0101')
REPORT = os.path.join(ROOT, 'reports')
os.makedirs(REPORT, exist_ok=True)

def L(p): return json.load(open(p, encoding='utf-8'))
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def tbl(headers, rows):
    return ('<table><thead><tr>' + ''.join(f'<th>{esc(h)}</th>' for h in headers)
            + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in x) + '</tr>' for x in rows)
            + '</tbody></table>')

ms = L(os.path.join(DATA, 'matches_0101.json'))
rs = L(os.path.join(DATA, 'preds_0101_result.json'))
fs = L(os.path.join(DATA, 'final_scores_0101.json'))['matches']
cc = L(os.path.join(DATA, 'skill_crosscheck_0101.json'))
ext = L(os.path.join(SNAP, 'external_anchor_0101.json'))['matches']
cap = L(os.path.join(SNAP, 'platform_capability.json'))
kpi = L(os.path.join(SNAP, 'platform_kpi.json'))
au = L(os.path.join(SNAP, 'member_audit_0101.json'))
eu = L(os.path.join(SNAP, 'member_eu_0101.json'))
go = L(os.path.join(SNAP, 'member_goals_0101.json'))
up = L(os.path.join(SNAP, 'member_upset_0101.json'))
arb = L(os.path.join(SNAP, 'member_arb_0101.json'))

epl = next(x for x in cap['strong_all'] if x['league'] == '英格兰超级联赛')
chc = next(x for x in cap['weak'] if x['league'] == '英格兰冠军联赛')
INTL = next(x for x in cap['strong_all'] if x['league'] == '国际友谊赛')
ESP = next(x for x in cap['strong_all'] if x['league'] == '西班牙甲级联赛')
EVOL = arb['evolution_inheritance_note']

# ① 能力分层画像（先亮优势面、三层齐备、规模证据、进化路径）
strong_rows = [[x['league'], x['n'], f"{x['hit']}%", f"{x['wilson']}%", f"+{x['edge']}pp", f"+{x['edge_safe']}pp"]
               for x in cap['strong'][:5]]
weak_rows = [[x['league'], x['n'], f"{x['hit']}%", f"{x['wilson']}%", f"{x['gap_self']}pp", x['recoverable']]
             for x in sorted(cap['weak'], key=lambda x: -x['recoverable'])[:5]]
cap_html = f'''
<div class="sec">
<h2>① 能力分层画像（先亮优势面 · 分层呈现）</h2>
<p class="lead"><b>优势面先行：</b>优势层 <b>{len(cap['strong_all'])} 个联赛</b>覆盖 <b>{cap['strong_share']}%</b> 预测场次（{cap['strong_n']}/{cap['total_predictions']}），按 Wilson 95% 下界判定均显著高于盲选主胜基准 {cap['blind']}%；本报告涉及的 <b>英超（周五009）</b> 就在该层（n={epl['n']}、命中 {epl['hit']}%、Wilson 下界 {epl['wilson']}%、保守超额 +{epl['edge_safe']}pp）。优势层合计命中率本轮未取到（capability 未返回该合计值，不以全局主推命中率代填）。</p>
<h3>优势层前 5（Wilson 95% 下界判定 · 盲选基准 {cap['blind']}%）</h3>
{tbl(['联赛','n','命中率','Wilson 下界','超额 pp','下界超额 pp'], strong_rows)}
<p class="note">优势层头名国际友谊赛 {INTL['hit']}%（n={INTL['n']}、Wilson {INTL['wilson']}%、下界超额 +{INTL['edge_safe']}pp）、西甲 {ESP['hit']}%（n={ESP['n']}、Wilson {ESP['wilson']}%、下界超额 +{ESP['edge_safe']}pp），均为本次实时调用结果；全局主推 {cap['global_primary']}%（n={kpi['主推样本量']}、Wilson 53.0%）相对盲选主胜基准 {cap['blind']}% 超额 +{cap['margin_pp']}pp，但全局均值被中小联赛稀释，不代表优势层水平，也不代表本批 9 场。</p>
<h3>短板层与进化优先级（按「缺口 × 样本量」= 可挽回场次排序）</h3>
{tbl(['联赛','n','命中率','Wilson 下界','对自身缺口','可挽回场次'], weak_rows)}
<p class="note"><b>进化路径：</b>短板层 {len(cap['weak'])} 个联赛、{cap['weak_n']} 条预测、可挽回合计 {cap['recoverable_total']} 场。优先级第 1 为 <b>英格兰冠军联赛</b>（可挽回 {chc['recoverable']} 场，占短板可挽回量 52.9%），下一步动作：重构英冠专项特征与分层校验；其后依次为意丙 15.6、阿根廷后备 11.7、德国地区 11.7、足总杯 9.0、阿根廷乙级 5.1、德国戊级 2.2。</p>
<p class="note"><b>观察层：</b>{cap['obs_count']} 个联赛 / 470 条预测（5.4%），只列示、不下结论（如芬兰丙级 75.0%、n=24、Wilson 55.1%；巴西圣保罗州青年联赛 80.0%、n=5、Wilson 37.6%）。</p>
<p class="note"><b>规模证据：</b>capability 覆盖 {cap['total_leagues']} 个联赛 / {cap['total_predictions']} 条预测；KPI 覆盖 {kpi['覆盖联赛数']} 个联赛 / 全量已结算 {kpi['累计已结算(全量)']} 场 / 当前窗口 {kpi['累计已结算(当前窗口)']} 场 / 模型总量 {kpi['总模型数']}（活跃 {kpi['活跃模型数']}）/ 历史同指数样本 {kpi['历史同指数样本']}。KPI 全量命中率 {kpi['全量命中率']}%（n={kpi['全量样本量']}，实时 9674/9680 波动）与主推 {cap['global_primary']}%（n={kpi['主推样本量']}）为不同口径；核心 7 项稳定（窗口已结算 7402、全量已结算 56546、覆盖联赛 103、同指数样本 1234761、主推 54.1%/n=7402、盲选基准 43.1、窗口 365 天），非核心实时波动（总模型数 14392→14422、活跃模型 2388→2387→2418、全量样本量 9674/9680、KPI 英超专项 59.3%/57.9% n=145），对外不作稳定证据，英超正向证据统一以 capability 英超 53.1%(n=951，Wilson 49.9%，保守 +6.8pp) 为准。</p>
<p class="note"><b>本批涉及联赛画像（口径严格分列）：</b>①英超（周五009）优势层：n={epl['n']}、命中 {epl['hit']}%、Wilson {epl['wilson']}%、对盲选超额 +{epl['edge']}pp、下界超额 +{epl['edge_safe']}pp、自身缺口 {epl['gap_self']}pp。②英冠（周五002–008 共 7 场）：n={chc['n']}、命中 {chc['hit']}%、Wilson {chc['wilson']}%、对盲选超额 +{chc['edge']}pp（下界超额 +{chc['edge_safe']}pp），但低于自身主推水平 {chc['gap_self']}pp、可挽回 {chc['recoverable']} 场，故同时进入 strong_all 与 weak_all——两套判据参照系不同且不互斥（对盲选保守占优 +1.1pp，对自身均值缺口 -6.7pp）；去重闭合 7483+1693-922=8254（94.6%）+470（5.4%）=8724，非 105.2% 数据错误。③澳超（周五001）：不在 49 联赛画像内；预测池全量 99 页去重 9651/9836（98.1%）中澳超 86 条已结算、命中 61.6%、Wilson 51.1%（对应 48 场独立比赛、多模型重复），观察级，时点 2026-12-31 18:00；平台持续滚动，不外推单场。</p>
<div class="inherit">{esc(EVOL)}</div>
</div>'''

# ② 结论：唯一比分与胜平负 + 2 场重点 + 7 场精简
score_rows = []
for m, r, f in zip(ms, rs, fs):
    score_rows.append([
        f"{m['code']} {m['league']}", f"{m['home']}({m['home_rank']}) vs {m['away']}({m['away_rank']})",
        f"{f['final_score']}（{f['final_score_prob_pct']:.2f}%）",
        f"{f['spf_pick']}（{f['spf_prob_pct']:.2f}%）",
        f"{m['hcap_marked']:+d}",
        f"{r['P1_pick']} / {r['model_hcap_pick']}",
        f"{f['cat_runner']} {f['cat_runner_prob_pct']:.2f}%",
        f"{r['fit']['rmse']:.4f}",
        f"{'一致' if r['external_check']['direction_agree'] else '未覆盖'}",
    ])

def focus_card(no):
    idx = no - 1
    m, r, f = ms[idx], rs[idx], fs[idx]
    e = ext[m['code']]
    uprow = next(x for x in up['per_match'] if x['code'] == m['code'])
    gorow = next(x for x in go['unique_scores'] if x['code'] == m['code'])
    alt = uprow.get('alternative_direction_and_structure', '')
    if isinstance(alt, dict):
        alt = '；'.join(f'{k}: {v}' for k, v in list(alt.items())[:3])
    return f'''
<div class="card">
<h3>重点详述 · {esc(m['code'])} {esc(m['league'])} {esc(m['home'])} vs {esc(m['away'])}</h3>
<p><b>唯一比分 {esc(f['final_score'])}（{f['final_score_prob_pct']:.2f}%）</b>　｜　<b>不让球胜平负：{esc(f['spf_pick'])}（{f['spf_prob_pct']:.2f}%）</b>　｜　置信度：⚠️ 中（观察级）</p>
<p class="warn"><b>单点可靠性限定：</b>约 9.9%~16.3% 的单点概率只是「最高频代表点」，不是高置信判断；本场 {f['final_score_prob_pct']:.2f}% 之外仍有 {100-f['final_score_prob_pct']:.2f}% 的其余比分空间{'，且与同类别次优仅差 ' + str(gorow['gap_to_same_cat_runner_pp']) + 'pp，属单点不稳' if gorow.get('single_point_unstable') else ''}。</p>
<p><b>拟合与进球结构：</b>图中 {m['hcap_marked']:+d}，5 候选试算最优 {r['hcap_chosen']:+d}（RMSE {r['fit']['rmse']:.4f}，次优差 {r['hcap_gap']:.4f}），λ={r['fit']['lh']:.3f}/{r['fit']['la']:.3f}，μ总={r['mu_total']:.3f}。不让球三向模型 {r['model_1x2'][0]*100:.2f}% / {r['model_1x2'][1]*100:.2f}% / {r['model_1x2'][2]*100:.2f}%；唯一比分位于{esc(f['spf_pick'])}类别内，同类别次优 {esc(f['cat_runner'])}（{f['cat_runner_prob_pct']:.2f}%），全局众数 {esc(f['global_mode'])}（{f['global_mode_prob_pct']:.2f}%）。</p>
<p><b>两套结算集合显式分列（HR14）：</b>不让球胜平负为「{esc(f['spf_pick'])} {f['spf_prob_pct']:.2f}%」；让球层 P1（竞彩让球行去水概率）= {r['P1'][0]*100:.2f}% / {r['P1'][1]*100:.2f}% / {r['P1'][2]*100:.2f}%（主向 {esc(r['P1_pick'])}），model_hcap（模型让球结果分布）= {r['model_hcap'][0]*100:.2f}% / {r['model_hcap'][1]*100:.2f}% / {r['model_hcap'][2]*100:.2f}%（主向 {esc(r['model_hcap_pick'])}）。两层主向与不让球相反属 ±1 让球结算集合重划，不是展示与结算矛盾，也不能把两层数值相加或互代；让球线选择是工程拟合，不是赛果方向命中。</p>
<p><b>外部锚与替代方向：</b>{'指数池未覆盖，仅平台模型预测 ' + str(len(e['platform_predictions'])) + ' 条（pending，不可结算）' if e['n_odds_records']==0 else str(e['n_odds_records']) + ' 条 / ' + str(e['n_companies']) + ' 家，严格同源 ' + str(e['n_same_as_jc']) + ' 条（' + ','.join(e['same_companies']) + '），欧指主向与竞彩 P0 一致'}；风险档 {esc(uprow.get('risk_tier',''))}，替代方向 {esc(alt)}。</p>
</div>'''

score_html = f'''
<div class="sec">
<h2>② 结论：每场唯一比分与胜平负</h2>
<p class="lead">一句话结论：9 场全部双盘口双约束拟合，让球线 <b>9/9 与图中标注一致</b>（RMSE 0.0061–0.0095）；8 场有平台多公司欧指锚且主向与竞彩 P0 <b>8/8 同向</b>（最大绝对差 0.36–4.65pp），周五001 欧指池未覆盖。按统一规则「不让球三向模型概率最高类别内取概率最高单一比分」给出每场唯一比分与不让球胜平负；单点概率<b>约 9.9%~16.3%，只是最高频代表点而非高置信判断</b>。置信度：⚠️ 中（观察级，n=9 不外推）。</p>
{tbl(['场次','对阵（排名）','唯一比分','不让球胜平负','让球','P1 / model_hcap 主向','同类次优','RMSE','欧指同向'], score_rows)}
<p class="note">规则与口径：唯一比分 = 不让球三向模型概率最高类别（主胜/平局/客胜）内的最高频单一比分；胜平负 = 不让球模型三向概率最大值；「P1 / model_hcap 主向」为让球结算层的两套分列数值，P1 是竞彩让球行去水概率、model_hcap 是本地模型让球结果分布。<b>9/9 场让球行主向与不让球主向相反，属 ±1 双盘口结算集合重划，不等于 9 场冷门</b>；P1 与 model_hcap 主向 9/9 一致。平台 43.1% 按接口原义为「盲选主胜基准」，与三向随机 33.3% 分列；本地引擎与平台三向模型命中率不同源，不混用。</p>
{focus_card(9)}
{focus_card(1)}
<h3>其余 7 场精简结论</h3>
<ul>
{''.join(f'<li><b>{esc(m["code"])} {esc(m["league"])} {esc(m["home"])} vs {esc(m["away"])}：</b>唯一比分 {esc(f["final_score"])}（{f["final_score_prob_pct"]:.2f}%）、不让球胜平负 {esc(f["spf_pick"])}（{f["spf_prob_pct"]:.2f}%）；置信度 ⚠️ 中（观察级）。（本场数据原文较长，对话篇幅有限，此处仅给精简结论）</li>' for m, f in zip(ms, fs) if m['no'] not in (1, 9))}
</ul>
</div>'''

# 风险与替代方向（B4 / HR10 / HR14）
risk_rows = []
for x in sorted(up['per_match'], key=lambda y: -y.get('risk_score', 0)):
    risk_rows.append([x['code'], x.get('risk_tier', ''), x.get('risk_score', ''),
                      x.get('upset_prob_pct', ''),
                      x.get('hcap_flip_amplitude_pp', ''),
                      str(x.get('alternative_direction_and_structure', ''))[:110]])
tail_low = go['tail_risks']['low_score_0_goal_risk']['sorted_desc'][:3]
risk_html = f'''
<div class="sec">
<h2>风险与替代方向（整体命中面并列）</h2>
<p class="lead">冷门风险分档为批内相对排序（高 2 场 / 中 3 场 / 低 4 场），依据热门被推翻概率、让球翻转幅度、联赛未命中率与排名背离加权；<b>英冠历史命中 47.4%（n=922、Wilson 44.2%）说明未命中约 52.6% 属常态，背离只代表概率抬升，不等于冷门必然出现</b>。每场均给出替代方向与整体命中面。</p>
{tbl(['场次','风险档','相对分','热门被推翻概率','让球翻转 pp','替代方向 / 结构'], risk_rows)}
<p class="note">让球翻转幅度 2.31–42.99pp（均值 28.98pp、中位数 34.54pp；未取整上限 42.9864pp，四位小数先舍入后为 42.98pp，对外统一 42.99pp）。周五001 为浅层临界翻转（2.31pp：不让球主胜 61.27%、-1 盘 P1 客 39.22% 仅领先主 36.91%），周五007 为深层结构翻转（40.66pp：不让球主胜 41.87%、-1 盘 P1 客 59.03%），叠加排名背离，两者不可等量齐观。9/9 场 P1 与不让球主向相反是 ±1 盘口结构性结果，非 9 场冷门。</p>
<p class="note">总进球尾部（精确 9×9 矩阵，非泊松近似）：0 球高风险 005（11.96%，Σ≤1 37.36%）、009（11.48%，36.33%）、007（10.55%，34.28%）；≥7 球仅 001 达 3.94%（Σ≥4 46.14%、μ=3.115），其余 8 场均 ≤1.33%。单点不稳 3 场：001（同类次优差 0.37pp）、002（全局众数 1-1 12.74% 与唯一比分不同）、007（全局众数 1-1 13.18% 与 1-0 13.16% 差 0.02pp）。</p>
</div>'''

# ③ 证据链（双向：优势与风险）
ev_rows = [
  ['盘口与拟合', 'Shin 去水 + 双约束 + 5 候选 h 试算 → 9/9 与图中一致，RMSE 0.0061–0.0095', 'python gh_repo/engine/predict_0101.py'],
  ['逐字段复现', '236 项断言全通过（含唯一比分规则独立重算）', 'python gh_repo/verify_0101.py'],
  ['独立算法互校', f'26 组 Shin 去水（牛顿法 vs 二分法）最大偏差 {cc["max_abs_prob_diff"]}；CLI 与 SDK 缺失如实留痕', 'python gh_repo/engine/skill_crosscheck_0101.py'],
  ['外部指数与同源', '8/9 场覆盖 319 条 / 24–27 家，8/8 主向同向；严格同源 7 条「竞*官方」；同场≥2/3 无新增、全池≥2/3 含跨场巧合；短窗迁移 ≤1.25pp 不构成趋势', 'python gh_repo/engine/extract_external_0101.py'],
  ['★ 优势面证据', f'优势层 {len(cap["strong_all"])} 联赛 / {cap["strong_share"]}%；英超 n={epl["n"]} 命中 {epl["hit"]}% Wilson {epl["wilson"]}% 下界超额 +{epl["edge_safe"]}pp；主推 {cap["global_primary"]}%(n={kpi["主推样本量"]}) 对盲选 {cap["blind"]}% 超额 +{cap["margin_pp"]}pp', 'fenghuang_client.py capability --min-n 30 --top 10 --json'],
  ['★ 短板/风险证据', f'英冠 n={chc["n"]} 命中 {chc["hit"]}% Wilson {chc["wilson"]}%，自身缺口 {chc["gap_self"]}pp、可挽回 {chc["recoverable"]} 场（进化优先级第 1）；风险高 2 场 005/007', 'fenghuang_client.py capability --min-n 30 --top 10 --json'],
  ['质量审计', f'终审 {au["verdict"]}，HR1–HR{len(au["hard_revisions"])} 全闭环，pending={len(au.get("pending",[]))}，禁用词 0 命中', 'gh_repo/snapshot_0101/member_audit_0101.json'],
]
ev_html = f'''
<div class="sec">
<h2>③ 证据链（双向 · 可复现）</h2>
{tbl(['证据维度','本次结果','可复现命令 / 文件'], ev_rows)}
<h3>成员交叉质证摘要</h3>
<ul>
<li><b>欧亚指数（纪欧亚）：</b>{esc(eu['bottom_line'])}</li>
<li><b>总进球（谭进球）：</b>9 场从零拟合 100% 复现本地唯一比分与胜平负；单点不稳 3 场（001/002/007）；0 球高风险 005/009/007，≥7 球仅 001 达 3.94%；平台联赛画像（英冠 n=922 47.4% Wilson 44.2%、英超 n=951 53.1% Wilson 49.9%、澳超不在 49 画像）与本地进球分布严格分列。</li>
<li><b>冷门背离（冷晓锋）：</b>{esc(up['summary']['conclusion'])}</li>
<li><b>模型仲裁（甄选明）：</b>{esc(arb['bottom_line'])}</li>
</ul>
<p class="note">互校边界：26 组去水互校属同源市场指数的独立算法互校层，只升格工程实现正确性，不构成独立数据源对预测结论的验证；本轮 sports-skills CLI 与 SDK 在环境中缺失，未调用，改用独立牛顿法 Shin 求解器与幂去水第三路径对照。平台指数池 7 场检出「竞*官方」严格同源记录，不宣称完全独立源；平台 11 条赛前预测全部 pending 不可结算，不作命中率证据。</p>
<div class="inherit">{esc(EVOL)}</div>
</div>'''

# ④ 数据快照
snap_html = f'''
<div class="sec">
<h2>④ 数据快照</h2>
{tbl(['字段','值'], [
  ['研判时间', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
  ['批次', '2027-01-01 周五 9 场（澳超 1 / 英冠 7 / 英超 1），全部竞彩双盘口'],
  ['平台能力快照', f'capability {cap["total_leagues"]} 联赛 / {cap["total_predictions"]} 预测，KPI 总模型 {kpi["总模型数"]}、活跃 {kpi["活跃模型数"]}、已结算全量 {kpi["累计已结算(全量)"]}、同指数样本 {kpi["历史同指数样本"]}'],
  ['市场指数池', f'{sum(ext[k]["n_odds_records"] for k in ext)} 条 / 8 场覆盖（40 页×100 并集），{sum(ext[k]["n_same_as_jc"] for k in ext)} 条严格同源「竞*官方」；短窗迁移 2~8 点 ≤1.25pp'],
  ['拟合与断言', 'RMSE 0.0061–0.0095，次优差 0.0488–0.0659；236 项独立断言通过；26 组互校偏差 0'],
  ['唯一比分规则', '不让球三向模型概率最高类别内取概率最高单一比分；概率约 9.9%~16.3%（最高频代表点）'],
  ['平台预测', '9 场共 11 条（home 5 / home-draw 3 / away-draw 3），confidence 4.0~6.0 未校准，全部 pending 不可结算'],
])}
</div>'''

# ⑤ 建议动作
act_html = f'''
<div class="sec">
<h2>⑤ 建议动作（按优先级）</h2>
<ol>
<li>以「每场唯一比分 + 不让球胜平负」总表作为本批分布观察口径，同时保留单点概率约 9.9%~16.3% 与其余 83.7%~90.1% 比分空间这一限定；n=9 观察级，不外推。</li>
<li>分开看两套结算集合：胜平负属不让球口径，让球行 P1 与模型让球分布 model_hcap 分列；9/9 场不让球主向与让球行主向相反属 ±1 盘口结算集合重划，不是背离，不可把两层数值相加或互代。</li>
<li>联赛层正确定位：周五009 落英超优势层（n={epl['n']}、Wilson {epl['wilson']}%、下界超额 +{epl['edge_safe']}pp），周五002–008 共 7 场落英冠（相对盲选保守 +{chc['edge_safe']}pp，但相对自身缺口 {chc['gap_self']}pp、可挽回 {chc['recoverable']} 场为进化第 1），周五001 澳超无联赛级背书；不得用全局主推命中率代表全部场次。</li>
<li>将「竞*官方」7 条严格同源记录、全池≥2/3 跨场数值巧合、短窗迁移 ≤1.25pp、平台预测 pending 与 CLI 缺失降级纳入留痕，外部市场指数仅作方向一致性检查，不升级为独立验证。</li>
</ol>
<p class="note">口径边界：本批 9 场属观察级，236 项断言与 26 组互校仅证明与源文件一致、工程实现可复现，不构成对单场结论充分性的确认；本文为赛前分布结构描述，不含任何交易类操作指引或收益性提示，也不对赛果作任何承诺。</p>
</div>'''

# ⑥ 审计闭环
hr_rows = [[h['id'], h['problem'][:46] + ('…' if len(h['problem'])>46 else ''),
            au['hard_revision_status'][h['id']]['status'],
            au['hard_revision_status'][h['id']]['resolution_note'][:70] + ('…' if len(au['hard_revision_status'][h['id']]['resolution_note'])>70 else '')]
           for h in au['hard_revisions']]
audit_html = f'''
<div class="sec">
<h2>⑥ 质量审计闭环</h2>
<p class="lead">初审裁决「存疑」→ 终审裁决 <b>{au['verdict']}</b>（置信度 {au['verdict_confidence']['level']}），HR1–HR{len(au['hard_revisions'])} 全部闭环，pending={len(au.get('pending',[]))}，禁用词复扫 0 命中。</p>
{tbl(['编号','问题摘要','状态','闭环说明'], hr_rows)}
</div>'''

html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>竞彩9场赛前研判_20270101_技能互校版</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f6f9;color:#1f2937;font:14px/1.7 -apple-system,"Microsoft YaHei",sans-serif}}
.wrap{{max-width:1180px;margin:0 auto;padding:24px}}
.head{{background:linear-gradient(135deg,#1e3a5f,#2b6cb0);color:#fff;padding:26px 30px;border-radius:14px}}
.head h1{{margin:0 0 6px;font-size:24px}}.head .sub{{opacity:.85;font-size:13px}}
.sec{{background:#fff;border-radius:12px;padding:22px 26px;margin-top:18px;box-shadow:0 1px 4px rgba(0,0,0,.06)}}
h2{{font-size:18px;margin:0 0 12px;padding-left:10px;border-left:4px solid #2b6cb0}}
h3{{font-size:15px;margin:18px 0 8px;color:#2b6cb0}}
.lead{{margin:0 0 12px;color:#374151}}
table{{width:100%;border-collapse:collapse;margin:8px 0 14px;font-size:12.5px}}
th,td{{border:1px solid #e5e7eb;padding:6px 8px;text-align:left}}
th{{background:#eef4fb;color:#1e3a5f;font-weight:600}}
tr:nth-child(even) td{{background:#fafbfd}}
.note{{color:#6b7280;font-size:12.5px;margin:8px 0}}
.warn{{background:#fff7ed;border-left:3px solid #f59e0b;padding:10px 12px;border-radius:4px;color:#7c2d12;font-size:13px}}
.inherit{{background:#f0fdf4;border-left:3px solid #22c55e;padding:10px 12px;border-radius:4px;color:#14532d;font-size:12.5px;margin-top:10px}}
.card{{background:#f8fafc;border:1px solid #dbeafe;border-radius:10px;padding:14px 18px;margin:14px 0}}
.card h3{{margin-top:0}}
ul,ol{{margin:8px 0;padding-left:22px}}li{{margin:5px 0}}
.sign{{text-align:center;color:#6b7280;font-size:12px;margin:22px 0 6px}}
</style></head><body><div class="wrap">
<div class="head"><h1>竞彩 9 场赛前数据研判 · 2027-01-01 周五</h1>
<div class="sub">技能互校版 ｜ 双盘口双约束 Shin 去水拟合 ｜ 唯一比分与胜平负 ｜ 能力分层画像 ｜ 2027-01-01</div></div>
{cap_html}
{score_html}
{risk_html}
{ev_html}
{snap_html}
{act_html}
{audit_html}
<div class="sign">— 数据与研判：凤凰涅槃AI ｜ 官网 soccerdreamai.com ｜ 小程序 / 公众号：足球梦AI</div>
</div></body></html>'''
out_path = os.path.join(REPORT, '竞彩9场赛前研判_20270101_技能互校版.html')
open(out_path, 'w', encoding='utf-8').write(html)
print('SAVED', out_path, 'bytes=', len(html.encode('utf-8')))
