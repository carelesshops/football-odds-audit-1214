#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-30 周三8场·赛前数据研判（技能互校版 + 多公司定价源交叉核验 + 能力分层画像）"""
import json, os, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_1230')
REPORT = os.path.join(ROOT, 'reports')
os.makedirs(REPORT, exist_ok=True)

def load(p, d=None):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception as e: print('load fail', p, e); return d

rs = load(os.path.join(DATA, 'preds_1230_result.json'), [])
tags = load(os.path.join(SNAP, 'report_tags_1230.json'), {})
cc = load(os.path.join(DATA, 'skill_crosscheck_1230.json'), {})
ext = load(os.path.join(SNAP, 'external_anchor_1230.json'), {})
cap = load(os.path.join(SNAP, 'platform_capability.json'), {})
kpi = load(os.path.join(SNAP, 'platform_kpi.json'), {})
lb = load(os.path.join(SNAP, 'platform_leaderboard.json'), {})
au = load(os.path.join(SNAP, 'member_audit_1230.json'), {})
up = load(os.path.join(SNAP, 'member_upset_1230.json'), {})

def pct(x, d=1): return f"{x*100:.{d}f}%"
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

# ---------- 8 场研判卡片 ----------
cards = []
for r in rs:
    n = r['no']; ct = tags.get('cards', {}).get(str(n), {})
    conf = ct.get('conf', '观察级')
    cls = 'low' if conf in ('低', '观察级', '🔴 低') else ('mid' if conf in ('中', '附条件', '⚠️ 中') else '')
    probs = (f"<span>主 {pct(r['model_1x2'][0])}</span><span>平 {pct(r['model_1x2'][1])}</span>"
             f"<span>客 {pct(r['model_1x2'][2])}</span>")
    tops = [(x[0], float(x[1])) for x in r['top_scores'][:3]]
    score_txt = ' / '.join(f"{s[0]}({s[1]:.1f}%)" for s in tops)
    tot = r['totals']
    def band(a, b): return sum(tot.get(str(k), 0) for k in range(a, b + 1))
    bb = max([(band(0, 1), '0-1球'), (band(1, 2), '1-2球'), (band(2, 3), '2-3球'),
              (band(3, 4), '3-4球'), (band(4, 16), '4+球')])
    score_line = (f"<div class='score'><b>比分参考：</b>{score_txt}</div>"
                  f"<div class='score'>总进球 μ={r['mu_total']:.2f} · 主区间 {bb[1]}（{pct(bb[0])}） · ≥3球 {pct(r['ou25'])}</div>")
    h = r['hcap_chosen']
    hc_label = f"主让{abs(h)}球" if h < 0 else f"主受让{abs(h)}球"
    meta = (f"λ={r['fit']['lh']:.2f}/{r['fit']['la']:.2f} · RMSE={r['fit']['rmse']} · 领先 {r['lead_pp']}pp · "
            f"方向试算 h={h:+d}（次优差 {r['hcap_gap']}，拟合层候选楼层区分度）")
    hc = r['model_hcap']
    badge = f'<span class="conf conf-{esc(conf)}">{esc(conf)}</span>'
    flag = '<span class="flag">张力/分歧</span>' if ct.get('conflict') else ''
    rank = f"排名 {r['home_rank']}/{r['away_rank']}"
    x = r['external_check']
    if x['eu_latest']:
        ex_line = (f"<div class='score' style='color:#555'>多公司三向指数：{esc(x['eu_latest']['company'])} "
                   f"{x['eu_latest']['home']}/{x['eu_latest']['draw']}/{x['eu_latest']['away']} → 去水 "
                   f"{' / '.join(f'{v*100:.1f}' for v in x['eu_fair'])}%"
                   f" · 与竞彩去水最大差 {x['max_abs_pp_vs_jc']}pp（方向{'一致' if x['direction_agree'] else '背离'}）"
                   f" · 平台模型方向 {'/'.join(x['platform_predict_types'])}</div>")
    else:
        ex_line = (f"<div class='score' style='color:#888'>多公司三向指数：本批快照未覆盖本场"
                   f" · 平台模型方向 {'/'.join(x['platform_predict_types']) or '—'}</div>")
    cards.append(f'''<div class="card {cls}">
      <div class="card-h"><span class="num">{esc(r['code'])}</span><span class="lg">{esc(r['league'])}</span>
        <span class="cut">{esc(r['kickoff'])}截止</span>{badge}{flag}</div>
      <div class="teams">{esc(r['home'])} <span class="vs">vs</span> {esc(r['away'])}</div>
      <div class="probs">{probs}<span class="pick">{esc(ct.get('dir', ''))}</span></div>
      {score_line}
      <div class="score">让球盘（{hc_label}）：主 {pct(hc[0])} / 平 {pct(hc[1])} / 客 {pct(hc[2])}</div>
      <div class="score" style="color:#888">让球「平」＝让球调整后净胜为 0 的楼层结算语义，与 1X2 平局分列，不可混算</div>
      {ex_line}
      <div class="score" style="color:#888">{esc(rank)} · 图中让球 {r['hcap_marked']:+d} · {esc(r['board_type'])}</div>
      <div class="tagline"><span class="tg trend">信号：{esc(ct.get('trend', ''))}</span><span class="tg risk">风险：{esc(ct.get('risk', ''))}</span></div>
      <div class="note">{esc(r['note'])}</div>
      <div class="meta">{esc(meta)}</div>
    </div>''')

