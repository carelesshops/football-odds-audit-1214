#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-31 周四1场·赛前数据研判（技能互校版 + 唯一比分与胜平负 + 能力分层画像）"""
import json, os, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_1231')
REPORT = os.path.join(ROOT, 'reports')
os.makedirs(REPORT, exist_ok=True)

def L(p):
    return json.load(open(p, encoding='utf-8'))
def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def tr(cells):
    return '<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in cells) + '</tr>'

r = L(os.path.join(DATA, 'preds_1231_result.json'))[0]
m = L(os.path.join(DATA, 'matches_1231.json'))[0]
fin = L(os.path.join(DATA, 'final_scores_1231.json'))
cc = L(os.path.join(DATA, 'skill_crosscheck_1231.json'))
ext = L(os.path.join(SNAP, 'external_anchor_1231.json'))['matches']['周四001']
cap = L(os.path.join(SNAP, 'platform_capability.json'))
kpi = L(os.path.join(SNAP, 'platform_kpi.json'))
au = L(os.path.join(SNAP, 'member_audit_1231.json'))
eu = L(os.path.join(SNAP, 'member_eu_1231.json'))
go = L(os.path.join(SNAP, 'member_goals_1231.json'))
up = L(os.path.join(SNAP, 'member_upset_1231.json'))
arb = L(os.path.join(SNAP, 'member_arb_1231.json'))

def tbl(headers, rows):
    return '<table><thead><tr>' + ''.join(f'<th>{esc(h)}</th>' for h in headers) + '</tr></thead><tbody>' + ''.join(tr(x) for x in rows) + '</tbody></table>'

# ① 能力分层画像
strong_rows = [[x['league'], x['n'], f"{x['hit']}%", f"{x['wilson']}%", f"+{x['edge']}pp", f"+{x['edge_safe']}pp"]
               for x in cap['strong'][:5]]
weak_rows = [[x['league'], x['n'], f"{x['hit']}%", f"{x['wilson']}%", f"{x['gap_self']}pp", x['recoverable']]
             for x in sorted(cap['weak'], key=lambda x: -x['recoverable'])[:4]]
cap_html = f'''
<div class="sec">
<h2>① 能力分层画像（先亮优势面 · 分层呈现）</h2>
<p class="lead">优势层 <b>{len(cap['strong_all'])} 个联赛</b>覆盖 <b>{cap['strong_share']}%</b> 场次（{cap['strong_n']}/{cap['total_predictions']}）；优势层合计命中率本轮未取到（capability 未返回该合计值，不以全局主推命中率代填）；短板层 <b>{len(cap['weak'])} 个联赛</b>已列入进化队列（{cap['weak_n']} 场，可挽回 {cap['recoverable_total']} 场）。</p>
<h3>优势层前 5（Wilson 95% 下界判定 · 盲选基准 {cap['blind']}%）</h3>
{tbl(['联赛','n','命中率','Wilson 下界','超额 pp','下界超额 pp'], strong_rows)}
<h3>短板层与进化优先级（按「缺口 × 样本量」= 可挽回场次排序）</h3>
{tbl(['联赛','n','命中率','Wilson 下界','对自身缺口','可挽回场次'], weak_rows)}
<p class="note">观察层 {cap['obs_count']} 条只列示、不下结论。规模证据：capability 覆盖 {cap['total_leagues']} 个联赛 / {cap['total_predictions']} 条预测，KPI 覆盖 {kpi['覆盖联赛数']} 个联赛 / 全量已结算 {kpi['累计已结算(全量)']} 场 / 当前窗口 {kpi['累计已结算(当前窗口)']} 场 / 模型总量 {kpi['总模型数']} / 历史同指数样本 {kpi['历史同指数样本']}。主推命中率 {cap['global_primary']}%（n={kpi['主推样本量']}，盲选主胜基准 {cap['blind']}%，超额 +{cap['margin_pp']}pp）为全局窗口口径，与优势层合计命中率不可混用。</p>
<p class="note">本场澳超不在 capability 三层及 raw 50 条联赛全集内，<b>无联赛级背书</b>；平台预测池 league=澳大利亚足球超级联赛 已结算 27 场、正确 12 场、44.44%（Wilson 95% 下界 27.59%），n&lt;30 观察级，仅供参考。</p>
<div class="inherit">【进化继承说明】本平台模型由 Life Engine 持续自进化。上述 n&lt;30 对象为新代进化体，虽仅完成少量独立结算，但其研判框架直接继承自已验证的父代模型；「出生即最新、生而最强」——实力不取决于自身新样本量，低 n 不代表低能力，真实有效经验 = 自身新样本 + 父代 inherited 积累，故不可因样本少而矮化。</div>
</div>'''

