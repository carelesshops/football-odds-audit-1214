#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-28 周一4场·赛前数据研判（技能互校版 + 多公司定价源交叉核验 + 能力分层画像）"""
import json, os, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, '..')
DATA = os.path.join(ROOT, 'data')
SNAP = os.path.join(ROOT, 'snapshot_1228')
REPORT = os.path.join(ROOT, 'reports')
def load(p, d=None):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception as e: print('load fail', p, e); return d
rs = load(os.path.join(DATA, 'preds_1228_result.json'), [])
tags = load(os.path.join(SNAP, 'report_tags_1228.json'), {})
cc = load(os.path.join(DATA, 'skill_crosscheck_1228.json'), {})
ext = load(os.path.join(SNAP, 'external_anchor_1228.json'), {})
cap = load(os.path.join(SNAP, 'platform_capability.json'), {})
kpi = load(os.path.join(SNAP, 'platform_kpi.json'), {})
lb = load(os.path.join(SNAP, 'platform_leaderboard.json'), {})
def pct(x, d=1): return f"{x*100:.{d}f}%"
def esc(s): return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

# ---------- 4 场研判卡片 ----------
cards = []
for r in rs:
    n = r['no']; ct = tags.get('cards', {}).get(str(n), {})
    conf = ct.get('conf', '观察级')
    cls = 'low' if conf in ('低','观察级','🔴 低') else ('mid' if conf in ('中','附条件','⚠️ 中') else '')
    probs = (f"<span>主 {pct(r['model_1x2'][0])}</span><span>平 {pct(r['model_1x2'][1])}</span>"
             f"<span>客 {pct(r['model_1x2'][2])}</span>")
    tops = [(x[0], float(x[1])) for x in r['top_scores'][:4]]
    score_txt = ' / '.join(f"{s[0]}({s[1]:.1f}%)" for s in tops)
    tot = r['totals']
    def band(a,b): return sum(tot.get(str(k), 0) for k in range(a,b+1))
    bb = max([(band(0,1),'0-1球'),(band(1,2),'1-2球'),(band(2,3),'2-3球'),(band(3,4),'3-4球'),(band(4,16),'4+球')])
    score_line = (f"<div class='score'><b>比分参考：</b>{score_txt}</div>"
                  f"<div class='score'>总进球 μ={r['mu_total']:.2f} · 主区间 {bb[1]}（{pct(bb[0])}） · ≥3球 {pct(r['ou25'])}</div>")
    h = r['hcap_chosen']
    hc_label = f"主让{abs(h)}球" if h < 0 else f"主受让{abs(h)}球"
    meta = (f"λ={r['fit']['lh']:.2f}/{r['fit']['la']:.2f} · RMSE={r['fit']['rmse']} · 领先 {r['lead_pp']}pp · "
            f"方向试算 h={h:+d}（次优差 {r['hcap_gap']}）· {esc(r['identifiability'])}")
    hc = r['model_hcap']
    badge = f'<span class="conf conf-{esc(conf)}">{esc(conf)}</span>'
    flag = '<span class="flag">张力/分歧</span>' if ct.get('conflict') else ''
    rank = f"排名 {r['home_rank']}/{r['away_rank']}" if r['home_rank'] is not None else '无排名'
    x = r['external_check']
    ex_line = (f"<div class='score' style='color:#555'>多公司三向指数：{esc(x['eu_latest']['company'])} "
               f"{x['eu_latest']['home']}/{x['eu_latest']['draw']}/{x['eu_latest']['away']} → 去水 "
               f"{' / '.join(f'{v*100:.1f}' for v in x['eu_fair'])}%"
               + (f" · 与竞彩去水最大差 {x['max_abs_pp_vs_jc']}pp（方向{'一致' if x['direction_agree'] else '背离'}）" if x['direction_agree'] is not None else ' · 本场竞彩非让球未开售，作外生锚')
               + f" · 平台模型方向 {'/'.join(x['platform_predict_types'])}</div>")
    cards.append(f'''<div class="card {cls}">
      <div class="card-h"><span class="num">{esc(r['code'])}</span><span class="lg">{esc(r['league'])}</span>
        <span class="cut">{esc(r['kickoff'])}截止</span>{badge}{flag}</div>
      <div class="teams">{esc(r['home'])} <span class="vs">vs</span> {esc(r['away'])}</div>
      <div class="probs">{probs}<span class="pick">{esc(ct.get('dir',''))}</span></div>
      {score_line}
      <div class="score">让球盘（{hc_label}）：主 {pct(hc[0])} / 平 {pct(hc[1])} / 客 {pct(hc[2])}</div>
      <div class="score" style="color:#888">让球「平」＝让球调整后净胜为 0 的楼层结算语义，与 1X2 平局分列，不可混算</div>
      {ex_line}
      <div class="score" style="color:#888">{esc(rank)} · 图中让球 {r['hcap_marked']:+d} · {esc(r['board_type'])}</div>
      <div class="tagline"><span class="tg trend">信号：{esc(ct.get('trend',''))}</span><span class="tg risk">风险：{esc(ct.get('risk',''))}</span></div>
      <div class="note">{esc(r['note'])}</div>
      <div class="meta">{esc(meta)}</div>
    </div>''')

