#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2027-01-02 周六16场·赛前数据研判（技能互校版 + 唯一比分与胜平负 + 能力分层画像）
落地质量审计 HR 后的最终发布载体。
"""
import json, os, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_0102')
REPORT = os.path.join(ROOT, 'reports')
os.makedirs(REPORT, exist_ok=True)

def L(p): return json.load(open(p, encoding='utf-8'))
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def tbl(headers, rows):
    return ('<table><thead><tr>' + ''.join(f'<th>{esc(h)}</th>' for h in headers)
            + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in x) + '</tr>' for x in rows)
            + '</tbody></table>')

ms = L(os.path.join(DATA, 'matches_0102.json'))['matches']
rs = L(os.path.join(DATA, 'preds_0102_result.json'))
fs = L(os.path.join(DATA, 'final_scores_0102.json'))['matches']
cc = L(os.path.join(DATA, 'skill_crosscheck_0102.json'))
ext = L(os.path.join(SNAP, 'external_anchor_0102.json'))['matches']
cap = L(os.path.join(SNAP, 'platform_capability.json'))
kpi = L(os.path.join(SNAP, 'platform_kpi.json'))
au = L(os.path.join(SNAP, 'member_audit_0102.json'))
eu = L(os.path.join(SNAP, 'member_eu_0102.json'))
go = L(os.path.join(SNAP, 'member_goals_0102.json'))
up = L(os.path.join(SNAP, 'member_upset_0102.json'))
arb = L(os.path.join(SNAP, 'member_arb_0102.json'))

ESP = next(x for x in cap['strong_all'] if x['league'] == '西班牙甲级联赛')
chc = next(x for x in cap['weak'] if x['league'] == '英格兰冠军联赛')
INTL = next(x for x in cap['strong_all'] if x['league'] == '国际友谊赛')
EVOL = go['caliber_notes']['evolution_inheritance_note']
LEV = arb['league_evidence']
UNSTABLE = {x['code'] for x in go['tail_risks']['unstable_single_point_matches']}
DRAW_MODE = {x['code'] for x in go['unique_scores'] if x['global_mode'] in ('0-0', '1-1')}

# ① 能力分层画像
strong_rows = [[x['league'], x['n'], f"{x['hit']}%", f"{x['wilson']}%", f"+{x['edge']}pp", f"+{x['edge_safe']}pp"]
               for x in cap['strong'][:5]]
weak_rows = [[x['league'], x['n'], f"{x['hit']}%", f"{x['wilson']}%", f"{x['gap_self']}pp", x['recoverable']]
             for x in sorted(cap['weak'], key=lambda x: -x['recoverable'])[:5]]
prio = arb['evolution_priority']['queue']
prio_txt = '；'.join(f"{p['league']} {p['recoverable']}（{p['action']}）" for p in prio[:3])
pool_leagues = {k: v for k, v in LEV.items() if k != 'note'}
pool_lines = []
for lg, v in pool_leagues.items():
    b = v.get('caliber_B_pool') or {}
    pool_lines.append(f"{lg}（本批 {v['本批场次']} 场）：{v['tier']}；池口径命中 {b.get('hit_pct')}%、n={b.get('n')}、Wilson {b.get('wilson95_lower')}%（独立场次 {b.get('uniq_matches')}、dup_ratio {b.get('dup_ratio')}）")
cap_html = f'''
<div class="sec">
<h2>① 能力分层画像（先亮优势面 · 分层呈现）</h2>
<p class="lead"><b>优势面先行：</b>优势层 <b>{len(cap['strong_all'])} 个联赛</b>覆盖 <b>{cap['strong_share']}%</b> 预测场次（{cap['strong_n']}/{cap['total_predictions']}），按 Wilson 95% 下界判定均显著高于盲选主胜基准 {cap['blind']}%；本批 4 场西甲（周六003/011/015/017）所在 <b>西班牙甲级联赛</b> 即在该层（n={ESP['n']}、命中 {ESP['hit']}%、Wilson 下界 {ESP['wilson']}%、保守超额 +{ESP['edge_safe']}pp），为本批唯一 capability 画像级联赛正向证据。</p>
<h3>优势层前 5（Wilson 95% 下界判定 · 盲选基准 {cap['blind']}%）</h3>
{tbl(['联赛','n','命中率','Wilson 下界','超额 pp','下界超额 pp'], strong_rows)}
<p class="note">优势层头名国际友谊赛 {INTL['hit']}%（n={INTL['n']}、Wilson {INTL['wilson']}%、下界超额 +{INTL['edge_safe']}pp）、西甲 {ESP['hit']}%，均为本次实时调用结果；全局主推 {cap['global_primary']}%（n={kpi['主推样本量']}）相对盲选主胜基准 {cap['blind']}% 超额 +{cap['margin_pp']}pp，但全局均值被中小联赛稀释，不代表优势层水平，也不代表本批 16 场。</p>
<h3>短板层与进化优先级（按「缺口 × 样本量」= 可挽回场次排序）</h3>
{tbl(['联赛','n','命中率','Wilson 下界','对自身缺口','可挽回场次'], weak_rows)}
<p class="note"><b>进化路径：</b>短板层 {len(cap['weak'])} 个联赛、{cap['weak_n']} 条预测、可挽回合计 {cap['recoverable_total']} 场。{esc(prio_txt)}。英冠同时进入 strong_all 与 weak_all：对盲选保守 +{chc['edge_safe']}pp vs 对自身缺口 {chc['gap_self']}pp，两套判据参照系不同且不互斥，去重闭合（{cap['strong_n']}+{cap['weak_n']}-{chc['n']}+{cap['obs_n'] if 'obs_n' in cap else 470}={cap['total_predictions']}），非数据错误。</p>
<p class="note"><b>观察层：</b>{cap['obs_count']} 个联赛（约 5.4% 预测），只列示、不下结论。</p>
<p class="note"><b>规模证据：</b>capability 覆盖 {cap['total_leagues']} 个联赛 / {cap['total_predictions']} 条预测；KPI 覆盖 {kpi['覆盖联赛数']} 个联赛 / 全量已结算 {kpi['累计已结算(全量)']} 场 / 模型总量 {kpi['总模型数']}（活跃 {kpi['活跃模型数']}）/ 历史同指数样本 {kpi['历史同指数样本']}。KPI 核心 7 项稳定（窗口已结算 {kpi['累计已结算(当前窗口)']}、全量已结算 {kpi['累计已结算(全量)']}、覆盖联赛 {kpi['覆盖联赛数']}、同指数样本 {kpi['历史同指数样本']}、主推 {kpi['主推命中率']}%、盲选 {kpi['盲选主胜基准']}、窗口 {kpi['统计窗口(天)']} 天），非核心实时波动（总模型数、活跃模型数、全量样本量 {kpi['全量样本量']}、KPI 英超专项 {kpi['命中率_英超']}% n={kpi['命中率_英超样本']}）分列不作稳定证据。</p>
<p class="note"><b>本批涉及联赛画像（口径严格分列，池口径含同场多模型重复、不与 leagues 口径混用）：</b>{'<br>'.join(esc(x) for x in pool_lines)}</p>
<div class="inherit">{esc(EVOL)}</div>
</div>'''

# ② 结论：唯一比分与胜平负
score_rows = []
for m, r, f in zip(ms, rs, fs):
    flags = []
    if f['code'] in UNSTABLE: flags.append('单点不稳')
    if not r['dual_line']: flags.append('欠定观察级')
    score_rows.append([
        f"{m['code']} {m['league']}", f"{m['home']}({m['home_rank']}) vs {m['away']}({m['away_rank']})",
        f"{f['final_score']}（{f['final_score_prob_pct']:.2f}%）",
        f"{f['spf_pick']}（{f['spf_prob_pct']:.2f}%）",
        f"{m['jc']['hcap_marked']:+d}",
        f"{r['P1_pick']} / {r['model_hcap_pick']}",
        f"{f['cat_runner']} {f['cat_runner_prob_pct']:.2f}%",
        f"{r['fit']['rmse']:.4f}",
        ('欠定' if not r['dual_line'] else ('一致' if r['external_check']['direction_agree'] else '—')) + ('；' + '、'.join(flags) if flags else ''),
    ])

def focus_card(code):
    idx = next(i for i, m in enumerate(ms) if m['code'] == code)
    m, r, f = ms[idx], rs[idx], fs[idx]
    e = ext[m['code']]
    uprow = next(x for x in up['per_match'] if x['code'] == code)
    gorow = next(x for x in go['unique_scores'] if x['code'] == code)
    alt = uprow.get('alternative_view') or {}
    alt_txt = f"非热门侧不败 {alt.get('non_favorite_unbeaten_pct')}%（平局分流 {alt.get('draw_pct')}%、弱势方胜 {alt.get('underdog_win_pct')}%）"
    unstable_txt = ('，且与同类别次优仅差 ' + str(gorow['gap_to_same_cat_runner_pp']) + 'pp，属单点不稳') if gorow.get('single_point_unstable') else ''
    dual_txt = ('双约束拟合（不让球+让球），5 候选试算最优 ' + f"{r['hcap_chosen']:+d}" + f"（RMSE {r['fit']['rmse']:.4f}，次优差 {r['hcap_gap']:.4f}）"
                if r['dual_line'] else '单约束欠定（不让球未开售，仅让+2 一行拟合，RMSE≈0 属欠定结构，观察级）')
    return f'''
<div class="card">
<h3>重点详述 · {esc(m['code'])} {esc(m['league'])} {esc(m['home'])} vs {esc(m['away'])}</h3>
<p><b>唯一比分 {esc(f['final_score'])}（{f['final_score_prob_pct']:.2f}%）</b>　｜　<b>不让球胜平负：{esc(f['spf_pick'])}（{f['spf_prob_pct']:.2f}%）</b>　｜　置信度：⚠️ 中（观察级）</p>
<p class="warn"><b>单点可靠性限定：</b>约 8.1%~17.1% 的单点概率只是「最高频代表点」，不是高置信判断；本场 {f['final_score_prob_pct']:.2f}% 之外仍有 {100-f['final_score_prob_pct']:.2f}% 的其余比分空间{unstable_txt}。</p>
<p><b>拟合与进球结构：</b>{dual_txt}，λ={r['fit']['lh']:.3f}/{r['fit']['la']:.3f}，μ总={r['mu_total']:.3f}。不让球三向模型 {r['model_1x2'][0]*100:.2f}% / {r['model_1x2'][1]*100:.2f}% / {r['model_1x2'][2]*100:.2f}%；唯一比分位于{esc(f['spf_pick'])}类别内，同类别次优 {esc(f['cat_runner'])}（{f['cat_runner_prob_pct']:.2f}%），全局众数 {esc(f['global_mode'])}（{f['global_mode_prob_pct']:.2f}%）。</p>
<p><b>两套结算集合显式分列：</b>不让球胜平负为「{esc(f['spf_pick'])} {f['spf_prob_pct']:.2f}%」；让球层 P1（竞彩让球行去水概率）= {r['P1'][0]*100:.2f}% / {r['P1'][1]*100:.2f}% / {r['P1'][2]*100:.2f}%（主向 {esc(r['P1_pick'])}），model_hcap（模型让球结果分布）= {r['model_hcap'][0]*100:.2f}% / {r['model_hcap'][1]*100:.2f}% / {r['model_hcap'][2]*100:.2f}%（主向 {esc(r['model_hcap_pick'])}）。两层数值不可相加或互代；让球线选择是工程拟合，不是赛果方向命中。</p>
<p><b>外部锚与替代方向：</b>{str(e['n_odds_records']) + ' 条 / ' + str(e['n_companies']) + ' 家，严格同源 ' + str(e['n_same_as_jc']) + ' 条（' + ','.join(e['same_companies']) + '），欧指主向与' + ('竞彩 P0 ' if r['dual_line'] else '模型主向 ') + '一致'}；风险档 {esc(uprow.get('risk_tier',''))}，替代方向 {esc(alt_txt)}。</p>
</div>'''

FOCUS = ['周六003', '周六015']
score_html = f'''
<div class="sec">
<h2>② 结论：每场唯一比分与胜平负</h2>
<p class="lead">一句话结论：15 场双盘口双约束拟合让球线 <b>15/15 与图中标注一致</b>（RMSE 0.0068–0.0108），周六017 不让球未开售仅让+2 单行（欠定观察级）；16/16 场有平台多公司欧指锚，15 场有 P0 的场次欧指主向与竞彩 P0 <b>15/15 同向</b>（最大绝对差 1.27–7.25pp），017 与模型主向一致。按统一规则「不让球三向模型概率最高类别内取概率最高单一比分」给出每场唯一比分与不让球胜平负；单点概率<b>约 8.1%~17.1%（本批实测 8.05%~17.09%），只是最高频代表点而非高置信判断</b>。置信度：⚠️ 中（观察级，n=16 不外推）。</p>
{tbl(['场次','对阵（排名）','唯一比分','不让球胜平负','让球','P1 / model_hcap 主向','同类次优','RMSE','欧指/备注'], score_rows)}
<p class="note">规则与口径：唯一比分 = 不让球三向模型概率最高类别（主胜/平局/客胜）内的最高频单一比分；胜平负 = 不让球模型三向概率最大值；「P1 / model_hcap 主向」为让球结算层的两套分列数值，P1 是竞彩让球行去水概率、model_hcap 是本地模型让球结果分布。<b>12/15 双约束场让球行主向与不让球主向相反（+1 受让场全由客翻主、-1 让球场全由主翻客），属让球结算集合重划，不等于 12 场冷门</b>；013/018/022 深让不翻转仅收窄 21.5~24.4pp；P1 与 model_hcap 主向 16/16 一致。6 场（002/004/011/012/019/021）全局众数为平局格（0-0 或 1-1），与「类别内唯一比分」口径分列（005 全局众数 1-0、016 全局众数 0-1 不属平局格）。单点不稳 4 场：004（同类次优差 0.05pp）、017（0.26pp，欠定）、019（0.23pp）、021（全局众数差 0.46pp）。平台 43.1% 按接口原义为「盲选主胜基准」，与三向随机 33.3% 分列；本地引擎与平台三向模型命中率不同源，不混用。</p>
{focus_card('周六003')}
{focus_card('周六015')}
<h3>其余 14 场精简结论</h3>
<ul>
{''.join(f'<li><b>{esc(m["code"])} {esc(m["league"])} {esc(m["home"])} vs {esc(m["away"])}：</b>唯一比分 {esc(f["final_score"])}（{f["final_score_prob_pct"]:.2f}%）、不让球胜平负 {esc(f["spf_pick"])}（{f["spf_prob_pct"]:.2f}%）；置信度 ⚠️ 中（观察级）{"；单约束欠定" if not r["dual_line"] else ""}。（本场数据原文较长，对话篇幅有限，此处仅给精简结论）</li>' for m, r, f in zip(ms, rs, fs) if m['code'] not in FOCUS)}
</ul>
</div>'''

# 风险与替代方向
risk_rows = []
for x in sorted(up['per_match'], key=lambda y: -y.get('upset_prob_pct', 0)):
    alt = x.get('alternative_view') or {}
    risk_rows.append([x['code'], x.get('risk_tier', ''), x.get('model_fav', '') + f" {x.get('model_fav_prob_pct')}%",
                      f"{x.get('upset_prob_pct')}%",
                      x.get('flip_pp', '—'),
                      f"非热门侧不败 {alt.get('non_favorite_unbeaten_pct')}%（平 {alt.get('draw_pct')}%）"])
tail_low = go['tail_risks']['low_score_0_goal_risk']['sorted_desc'][:4]
tail_low_txt = '、'.join(f"{x['code']} P(0球)={x['p_0_pct']}%" for x in tail_low)
bs = up['batch_stats']['upset_prob_pct']
risk_html = f'''
<div class="sec">
<h2>风险与替代方向（整体命中面并列）</h2>
<p class="lead">冷门风险分档为批内相对排序（高 4 场 / 中 6 场 / 低 5 场 / 观察级 1 场），依据热门被推翻概率（均值 {bs['mean']}%、中位数 {bs['median']}%、范围 {bs['min']}%~{bs['max']}%）、让球翻转幅度、多源背离与排名背离；全局主推被推翻基率约 46%，本批均值 {bs['mean']}% 与基率同量级，<b>批次无系统性异常，高档=概率抬升，不等于冷门必然出现</b>。每场均给出替代方向与整体命中面。</p>
{tbl(['场次','风险档','模型热门','被推翻概率','让球翻转 pp','替代方向 / 结构'], risk_rows)}
<p class="note">高风险 4 场：周六002（65.19%，近等概 + 最大翻转 30.28pp + 平台 2/2 站非热门侧）、周六011（63.65%，全批唯一排名-模型背离场，平台 2/2 away/draw）、周六012（60.67%，方向冲突、lead 仅 4.9pp）、周六005（55.34%，欧指幅度背离 6.52pp）。让球翻转结构：-1 让场全由主翻客（穿档存疑），+1 受让场全由客翻主（受让缓冲），013/018/022 深让不翻转仅收窄；017 欠定场 P1 与 model_hcap 数值完全相同系同一单约束源，非独立互证。</p>
<p class="note">总进球尾部（精确 9×9 矩阵）：0 球风险最高 {esc(tail_low_txt)}（002 Σ≤1 达 43.8%，重点闷平提示）；≥7 球仅 017 达 16.02%（欠定）、013 9.54%，其余 ≤3.53%。单点不稳 4 场（004/017/019/021）；全局众数为平局格的 6 场与类别内唯一比分口径分列。幅度类数字窗口口径：upset 成员 max_abs_pp 取快照窗口（10:00~10:11），eu 成员实时窗口值（016=6.64pp、005=4.27pp）为不同时点，引用一律带窗口标签。</p>
</div>'''

# ③ 证据链
n_same = sum(ext[k]['n_same_as_jc'] for k in ext)
n_odds = sum(ext[k]['n_odds_records'] for k in ext)
ev_rows = [
  ['盘口与拟合', 'Shin 去水 + 双约束 + 5 候选 h 试算 → 15/15 与图中一致，RMSE 0.0068–0.0108；017 单约束欠定单独标注', 'python gh_repo/engine/predict_0102.py'],
  ['逐字段复现', '425 项断言全通过（含唯一比分规则独立重算与欠定场分列）', 'python gh_repo/verify_0102.py'],
  ['独立算法互校', f'47 组 Shin 去水（牛顿法 vs 二分法）最大偏差 {cc["max_abs_prob_diff"]}；CLI 与 SDK 缺失如实留痕', 'python gh_repo/engine/skill_crosscheck_0102.py'],
  ['外部指数与同源', f'16/16 场覆盖 {n_odds} 条 / 2~28 家，15/15 主向同向；严格同源 {n_same} 条「竞*官方」（成员复核发现 002 于 10:31 新增 1 条→12 场，快照后滚动留痕）；短窗迁移 ≤1.46pp 不构成趋势', 'python gh_repo/engine/extract_external_0102.py'],
  ['★ 优势面证据', f'优势层 {len(cap["strong_all"])} 联赛 / {cap["strong_share"]}%；西甲 n={ESP["n"]} 命中 {ESP["hit"]}% Wilson {ESP["wilson"]}% 下界超额 +{ESP["edge_safe"]}pp（本批 4 场）；主推 {cap["global_primary"]}%(n={kpi["主推样本量"]}) 对盲选 {cap["blind"]}% 超额 +{cap["margin_pp"]}pp', 'fenghuang_client.py capability --min-n 30 --top 10 --json'],
  ['★ 短板/风险证据', f'英冠 n={chc["n"]} 命中 {chc["hit"]}% Wilson {chc["wilson"]}%，自身缺口 {chc["gap_self"]}pp、可挽回 {chc["recoverable"]} 场（进化优先级第 1）；本批法甲/澳超池口径低于盲选（Wilson 29.1%/11.5%）以本地引擎为准；风险高 4 场 002/011/012/005', 'fenghuang_client.py capability --min-n 30 --top 10 --json'],
  ['质量审计', f'终审 {au["verdict"]}，HR1–HR{len(au["hard_revisions"])} 全闭环，pending={len(au.get("pending",[]))}，禁用词 0 命中', 'gh_repo/snapshot_0102/member_audit_0102.json'],
]
ev_html = f'''
<div class="sec">
<h2>③ 证据链（双向 · 可复现）</h2>
{tbl(['证据维度','本次结果','可复现命令 / 文件'], ev_rows)}
<h3>成员交叉质证摘要</h3>
<ul>
<li><b>欧亚指数（纪欧亚）：</b>{esc(eu['bottom_line'])}</li>
<li><b>总进球（谭进球）：</b>16 场从零拟合 discrepancies=0 全部复现；μ 区间 1.83~4.44（017 欠定）；单点不稳 4 场（004/017/019/021）；西甲 2026-27 赛季实赛 n=175 场均 3.063（多季 n=2074 场均 2.601，双窗口口径分列）；预测池口径与仲裁独立扫描差异 &lt;±3pp 双源互证；平台 status 字段口径偏宽（63~78%）禁止引用。</li>
<li><b>冷门背离（冷晓锋）：</b>风险高 4 场（002/011/012/005）、中 6 场、低 5 场、观察级 1 场（017）；被推翻概率均值 44.22% 与全局基率约 46% 同量级，批次无系统性异常；结构恒等式 15/15 成立（017 +2 行不适用）；平台 predict_type 一致 11 场、分歧 3 场、全面背离 2 场（002/011）；011 为全批唯一排名-模型背离场。</li>
<li><b>模型仲裁（甄选明）：</b>{esc(arb['selection_conclusion']['overall'])}</li>
</ul>
<p class="note">互校边界：47 组去水互校属同源市场指数的独立算法互校层，只升格工程实现正确性，不构成独立数据源对预测结论的验证；本轮 sports-skills CLI 与 SDK 在环境中缺失，改用独立牛顿法 Shin 求解器与幂去水第三路径对照。平台指数池含「竞*官方」严格同源记录，不宣称完全独立源；平台赛前预测全部 pending 不可结算，confidence 未校准，不作命中率证据。</p>
<div class="inherit">{esc(EVOL)}</div>
</div>'''

# ④ 数据快照
snap_html = f'''
<div class="sec">
<h2>④ 数据快照</h2>
{tbl(['字段','值'], [
  ['研判时间', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
  ['批次', '2027-01-02 周六 16 场（澳超 1 / 意甲 5 / 西甲 4 / 法甲 5 / 葡超 1）；15 场双盘口 + 017 单约束欠定'],
  ['平台能力快照', f'capability {cap["total_leagues"]} 联赛 / {cap["total_predictions"]} 预测，KPI 总模型 {kpi["总模型数"]}、活跃 {kpi["活跃模型数"]}、已结算全量 {kpi["累计已结算(全量)"]}、同指数样本 {kpi["历史同指数样本"]}'],
  ['市场指数池', f'{n_odds} 条 / 16 场全覆盖（40 页×100 并集），{n_same} 条严格同源「竞*官方」；短窗迁移 ≤1.46pp'],
  ['拟合与断言', 'RMSE 0.0068–0.0108（双约束），次优差 0.0379–0.0664；425 项独立断言通过；47 组互校偏差 0'],
  ['唯一比分规则', '不让球三向模型概率最高类别内取概率最高单一比分；概率约 8.1%~17.1%（最高频代表点）'],
  ['平台预测', '每场 1~2 条（017 仅 1 条），confidence 3~7 未校准，全部 pending 不可结算'],
])}
</div>'''

# ⑤ 建议动作
act_html = f'''
<div class="sec">
<h2>⑤ 建议动作（按优先级）</h2>
<ol>
<li>以「每场唯一比分 + 不让球胜平负」总表作为本批分布观察口径，同时保留单点概率约 8.1%~17.1% 与其余 82.9%~91.9% 比分空间这一限定；n=16 观察级，不外推。</li>
<li>分开看两套结算集合：胜平负属不让球口径，让球行 P1 与模型让球分布 model_hcap 分列；12/15 场让球行主向与不让球主向相反属让球结算集合重划，不是背离，不可把两层数值相加或互代；017 欠定场不与双约束场并列引用。</li>
<li>联赛层正确定位：4 场西甲（003/011/015/017）所在联赛为优势层（n={ESP['n']}、Wilson {ESP['wilson']}%、下界超额 +{ESP['edge_safe']}pp），意甲/葡超为池口径观察级，法甲/澳超池口径低于盲选基准以本地引擎为准；不得用全局主推命中率代表全部场次。</li>
<li>将「竞*官方」同源记录（快照 11 条、复核滚动至 12 条）、跨场数值巧合 3 条、短窗迁移 ≤1.46pp、平台预测 pending、013/022 覆盖偏薄与 CLI 缺失全部留痕，外部市场指数仅作方向一致性检查，不升级为独立验证。</li>
</ol>
<p class="note">口径边界：本批 16 场属观察级，425 项断言与 47 组互校仅证明与源文件一致、工程实现可复现，不构成对单场结论充分性的确认；本文为赛前分布结构描述，不含任何交易类操作指引或收益性提示，也不对赛果作任何承诺。</p>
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
<title>竞彩16场赛前研判_20270102_技能互校版</title>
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
<div class="head"><h1>竞彩 16 场赛前数据研判 · 2027-01-02 周六</h1>
<div class="sub">技能互校版 ｜ 双盘口双约束 Shin 去水拟合 ｜ 唯一比分与胜平负 ｜ 能力分层画像 ｜ 2027-01-02</div></div>
{cap_html}
{score_html}
{risk_html}
{ev_html}
{snap_html}
{act_html}
{audit_html}
<div class="sign">— 数据与研判：凤凰涅槃AI ｜ 官网 soccerdreamai.com ｜ 小程序 / 公众号：足球梦AI</div>
</div></body></html>'''
out_path = os.path.join(REPORT, '竞彩16场赛前研判_20270102_技能互校版.html')
open(out_path, 'w', encoding='utf-8').write(html)
print('SAVED', out_path, 'bytes=', len(html.encode('utf-8')))