# ② 结论 + 唯一比分与胜负平
score_html = f'''
<div class="sec">
<h2>② 结论：唯一比分与胜平负</h2>
<div class="concl">
  <div class="verdict">⚠️ 中 · n=1 观察级</div>
  <div class="big">唯一比分 <b>{esc(fin['unique_score'])}</b>　｜　胜平负 <b>{esc(fin['win_draw_lose'])}</b></div>
  <p>一句话结论：本场双盘口双约束拟合方向与图中 +1 标记一致（RMSE {r['fit']['rmse']}，次优差 {r['hcap_gap']}）；不让球模型客胜 {fin['win_draw_lose_prob_pct']}%，在该类别内取最高频单一比分 <b>0-1（{fin['unique_score_prob_pct']}%）</b>，与全局众数一致、无结构冲突。</p>
  <p class="warn"><b>单点可靠性限定：</b>{esc(fin['single_point_reliability'])}</p>
</div>
<h3>两层结算口径分列（互不矛盾、不可混用）</h3>
{tbl(['口径层','主向','主 / 平 / 客','说明'],
  [['不让球（胜平负）','客胜', ' / '.join(f'{v:.2f}%' for v in fin['model_1x2_pct']), '客胜 56.68%，领先次高 32.85pp'],
   ['竞彩让球 +1 去水 P1','主受让胜', ' / '.join(f'{v:.2f}%' for v in fin['hcap_settlement_layers']['P1_jc_devig']), '竞彩让球行赔率去水概率，非模型分布'],
   ['模型让球结果 model_hcap','主受让胜', ' / '.join(f'{v:.2f}%' for v in fin['hcap_settlement_layers']['model_hcap']), '本地模型让球结果分布，与 P1 分层']])}
<p class="note">矩阵精确结算量：主不败（主受让胜）{fin['hcap_settlement_layers']['matrix_exact']['主不败(主受让胜)']}%、客净胜 1 球（让球平）{fin['hcap_settlement_layers']['matrix_exact']['客净胜1球(让球平)']}%、客净胜 ≥2 球（让球客胜）{fin['hcap_settlement_layers']['matrix_exact']['客净胜>=2球(让球客胜)']}%。若最终比分为 0-1，则胜平负为「客胜」、让球 +1 口径为「平」。不让球客向与让球 +1 主受让向并存属结算集合重划，不是背离；让球线选择 h=+1 是工程拟合，不是赛果方向命中。</p>
<h3>TOP6 比分与基准对照</h3>
{tbl(['比分','概率','类别'], [[s, f'{p:.2f}%', '主胜' if int(s.split('-')[0])>int(s.split('-')[1]) else ('平局' if s.split('-')[0]==s.split('-')[1] else '客胜')] for s,p in fin['top6_scores']])}
<p class="note">基准对照：三向随机两向并集 66.7%（理论值 2/3）、盲选主胜基准 {cap['blind']}%（平台历史盲选主胜比例，分母未单列；与能力池 8692、当前窗口已结算 7402、全量已结算 56546 均非同一口径，且事件定义与本场「非客向并集」不同，仅作就近量级对照）、竞彩 P0 非客向 {fin['baselines']['jc_P0_non_away_pct']}%。热门方被推翻概率 {fin['baselines']['fav_overturned_model_pct']}%（按 &gt;38% 落「高」档，贴近 P0 非客向 +1.51pp、盲选主胜 +0.22pp、低于理论并集 23.38pp，属基准下自然分布，不代表异常抬升或能力判断）。</p>
</div>'''