member_sec = ''.join(
    f'<div class="mrow"><span class="mrole">{role}</span><div class="mtext">{esc(tags.get("members",{}).get(k,"—"))}</div></div>'
    for role,k in [('欧亚指数','eu_asia'),('总进球/比分','goals'),('冷门与分歧','upset'),('模型仲裁','arbiter'),('质量审计','audit')])

# ---------- 技能互校表 ----------
cc_rows = ''
for row in cc.get('rows', []):
    for tag, p in row['pairs'].items():
        cc_rows += (f'<tr><td>{row["code"]} {esc(row["home"])[:6]}–{esc(row["away"])[:6]}</td><td>{esc(tag)}</td>'
                    f'<td>{" / ".join(f"{v:.4f}" for v in p["github_fair"])}</td>'
                    f'<td>{" / ".join(f"{v:.4f}" for v in p["local_fair"])}</td>'
                    f'<td class="ok">{p["max_abs_diff"]:.1e}</td></tr>')

# ---------- 多公司定价源交叉核验表 ----------
ex_rows = ''
for r in rs:
    x = r['external_check']; e = ext['matches'][r['code']]
    mv = e['eu_liquidity_move'] or {}
    dp = mv.get('delta_pp') or []
    ex_rows += (f'<tr><td>{r["code"]} {esc(r["home"])[:6]}</td>'
                f'<td>{esc(x["eu_latest"]["company"])}<br>{x["eu_latest"]["home"]}/{x["eu_latest"]["draw"]}/{x["eu_latest"]["away"]}</td>'
                f'<td>{" / ".join(f"{v*100:.1f}" for v in x["eu_fair"])}</td>'
                f'<td>{"—（未开售）" if x["jc_fair"] is None else " / ".join(f"{v*100:.1f}" for v in x["jc_fair"])}</td>'
                f'<td>{"—" if x["max_abs_pp_vs_jc"] is None else str(x["max_abs_pp_vs_jc"])+"pp"}</td>'
                f'<td>{"—" if x["direction_agree"] is None else ("一致" if x["direction_agree"] else "背离")}</td>'
                f'<td>{esc("/".join(x["platform_predict_types"]))}</td>'
                f'<td>{esc(mv.get("company","—"))}<br>{" / ".join(f"{v:+.2f}" for v in dp)}pp</td></tr>')

# ---------- 能力分层画像 ----------
strong = (cap.get('strong') or [])[:6]
strong_rows = ''.join(
    f'<tr><td>{esc(s["league"])}</td><td>{s["hit"]}%</td><td>{s["n"]}</td>'
    f'<td>{s["wilson"]}%</td><td>+{s["edge"]}pp</td><td class="ok">+{s["edge_safe"]}pp</td></tr>' for s in strong)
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
scale = (f'模型总量 {k.get("总模型数", k.get("模型总量","—"))} · 活跃 {k.get("活跃模型数","—")} · '
         f'覆盖联赛 {k.get("覆盖联赛数","—")} · 历史同指数样本 {k.get("历史同指数样本","—")} · '
         f'累计已结算(全量) {k.get("累计已结算(全量)","—")} · 分层联赛 {cap.get("total_leagues","—")} · '
         f'画像样本 {cap.get("total_predictions","—")} 场 · 优势层覆盖 {cap.get("strong_n","—")} 场（{cap.get("strong_share","—")}%）')
v = tags.get('verdict', {})
gen_t = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')

html = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>竞彩4场赛前研判·技能互校版 2026-12-28</title>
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
<h1>竞彩 4 场 · 赛前研判 <span style="font-size:13px;color:#c62828">技能互校版 · 多公司定价源交叉核验（含少量同源记录）</span></h1>
<div class="sub">2026-12-28 周一 · 澳超1场 + 葡超3场 · 15:50 / 21:50 截止 · 生成 {gen_t} · 赛前公开数据分析</div>

<div class="sec"><h2>① 能力分层画像（本批实时拉取 · 先亮优势面）</h2>
<div class="okbox"><b>优势层</b>（n≥30 且 Wilson 95% 下界 &gt; 盲选主胜基准 {blind}%）—— 平台模型历史已结算数据：<br>
盲选主胜基准 <b>{blind}%</b> · 平台主推全局 <b>{gp}%(n={k.get("主推样本量","—")})</b> · 英超专项 <b>{k.get("命中率_英超","—")}%(n={k.get("命中率_英超样本","—")})</b>。<br>
{esc(scale)}。<br>
<b>一句话总结：</b>优势层 {cap.get("strong_n","—")} 场覆盖 {cap.get("strong_share","—")}% 画像场次；观察层 {cap.get("obs_count","—")} 个联赛；短板层 {cap.get("weak_n","—")} 场已列入进化队列（可挽回约 {cap.get("recoverable_total","—")} 场）。</div>
<table><tr><th>优势层联赛</th><th>命中率</th><th>样本 n</th><th>Wilson 下界</th><th>点估计超额 pp（对照用）</th><th>下界超额 pp（判据）</th></tr>{strong_rows}</table>
<p style="font-size:12px;color:#1565c0;margin-top:8px"><b>模型级正向证据（排行榜前 5，本次实时）：</b></p>
<table><tr><th>#</th><th>模型</th><th>联赛</th><th>命中率</th><th>已结算 n</th><th>平台 confidence_tier（非分档判据）</th></tr>{lb_rows}</table>
<p style="font-size:12px;color:#e65100;margin-top:8px"><b>【进化继承说明】</b>排行榜第 2/3 名 n=29 &lt; min_n=30，属观察级（样本不足，仅供参考）。平台模型由 Life Engine 自进化，新代继承父代能力、出生即最强；低 n 不代表低能力，仅代表已结算样本尚薄，需继续累积结算样本后再判档，不得据 86.2% 点估计外推。</p>
<p style="font-size:12px;color:#e65100;margin-top:8px"><b>短板层（诚实列示）：</b></p>
<table><tr><th>短板联赛</th><th>命中率</th><th>样本 n</th><th>对自身缺口</th><th>可挽回场次</th></tr>{weak_rows}</table>
<p style="font-size:12px;color:#c62828;margin-top:8px"><b>口径红线：</b>以上均为<b>平台模型自身历史命中率</b>，<b>不等于本地 goals_engine_v2 引擎命中率</b>，不得据此升格本批结论。本批 <b>澳超 / 葡超未进入本次优势层或短板层清单</b>，无联赛级命中率背书；葡超仅有的排行榜模型级证据（葡超·文殊菩萨-V9 84.4%, n=32）Wilson 95% 下界仅 <b>68.25%</b>、收缩 16.15pp，属刚过 min_n 的小样本点估计，且<b>本批出场 4 个平台模型均不在榜前 10</b>，无可核对的模型级历史命中率。平台预测的 confidence 4.0/4.0/8.0 为未校准输出，不作本地结论置信度。命中率须与样本量同读，n&lt;30 观察级；所有预测均为历史已结算数据，不承诺未来。</p>
</div>

<div class="sec"><h2>② 一句话结论 + 置信度</h2>
<p><b>{esc(v.get('一句话结论',''))}</b>　置信度：{esc(v.get('置信度','⚠️ 中'))}</p>
<div class="hl"><b>🔑 让球方向试算 + 图中标注交叉核验：</b>本批对每场试算 -3/-2/-1/+1/+2 全部候选（较既往批次扩至 -3），按双约束 RMSE 取优，<b>4 场试算结果与图中标注逐场一致</b>（-1 / +1 / -1 / -2），RMSE 0.0061~0.0105。其中场 4 竞彩非让球未开售，方向结论依赖外部欧指锚，<b>hcap_gap 仅 0.01434 为全场最低</b>，拟合层候选楼层的区分度明显弱于其余三场（技术量，不等于市场方向置信）。</div>
<div class="warn"><b>⚠️ 本批核心分歧与风险：</b>{esc(v.get('核心风险',''))}</div>
</div>