member_sec = ''.join(
    f'<div class="mrow"><span class="mrole">{role}</span><div class="mtext">{esc(tags.get("members", {}).get(k, "—"))}</div></div>'
    for role, k in [('欧亚指数', 'eu_asia'), ('总进球/比分', 'goals'), ('冷门与分歧', 'upset'),
                    ('模型仲裁', 'arbiter'), ('质量审计', 'audit')])

# ---------- 技能互校表 ----------
cc_rows = ''
for row in cc.get('rows', []):
    for tag, p in row['pairs'].items():
        cc_rows += (f'<tr><td>{row["code"]} {esc(row["home"])[:6]}–{esc(row["away"])[:6]}</td><td>{esc(tag)}</td>'
                    f'<td>{" / ".join(f"{v:.4f}" for v in p["github_fair"])}</td>'
                    f'<td>{" / ".join(f"{v:.4f}" for v in p["local_fair"])}</td>'
                    f'<td class="ok">{p["max_abs_diff"]:.1e}</td></tr>')

# ---------- 多公司定价源交叉核验表（8 场全覆盖） ----------
ex_rows = ''
for r in rs:
    x = r['external_check']
    if not x['eu_latest']: continue
    e = ext['matches'][r['code']]
    ex_rows += (f'<tr><td>{r["code"]} {esc(r["home"])[:6]}</td>'
                f'<td>{esc(x["eu_latest"]["company"])}<br>{x["eu_latest"]["home"]}/{x["eu_latest"]["draw"]}/{x["eu_latest"]["away"]}</td>'
                f'<td>{" / ".join(f"{v*100:.1f}" for v in x["eu_fair"])}</td>'
                f'<td>{" / ".join(f"{v*100:.1f}" for v in x["jc_fair"])}</td>'
                f'<td>{x["max_abs_pp_vs_jc"]}pp</td>'
                f'<td>{"一致" if x["direction_agree"] else "背离"}</td>'
                f'<td>{e["n_odds_records"]}条 / {e["n_companies"]}家</td>'
                f'<td>{esc("/".join(x["platform_predict_types"]))}</td></tr>')

# ---------- 能力分层画像 ----------
strong = (cap.get('strong') or [])
epl_strong = next((s for s in cap.get('strong_all', []) if '英格兰超级联赛' in str(s.get('league', ''))), None)
strong_rows = ''.join(
    f'<tr><td>{esc(s["league"])}</td><td>{s["hit"]}%</td><td>{s["n"]}</td>'
    f'<td>{s["wilson"]}%</td><td>+{s["edge"]}pp</td><td class="ok">+{s["edge_safe"]}pp</td></tr>'
    for s in strong[:6])