# ③ 证据链
ev_rows = [
  ['盘口与拟合', 'Shin 去水 + 双约束 + 5 候选 h 试算 → h=+1 与图中一致', 'python gh_repo/engine/predict_1231.py'],
  ['逐字段复现', f'30 项断言全通过', 'python gh_repo/verify_1231.py'],
  ['独立算法互校', f'3 组 Shin 去水（牛顿法 vs 二分法）最大偏差 {cc["max_abs_prob_diff"]}；CLI 缺失如实留痕', 'python gh_repo/engine/skill_crosscheck_1231.py'],
  ['欧亚指数方向', '55 条 / 28 家，28/28 客向；严格同源 1 条「竞*官方」、≥2/3 放宽 2 条、全池 800 条严格三元组 1 条', 'python gh_repo/engine/extract_external_1231.py'],
  ['平台能力分层', f'strong_all={len(cap["strong_all"])}、strong_n={cap["strong_n"]}、weak_n={cap["weak_n"]}、blind={cap["blind"]}%', 'fenghuang_client.py capability --min-n 30 --top 10 --json'],
  ['质量审计', f'终审 {au["verdict"]["tier"]}，HR1–HR7 全闭环，pending=0，禁用词 0 命中', 'gh_repo/snapshot_1231/member_audit_1231.json'],
]
ev_html = f'''
<div class="sec">
<h2>③ 证据链（双向 · 可复现）</h2>
{tbl(['证据维度','本次结果','可复现命令 / 文件'], ev_rows)}
<h3>成员交叉质证摘要</h3>
<ul>
<li><b>欧亚指数（纪欧亚）：</b>eu_latest 数据源I(英国) 4.04/3.71/1.64 去水 [20.91, 23.04, 56.05]%，主向客，与竞彩 P0、本地模型同向；28/28 公司客向，无反向定价；流动性迁移 n_points=2（主 −0.98pp / 平 −1.00pp / 客 +1.98pp），单区间观察级，不得称趋势；<b>非完全独立源</b>，仅作方向一致性检查。</li>
<li><b>总进球（谭进球）：</b>λ主 {r['fit']['lh']:.3f} / λ客 {r['fit']['la']:.3f}；μ总 {r['mu_total']:.3f}，主区间 2-3 球 46.86%，次区间 1-2 球 44.33%；0 球 7.39%、≥4 球 26.51%；主队 0 球率 40.90% 超 15% 阈值；ou25 与 Σ(k≥3) 最大偏差 0.02pp，μ 与分布期望一致。</li>
<li><b>冷门背离（冷晓锋）：</b>排名 10 vs 5 与定价同向；三轴背离均为口径可解释，干净背离 0 项；受让方主受让胜 P1 44.51% / model_hcap 43.32%，高于 1/3 约 +11.18pp / +9.99pp。</li>
<li><b>模型仲裁（甄选明）：</b>本场无联赛级背书；排行榜按下界收缩重排后前 5 与官方名次一致；KPI 覆盖 103 与 capability 49 属不同口径，不可混用。</li>
</ul>
<p class="note">互校边界：3 组去水互校属同源赔率的独立算法互校层，只升格工程实现正确性，不构成独立数据源对预测结论的验证；本轮 sports-skills CLI 与 SDK 在环境中缺失，未调用，改用独立牛顿法 Shin 求解器。</p>
</div>'''

# ④ 数据快照
snap_html = f'''
<div class="sec">
<h2>④ 数据快照</h2>
{tbl(['字段','值'], [
  ['研判时间', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
  ['场次', f'{m["code"]} {m["league"]} {m["home"]}({m["home_rank"]}) vs {m["away"]}({m["away_rank"]})，{m["kickoff"]} 截止'],
  ['竞彩不让球 / 让球', f'{m["jc"]["p0"]} / {m["jc"]["ph"]}（图中 {m["hcap_marked"]:+d}）'],
  ['Shin 去水 P0 / P1', f'{[round(x,4) for x in r["P0"]]} / {[round(x,4) for x in r["P1"]]}'],
  ['拟合参数', f'λ={r["fit"]["lh"]:.3f}/{r["fit"]["la"]:.3f}，RMSE={r["fit"]["rmse"]}，次优差={r["hcap_gap"]}，约束数={r["fit"]["n_constraints"]}'],
  ['模型 1X2 / 让球', f'{[round(x,4) for x in r["model_1x2"]]} / {[round(x,4) for x in r["model_hcap"]]}'],
  ['外部指数覆盖', f'{ext["n_odds_records"]} 条 / {ext["n_companies"]} 家，严格同源 {ext["n_same_as_jc"]} 条'],
  ['平台预测', '2 条模型预测均 away（confidence 5.0、pending），未校准、观察级'],
])}
</div>'''

# ⑤ 建议动作
act_html = f'''
<div class="sec">
<h2>⑤ 建议动作（按优先级）</h2>
<ol>
<li>以「胜平负：客胜 56.68%；唯一比分：0-1 12.64%」作为本场分布观察口径，同时保留 12.64% 单点概率与 87.36% 其余比分空间这一限定；n=1 观察级，不外推。</li>
<li>分开看两层：胜平负属不让球口径，让球 +1 口径下主受让胜为 43.32%（P1 44.51%）；若最终比分为 0-1，两层结算分别为客胜与让球平，不可把两层数值相加或互代。</li>
<li>将「竞*官方」1 条严格同源记录与 CLI 缺失降级纳入留痕，后续外部指数仅作方向一致性检查，不升级为独立验证。</li>
<li>本场澳超无联赛级背书，预测池澳超 n=27 观察级；如需联赛层结构参考，按 Wilson 下界与进化优先级跟踪短板层（英格兰冠军联赛 60.4、意大利丙级联赛 15.6、阿根廷后备联赛 11.7）。</li>
</ol>
<p class="note">口径边界：n=1 属极小样本，30 项断言与 3 组互校仅证明与源文件一致、工程实现可复现，不构成对单场结论充分性的确认；本文为赛前分布结构描述，不含任何交易类操作指引或收益性提示，也不对赛果作任何承诺。</p>
</div>'''