<div class="sec"><h2>③ 盘口结构、外生锚与迁移口径</h2>
<div class="okbox"><b>本批首次取得多公司定价源与平台模型方向：</b>平台 <code>/api/odds</code> 逐场欧系三向指数（4 场共 40 条记录、多公司多时点）与 <code>/api/predictions</code> 平台模型方向。这不同于既往批次"仅竞彩双盘口作代理"，可用于<b>方向一致性交叉核验</b>与<b>场 4 单盘口欠定的外生锚</b>。<br>
<b>独立性边界（欧亚成员复核发现）：</b><code>/api/odds</code> 池内含「竞*官方」记录与竞彩标准三向完全一致（周一001 的 10:37:19、周一002 的 11:07:17），故该数据集<b>并非完全独立</b>；本批实际采用的最新三向来自 数据源I(英国) / 流动性(英国)，属不同公司定价口径，但「独立外部源」须按此边界理解。<br>
<b>场 4（波尔图 vs 葡国民）特别说明：</b>竞彩非让球 SPF 未开售，只有 -2 让球盘。单约束下 λ 由网格起点决定、残差近 0，<b>让球楼层在单约束（拟合层）下不可由竞彩盘口自身识别</b>；本批以最新多公司三向指数（流动性(英国) 1.08/11.0/23.0 → Shin 去水 89.7/7.4/2.9）作外生 1X2 锚，构成双约束后 -2 为最优（RMSE 0.0090）。<b>该锚是不同口径的代理约束，不是竞彩官方非让球盘</b>，跨源定价差异已计入残差。</div>
<div class="hl" style="margin-top:8px"><b>迁移口径：</b>同公司欧指 11:00→11:25（约 25 分钟）4 场去水概率变化 <b>全部 |Δ| &lt; 1pp</b>（max 0.75/0.63/0.41/0.91pp），采样点仅 2~3 个，逐场 100 条复核显示各公司在两组固定报价间周期性交替、无单向漂移，属噪声级波动、趋势置信观察级，<b>不作方向稳定性 / 降温升温判断</b>；周一003 同一时刻两公司归一主向差 1.61pp，约为同公司 25 分钟变化 0.41pp 的 3.9 倍。本批亦无竞彩早盘→终盘的迁移序列。欧系指数含各自水位与返奖率，与竞彩定价不同口径（归一系数竞彩 1.138~1.140、外部 1.060~1.150），去水后 3 场双盘口的最大概率差 3.81~4.97pp，方向一致但<b>不等于同概率</b>；周一002/003 的窗口公司与最新三向公司不同源，Δ 不可叠加外推。</div>
<table><tr><th>场次</th><th>最新多公司欧指</th><th>欧指去水%</th><th>竞彩去水%</th><th>最大差</th><th>方向</th><th>平台模型方向</th><th>同公司迁移 Δpp</th></tr>{ex_rows}</table>
<div class="warn" style="margin-top:8px"><b>周一003 背离的准确口径（不得掩盖、也不得升格）：</b>平台 <code>predict_type=away/draw</code> 对立于竞彩归一 47.5/29.4/23.1、欧指 43.6/29.2/27.2 与本地引擎三源主向，是该场唯一的平台模型方向标签背离；但该模型自带三向 [2.05/3.3/3.5] <b>简单倒数归一</b>后<b>主向仍 45.3% 最高</b>（与上表 Shin 去水概率算法口径不同，<b>不可并列或相减</b>），且仅 1 个模型，属<b>标签口径待核</b>而非干净的多源方向对立。该场让 -1 后客向 54.2% 反超、格局不稳；方向共识落空基率 61.3%(n=31) 对主推落空基率 46.0%(n=7335) 为 1.33 倍，均属观察级、不声称冷门可预测。<br><b>指标边界：</b>hcap_gap 是拟合层候选楼层区分度，不是市场态度强度或方向置信；净胜球结构概率（让球三向）与总进球区间概率须分列，不得合并为同一「区间命中」口径；场 4 右尾备份量（≥3球 64.52%、≥5球 24.01%）不作方向性结论。</div>
</div>

<div class="sec"><h2>④ 4 场研判卡片</h2></div>
{''.join(cards)}