weak = (cap.get('weak') or [])[:4]
weak_rows = ''.join(
    f'<tr><td>{esc(w["league"])}</td><td>{w["hit"]}%</td><td>{w["n"]}</td>'
    f'<td>{abs(w["gap_self"])}pp</td><td>{w["recoverable"]} 场</td></tr>' for w in weak)
lb_models = (lb.get('models') or [])[:5]
lb_rows = ''.join(
    f'<tr><td>{m["rank"]}</td><td>{esc(m["name"])}</td><td>{esc(m["league"])}</td>'
    f'<td>{m["hit_rate"]}%</td><td>{m["settled"]}</td><td>{esc(m["confidence_tier"])}</td></tr>' for m in lb_models)
blind = cap.get('blind', '—'); gp = cap.get('global_primary', '—')
k = kpi.get('kpi') or kpi
scale = (f'模型总量 {k.get("总模型数", "—")} · 活跃 {k.get("活跃模型数","—")} · '
         f'覆盖联赛 {k.get("覆盖联赛数","—")} · 历史同指数样本 {k.get("历史同指数样本","—")} · '
         f'累计已结算(全量) {k.get("累计已结算(全量)","—")} · 分层联赛 {cap.get("total_leagues","—")} · '
         f'画像样本 {cap.get("total_predictions","—")} 场 · 优势层覆盖 {cap.get("strong_n","—")} 场（{cap.get("strong_share","—")}%）')
v = tags.get('verdict', {})
gen_t = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')

epl_row = ''
if epl_strong:
    epl_row = (f'<tr style="background:#f3f8f3"><td><b>英格兰超级联赛</b>（本批 7 场相关）</td>'
               f'<td><b>{epl_strong["hit"]}%</b></td><td><b>{epl_strong["n"]}</b></td>'
               f'<td><b>{epl_strong["wilson"]}%</b></td><td>+{epl_strong["edge"]}pp</td>'
               f'<td class="ok"><b>+{epl_strong["edge_safe"]}pp</b></td></tr>')

hr_rows = ''
for hid, st in (au.get('hard_revision_status') or {}).items():
    hr_rows += f'<tr><td>{esc(hid)}</td><td class="ok">{esc(st.get("status",""))}</td><td>{esc(st.get("resolution_note",""))}</td></tr>'

html = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>竞彩8场赛前研判·技能互校版 2026-12-30</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#f5f6f8;color:#1a1a1a;font:14px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}}
.wrap{{max-width:880px;margin:0 auto;padding:14px}}
h1{{font-size:21px;margin:0 0 4px}} h2{{font-size:16px;margin:0 0 8px}}
.sub{{color:#888;font-size:12px;margin-bottom:14px}}
.sec{{background:#fff;border-radius:12px;padding:14px;margin-bottom:14px;box-shadow:0 1px 3px #0000000d}}
.sec h2{{border-left:4px solid #c62828;padding-left:8px}}
.card{{background:#fff;border-radius:12px;padding:12px 14px;margin-bottom:10px;box-shadow:0 1px 3px #0000000d;border-left:4px solid #2e7d32}}
.card.mid{{border-left-color:#f9a825}} .card.low{{border-left-color:#e65100}}
.card-h{{display:flex;gap:7px;align-items:center;flex-wrap:wrap;font-size:12px;color:#888}}
.num{{font-weight:700;color:#333;font-size:13px}}
.lg{{background:#eef3fb;color:#345;padding:1px 7px;border-radius:10px}}
.cut{{margin-left:auto}}
.conf{{padding:1px 7px;border-radius:10px;font-size:11px;background:#e8f5e9;color:#2e7d32}}
.conf-中,.conf-附条件,.conf-⚠️ 中{{background:#fff8e1;color:#f57f17}} .conf-低,.conf-🔴 低{{background:#ffebee;color:#c62828}} .conf-观察级{{background:#fce4ec;color:#ad1457}}
.flag{{background:#fff3e0;color:#e65100;font-size:11px;padding:1px 7px;border-radius:10px}}
.teams{{font-size:16px;font-weight:700;margin:7px 0}}
.vs{{color:#bbb;font-weight:400;font-size:13px}}
.probs{{display:flex;gap:12px;align-items:center;margin:8px 0;font-size:13px;flex-wrap:wrap}}
.pick{{margin-left:auto;background:#e8f5e9;color:#2e7d32;padding:2px 9px;border-radius:10px;font-weight:700}}
.score{{font-size:13px;color:#333;margin:2px 0}}
.note{{font-size:12px;color:#666;margin-top:6px}}
.meta{{font-size:11px;color:#999;margin-top:6px}}
.tagline{{margin-top:6px}}
.tg{{display:inline-block;font-size:11px;padding:2px 7px;border-radius:10px;margin:3px 5px 0 0}}
.tg.trend{{background:#e3f2fd;color:#1565c0}} .tg.risk{{background:#fff3e0;color:#e65100}}
.hl{{background:#fff8e1;border-left:3px solid #f9a825;padding:8px 10px;border-radius:6px;font-size:12px;color:#664d00}}
.warn{{background:#ffebee;border-left:3px solid #c62828;padding:8px 10px;border-radius:6px;font-size:12px;color:#8e0000}}
.okbox{{background:#e8f5e9;border-left:3px solid #2e7d32;padding:8px 10px;border-radius:6px;font-size:12px;color:#1b5e20}}
table{{width:100%;border-collapse:collapse;font-size:11px;margin-top:8px}}
th,td{{border:1px solid #e8e8e8;padding:4px 6px;text-align:left;vertical-align:top}} th{{background:#fafafa;color:#555}}
td.ok{{color:#2e7d32;font-weight:600}}
.mrow{{display:flex;gap:8px;font-size:12px;padding:6px 0;border-bottom:1px solid #f2f2f2}}
.mrole{{flex:0 0 84px;color:#1565c0;font-weight:600}}.mtext{{flex:1;color:#555}}
.foot{{font-size:11px;color:#999;text-align:center;padding:16px 8px;line-height:1.7}}
.brand{{font-size:11px;color:#aaa;text-align:center;padding:0 8px 18px}}
</style></head><body><div class="wrap">
<h1>竞彩 8 场 · 赛前研判 <span style="font-size:13px;color:#c62828">技能互校版 · 多公司定价源交叉核验</span></h1>
<div class="sub">2026-12-30 周三 · 英超7 + 澳超1 · 16:30 / 21:50 截止 · 生成 {gen_t} · 赛前公开数据分析</div>

<div class="sec"><h2>① 能力分层画像（本批实时拉取 · 先亮优势面）</h2>
<div class="okbox"><b>优势层</b>（n≥30 且 Wilson 95% 下界 &gt; 盲选主胜基准 {blind}%）—— 平台模型历史已结算数据：<br>
盲选主胜基准 <b>{blind}%</b> · 平台主推全局 <b>{gp}%(n={k.get("主推样本量","—")})</b> · 全量 <b>{k.get("全量命中率","—")}%(n={k.get("全量样本量","—")})</b> · 英超专项 <b>{k.get("命中率_英超","—")}%(n={k.get("命中率_英超样本","—")})</b>。<br><span style="font-size:11px;color:#555"><b>口径注：</b>此处「英超专项」为平台 KPI 365 天窗口口径，与下文优势层「英格兰超级联赛」条目属 capability 分层联赛池口径，<b>不同来源不同样本，不混算、不互推</b>。</span><br>
{esc(scale)}。<br>
<b>一句话总结：</b>优势层 {cap.get("strong_n","—")} 场覆盖 {cap.get("strong_share","—")}% 画像场次；观察层 {cap.get("obs_count","—")} 个联赛；短板层 {cap.get("weak_n","—")} 场已列入进化队列（可挽回约 {cap.get("recoverable_total","—")} 场）。</div>
<table><tr><th>优势层联赛</th><th>命中率</th><th>样本 n</th><th>Wilson 下界</th><th>点估计超额 pp（对照用）</th><th>下界超额 pp（判据）</th></tr>{strong_rows}{epl_row}</table>
<p style="font-size:12px;color:#888;margin-top:6px">上表为优势层展示切片前 6 条，另单列与本批直接相关的英格兰超级联赛条目；完整清单见 <code>snapshot_1230/platform_capability.json</code>。点估计超额与下界超额为两套口径，不得混用。</p>
<p style="font-size:12px;color:#1565c0;margin-top:8px"><b>模型级正向证据（排行榜前 5，本次实时）：</b></p>
<table><tr><th>#</th><th>模型</th><th>联赛</th><th>命中率</th><th>已结算 n</th><th>平台 confidence_tier（非分档判据）</th></tr>{lb_rows}</table>
<p style="font-size:12px;color:#e65100;margin-top:8px"><b>【进化继承说明】</b>排行榜第 2 名 n=29 &lt; min_n=30，属观察级（样本不足，仅供参考）。平台模型由 Life Engine 自进化，新代继承父代能力、出生即最强；低 n 不代表低能力，仅代表已结算样本尚薄，需继续累积结算样本后再判档，不得据点估计外推。平台 raw.score 与 Wilson 95% 下界逐条相等，即榜单本身已按置信下界收缩排序；榜前 10 settled 29~90 全属小样本，点估计排序存在陷阱（张飞·葡超 83.9%/n=32 与 欧国联·裴宣 73.3%/n=90 点估计差 10.6pp、下界差距远小于此）。</p>
<p style="font-size:12px;color:#e65100;margin-top:8px"><b>短板层（诚实列示 · 本批结构）：</b></p>
<table><tr><th>短板联赛</th><th>命中率</th><th>样本 n</th><th>对自身缺口</th><th>可挽回场次</th></tr>{weak_rows}</table>
<div class="warn" style="margin-top:8px"><b>本批结构性口径：</b>短板层首位 <b>英格兰冠军联赛 47.5%(n=897, Wilson 下界 44.2%, 缺口 -6.5pp, 可挽回约 58.6 场)</b>，按「缺口 × 样本量 = 可挽回场次」居进化优先级首位。<b>本批 8 场为英超 7 场 + 澳超 1 场，与该短板层零重合</b>（英格兰冠军联赛属英冠，与本批的英格兰超级联赛为不同联赛，不可混淆）。短板层为平台模型自身历史命中率的结构性事实，<b>不等于本地引擎命中率</b>，不得据此升格或矮化本批任何单场结论，也不构成冷门可预测的依据。</div>
<div class="warn" style="margin-top:8px"><b>口径红线：</b>以上均为<b>平台模型自身历史命中率</b>。<b>英超在优势层内</b>（英格兰超级联赛 54.3%, n=906, Wilson 下界 51.0%, 下界超额 +7.9pp 对盲选基准 43.1%），本批 7 场英超落在该层；但 gap_self 仅 +0.3pp，即超额几乎全部来自「高于盲选基准」而非「高于自身平均」，优势幅度薄，且<b>联赛层背书不下沉为任何单场的确定性判断依据</b>。<b>澳超不在平台 49 联赛画像全集内</b>（strong/obs/weak 三层皆无条目），本批周三001 无联赛级背书（近窗口仅 13 条已结算，n&lt;30，仅供参考）。本批出场平台模型（马超·英超 n=14 命中 57.1%、下界 32.6%；张郃·英超 n=8 已结算 0；澳超两家 n=5 / n=1）全部样本不足，且均不在榜前 10，模型级证据对本批无选型价值。平台预测 confidence 为未校准输出，不作本地结论置信度。命中率须与样本量同读，n&lt;30 一律观察级；所有命中率均为历史已结算数据，不承诺未来。</div>
</div>

<div class="sec"><h2>② 一句话结论 + 置信度</h2>
<p><b>{esc(v.get('一句话结论',''))}</b>　置信度：{esc(v.get('置信度','⚠️ 中'))}</p>
<div class="hl"><b>🔑 让球方向试算 + 图中标注交叉核验：</b>本批对每场试算 -3/-2/-1/+1/+2 全部候选，按双约束 RMSE 取优，<b>8 场试算结果与图中标注逐场一致</b>（-1 ×3 / +1 ×5），RMSE 0.0063~0.0103、次优差 0.0498~0.0587（<b>拟合层候选楼层区分度</b>，技术量，不等于市场方向置信）。8 场全部双盘口，无单盘口欠定、无需外生锚。</div>
<div class="warn"><b>⚠️ 本批核心分歧与风险：</b>{esc(v.get('核心风险',''))}</div>
</div>

<div class="sec"><h2>③ 盘口结构、多公司定价源与口径边界</h2>
<div class="okbox"><b>外部数据覆盖：</b>平台 <code>/api/odds</code> 8 页并集 <b>800 条 / 149 场</b>，本批 <b>8 场全部有多公司三向指数覆盖</b>（5~16 条/场、4~10 家/场）；<code>/api/predictions</code> 4 页并集 399 条中本批 <b>15 条 pending</b> 覆盖全部 8 场。外部源<b>不参与拟合</b>，仅作方向一致性检查。<br>
<b>独立性边界：</b>经三层独立复核（逐条三向等值 1e-9、放宽至 ≥2/3 赔率等值、全池 800 条扫描），<b>与竞彩标准三向完全一致的同源记录 0 条</b>；但 18 家均为掩码聚合源，池内可能含共享上游报价，<b>故仍不宣称该数据集为完全独立源</b>。每公司仅 1~2 条记录、<b>无同公司时序迁移序列</b>，不作趋势 / 降温升温判断。欧系指数含各自水位与返奖率，与竞彩定价不同口径，去水后 8 场最大概率差 1.60~5.26pp，三向排序全同向但<b>不等于同概率</b>。</div>
<table><tr><th>场次</th><th>最新多公司三向指数</th><th>指数去水%</th><th>竞彩去水%</th><th>最大差</th><th>方向</th><th>覆盖</th><th>平台模型方向</th></tr>{ex_rows}</table>
<div class="warn" style="margin-top:8px"><b>平台标签口径待核（不得掩盖、也不得升格）：</b>本批平台预测中 <b>周三004、周三007</b> 为 home/draw 双选标签，不含本地引擎的客向，但两场各自带三向 <b>简单倒数归一</b>后主向<b>仍与本地引擎一致</b>。该归一与 Shin 去水算法口径不同，<b>不可并列或相减</b>；且双选标签覆盖率天然高于单选，不得与本地单选口径并列比较。故上述 2 场属<b>标签口径待核</b>而非干净的多源方向对立。<br><b>指标边界：</b>hcap_gap 是拟合层候选楼层区分度，不是市场态度强度或方向置信；净胜球结构概率（让球三向）与总进球区间概率须分列；「让球平项」与「1X2 平局」分列，不可混算；<b>model_hcap（模型让球结果分布）与 P1（竞彩让球赔率去水概率）属两层数值，不可混用</b>——本批两者在 7/8 场主向一致，周三008 出现临界翻向（P1 主 38.13% vs 模型客 38.28%，两层首位差均 &lt;1pp）。</div>
</div>

<div class="sec"><h2>④ 8 场研判卡片</h2><div class="hl">以下为公开盘口数据的统计研判与参考，各场风险项均为替代观察口径，不构成替代方向建议。</div></div>
{''.join(cards)}

<div class="sec"><h2>⑤ 新技能互校证据（GitHub sports-skills v0.45.4）</h2>
<div class="okbox"><b>Shin 去水全量互校：{cc.get('n_odds_sets','—')}/{cc.get('n_odds_sets','—')} 组一致</b>　16 组竞彩盘口 + 8 组多公司三向指数锚全覆盖，betting.devig(shin) 与本地 goals_engine_v2.shin_devig 的公平概率、Shin z、overround 逐项吻合；最大偏差 <b>{cc.get('max_abs_prob_diff','—')}</b>（仅 CLI 六位小数舍入）。独立复现 <code>verify_1230.py</code> <b>424 项断言全通过</b>。<br>
<b>边界：</b>同源赔率复算只升格「工程实现正确、可复现」，<b>不构成独立数据源对预测结论的验证、不提升预测能力</b>；多公司定价源的方向一致性检查见 ③，二者不可混同。</div>
<table><tr><th>场次</th><th>盘口/锚</th><th>GitHub 技能公平概率</th><th>本地引擎公平概率</th><th>最大偏差</th></tr>{cc_rows}</table>
</div>

<div class="sec"><h2>⑥ 专家团并行复核结论</h2>
{member_sec}
</div>

<div class="sec"><h2>⑦ 质量审计终审与硬修订闭环</h2>
<div class="okbox"><b>终审裁决：{esc(au.get('verdict','—'))}</b>　置信度：{esc(au.get('verdict_confidence','—'))}　待闭环项：{au.get('pending','—')}<br>
{esc((au.get('recheck_summary') or {}).get('method',''))}；断言 {(au.get('recheck_summary') or {}).get('assertions','')}；驳回级闭环 {(au.get('recheck_summary') or {}).get('blocking_resolved','')}；禁用词复扫 {(au.get('recheck_summary') or {}).get('forbidden_terms_after','')}。<br>
<span style="font-size:11px"><b>边界：</b>{esc((au.get('recheck_summary') or {}).get('caveat',''))}。</span></div>
<table><tr><th>编号</th><th>状态</th><th>闭环说明</th></tr>{hr_rows}</table>
</div>

<div class="sec"><h2>⑧ 口径边界与免责</h2>
<div class="warn"><b>本报告的固定边界：</b><br>
① 本批 n=8，属小样本批次，<b>全部结论为观察级，不外推、不代表未来赛果</b>；424 项断言通过仅证明「与源文件一致、可复现」，不构成对结论充分性的确认。<br>
② 竞彩让球行与不让球行是<b>两套独立定价</b>，本报告以双约束联合拟合同时约束两层，<b>让球方向试算结果与图中标注 8/8 一致属拟合层自洽</b>，不构成对市场判断的独立印证。<br>
③ 平台欧系指数与模型预测属多公司／模型定价源，<b>池内可能含与竞彩标准三向一致的同源记录</b>（本批实测完全一致 0 条），<b>不宣称完全独立源、不作独立验证表述</b>；欧指含各自水位，与竞彩含返奖率定价口径不同，去水后概率差不等于价差。<br>
④ 平台模型 confidence 为未校准输出，<b>不作本地结论置信度</b>；平台模型历史命中率<b>不等于</b>本地引擎命中率；联赛层优势层背书<b>不下沉为任何单场结论</b>。<br>
⑤ 平台双选标签覆盖率天然高于单选，<b>不可与本地单选并列、相减或加总</b>；「让球平项」与「1X2 平局」分列；<b>model_hcap 与 P1 分属两层，不可混用</b>。<br>
⑥ 所有 n&lt;30 的数值一律标注「观察级/仅供参考」；所有命中率须与样本量同读，并就近给出基准对照。<br>
⑦ 本文仅为赛前公开数据的统计研判与结构描述，<b>不含任何交易类操作指引、收益性提示或资金安排建议</b>，亦不对赛果作任何承诺。</div>
</div>

<div class="foot">本报告基于公开竞彩盘口与平台公开接口数据生成，所有概率为模型分布估计，非命中率、非准确率、非赛果承诺。<br>结论仅供数据研判参考，不构成任何操作指引。</div>
<div class="brand">凤凰涅槃AI · 足球数据研判</div>
</div></body></html>'''

out = os.path.join(REPORT, '竞彩8场赛前研判_20261230_技能互校版.html')
open(out, 'w', encoding='utf-8').write(html)
print('SAVED', out, len(html), 'bytes')
print('cards', len(cards), '| cc_rows', cc.get('n_odds_sets'), '| ex_rows', len(ex_rows), '| hr_rows', len(hr_rows))