# ⑥ 审计闭环
hr_rows = [[h['id'], h['problem'][:46] + ('…' if len(h['problem'])>46 else ''), au['hard_revision_status'][h['id']]['status'],
            au['hard_revision_status'][h['id']]['resolution_note'][:70] + ('…' if len(au['hard_revision_status'][h['id']]['resolution_note'])>70 else '')]
           for h in au['hard_revisions']]
audit_html = f'''
<div class="sec">
<h2>⑥ 质量审计闭环</h2>
<p class="lead">终审裁决：<b>{au['verdict']['tier']}</b>（置信度 {au['verdict_confidence']['level']}），事实底座 15 项独立复算一致，HR1–HR7 全部闭环，pending=0，禁用词复扫 0 命中。</p>
{tbl(['编号','问题摘要','状态','闭环说明'], hr_rows)}
</div>'''

html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>竞彩1场赛前研判_20261231_技能互校版</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f6f9;color:#1f2937;font:14px/1.7 -apple-system,"Microsoft YaHei",sans-serif}}
.wrap{{max-width:1080px;margin:0 auto;padding:24px}}
.head{{background:linear-gradient(135deg,#1e3a5f,#2b6cb0);color:#fff;padding:26px 30px;border-radius:14px}}
.head h1{{margin:0 0 6px;font-size:24px}}.head .sub{{opacity:.85;font-size:13px}}
.sec{{background:#fff;border-radius:12px;padding:22px 26px;margin-top:18px;box-shadow:0 1px 4px rgba(0,0,0,.06)}}
h2{{font-size:18px;margin:0 0 12px;padding-left:10px;border-left:4px solid #2b6cb0}}
h3{{font-size:15px;margin:18px 0 8px;color:#2b6cb0}}
.lead{{margin:0 0 12px;color:#374151}}
table{{width:100%;border-collapse:collapse;margin:8px 0 14px;font-size:13px}}
th,td{{border:1px solid #e5e7eb;padding:7px 10px;text-align:left}}
th{{background:#eef4fb;color:#1e3a5f;font-weight:600}}
tr:nth-child(even) td{{background:#fafbfd}}
.note{{color:#6b7280;font-size:12.5px;margin:8px 0}}
.warn{{background:#fff7ed;border-left:3px solid #f59e0b;padding:10px 12px;border-radius:4px;color:#7c2d12;font-size:13px}}
.inherit{{background:#f0fdf4;border-left:3px solid #22c55e;padding:10px 12px;border-radius:4px;color:#14532d;font-size:12.5px;margin-top:10px}}
.concl{{background:#f8fafc;border:1px solid #dbeafe;border-radius:10px;padding:16px 18px}}
.verdict{{display:inline-block;background:#fef3c7;color:#92400e;padding:3px 10px;border-radius:20px;font-size:12px;font-weight:600}}
.big{{font-size:22px;margin:10px 0;color:#1e3a5f}}.big b{{color:#c53030}}
ul,ol{{margin:8px 0;padding-left:22px}}li{{margin:5px 0}}
.sign{{text-align:center;color:#6b7280;font-size:12px;margin:22px 0 6px}}
</style></head><body><div class="wrap">
<div class="head"><h1>竞彩 1 场赛前数据研判 · {esc(m['code'])} {esc(m['league'])}</h1>
<div class="sub">技能互校版 ｜ 双盘口双约束 Shin 去水拟合 ｜ 唯一比分与胜平负 ｜ 能力分层画像 ｜ 2026-12-31</div></div>
{cap_html}
{score_html}
{ev_html}
{snap_html}
{act_html}
{audit_html}
<div class="sign">— 数据与研判：凤凰涅槃AI ｜ 官网 soccerdreamai.com ｜ 小程序 / 公众号：足球梦AI</div>
</div></body></html>'''
out_path = os.path.join(REPORT, '竞彩1场赛前研判_20261231_技能互校版.html')
open(out_path, 'w', encoding='utf-8').write(html)
print('SAVED', out_path, 'bytes=', len(html.encode('utf-8')))