<div class="sec"><h2>⑤ 新技能互校证据（GitHub sports-skills v0.45.4）</h2>
<div class="okbox"><b>Shin 去水全量互校：{cc.get('n_odds_sets','—')}/{cc.get('n_odds_sets','—')} 组一致</b>　7 组竞彩盘口 + 4 组多公司三向指数锚全覆盖，betting.devig(shin) 与本地 goals_engine_v2.shin_devig 的公平概率、Shin z、overround 逐项吻合；最大偏差 <b>{cc.get('max_abs_prob_diff','—')}</b>（仅 CLI 六位小数舍入）。独立复现 <code>verify_1228.py</code> <b>194 项断言全通过</b>。<br>
<b>边界：</b>同源赔率复算只升格「工程实现正确、可复现」，<b>不构成独立数据源对预测结论的验证、不提升预测能力</b>；多公司定价源的方向一致性检查见 ③，二者不可混同。</div>
<table><tr><th>场次</th><th>盘口/锚</th><th>GitHub 技能公平概率</th><th>本地引擎公平概率</th><th>最大偏差</th></tr>{cc_rows}</table>
</div>

<div class="sec"><h2>⑥ 专家团复核摘要</h2>{member_sec}</div>

<div class="sec"><h2>⑦ 证据链与数据快照</h2>
<p style="font-size:12px">· 输入：精选推荐截图 4 场，逐场人工核准赔率、让球标记与排名；快照时间 {gen_t}</p>
<p style="font-size:12px">· 外部锚：<code>engine/extract_external_1228.py</code> ← <code>/api/odds</code>、<code>/api/predictions</code> 原始快照 → <code>snapshot_1228/external_anchor_1228.json</code></p>
<p style="font-size:12px">· 本地拟合：<code>engine/predict_1228.py</code> → Shin 去水 + 双约束 NB2·Sarmanov/DC 族矩阵，4 场 RMSE 0.0061~0.0105；方向试算全候选交叉核验</p>
<p style="font-size:12px">· 算法互校：<code>engine/skill_crosscheck_1228.py</code>（11 组）；独立复现 <code>verify_1228.py</code>（194 断言全通过）</p>
<p style="font-size:12px">· 能力底座：<code>fenghuang_client.py capability --min-n 30 --top 10 --json</code> / <code>kpi</code> / <code>leaderboard</code> / <code>leagues</code>（本批实时，见 ①）</p>
<p style="font-size:12px;color:#e65100"><b>取数边界：</b>Elo / H2H 明细、竞彩官方非让球盘（场 4）、竞彩早盘→终盘迁移序列未取得；场 4 以外生三向指数代理锚，已标注口径差异。不引用记忆或估算数据。</p>
</div>

<div class="sec"><h2>⑧ 质量审计裁决：<span style="color:#e65100">{esc(v.get('裁决',''))}</span></h2>
<p style="font-size:12px;color:#555">{esc(v.get('报告裁决文字',''))}</p>
<div class="warn" style="margin-top:10px"><b>口径红线：</b>「11 组互校全通过」「194 项断言」仅证明去水与拟合的工程实现无误，<b>同源赔率复算不构成独立验证</b>；「4 场让球方向一致」是模型自洽性与工程复现核验，<b>一致不等于正确</b>，非赛果验证；多公司三向指数方向一致是市场一致性检查，不是本地引擎命中率证据；平台优势层 / 排行榜命中率不等于本地引擎命中率。迁移 &lt;1pp 不声称方向稳定；各场风险项均为替代观察口径，不构成替代方向建议；本批未主张任何命中率 / 胜率。</div>
</div>

<div class="sec"><h2>⑨ 建议动作与能力边界</h2>
<p style="font-size:12px">{esc(v.get('建议动作',''))}</p>
<p style="font-size:12px;color:#888">因对话篇幅有限，本次仅就公开数据给出统计分析与可复现证据；实时指数追踪、历史同指数检索与联赛专项深度内容不在本次展开。</p>
</div>

<div class="foot">以上为盘口数据的统计研判与参考，不构成投注建议、购买建议或任何收益承诺；赛果存在不确定性，请独立判断。<br>结论均可复现：本地脚本 predict_1228.py / verify_1228.py / skill_crosscheck_1228.py / extract_external_1228.py。</div>
<div class="brand">— 数据与研判：凤凰涅槃AI ｜ 官网 soccerdreamai.com ｜ 小程序 / 公众号：足球梦AI</div>
</div></body></html>'''
out = os.path.join(REPORT, '竞彩4场赛前研判_20261228_技能互校版.html')
open(out, 'w', encoding='utf-8').write(html)
print('SAVED', out, len(html))
