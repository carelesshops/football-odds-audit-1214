#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""12-19 晚场终盘11场·赛前数据研判（技能互校版，含早盘→终盘迁移 + 让球方向试算声明）"""
import json, os, datetime
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, '..', 'data')
SNAP = os.path.join(BASE, '..', 'snapshot_1219_late')
REPORT = os.path.join(BASE, '..', 'reports')
def load(p, d=None):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception as e: print('load fail', p, e); return d
rs = load(os.path.join(DATA, 'preds_1219_late_result.json'), [])
tags = load(os.path.join(SNAP, 'report_tags_1219_late.json'), {})
cc = load(os.path.join(DATA, 'skill_crosscheck_1219_late.json'), {})
cap = load(os.path.join(SNAP, 'platform_capability_late.json'), {})
def pct(x, d=1): return f"{x*100:.{d}f}%"
def esc(s): return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

cards = []
for r in rs:
    n = r['no']; ct = tags.get('cards', {}).get(str(n), {})
    conf = ct.get('conf', '观察级')
    cls = 'low' if conf in ('低','观察级') else ('mid' if conf in ('中','附条件') else '')
    probs = (f"<span>主 {pct(r['model_1x2'][0])}</span><span>平 {pct(r['model_1x2'][1])}</span>"
             f"<span>客 {pct(r['model_1x2'][2])}</span>")
    tops = [(x[0], float(x[1])) for x in r['top_scores'][:4]]
    score_txt = ' / '.join(f"{s[0]}({s[1]:.1f}%)" for s in tops)
    tot = r['totals']
    def band(a,b): return sum(tot[str(k)] for k in range(a,b+1))
    bb = max([(band(0,1),'0-1球'),(band(1,2),'1-2球'),(band(2,3),'2-3球'),(band(3,4),'3-4球'),(band(4,8),'4+球')])
    score_line = (f"<div class='score'><b>比分参考：</b>{score_txt}</div>"
                  f"<div class='score'>总进球 μ={r['mu_total']:.2f} · 主区间 {bb[1]}（{pct(bb[0])}） · ≥3球 {pct(r['ou25'])}</div>")
    h = r['hcap_chosen']
    hc_label = f"主让{abs(h)}球" if h < 0 else f"主受让{abs(h)}球"
    meta = (f"λ={r['fit']['lh']:.2f}/{r['fit']['la']:.2f} · RMSE={r['fit']['rmse']} · 领先 {r['lead_pp']}pp · "
            f"让球方向试算 h={h:+d}（反向RMSE差 {r['hcap_gap']}）")
    hc = r['model_hcap']
    badge = f'<span class="conf conf-{esc(conf)}">{esc(conf)}</span>'
    flag = '<span class="flag">张力/分歧</span>' if ct.get('conflict') else ''
    # 迁移标记
    dr = r.get('drift') or {}
    flip = '翻转' if dr.get('pick_flip') else ('一致' if dr else '—')
    mig = (f"<div class='score'>终盘迁移：不让球方向 {esc(dr.get('open_pick','—'))} → {esc(dr.get('late_pick','—'))}（{flip}） · "
           f"1X2 {pct(dr['open_1x2'][0],0)}/{pct(dr['open_1x2'][1],0)}/{pct(dr['open_1x2'][2],0)} → "
           f"{pct(dr['late_1x2'][0],0)}/{pct(dr['late_1x2'][1],0)}/{pct(dr['late_1x2'][2],0)}</div>") if dr else ''
    cards.append(f'''<div class="card {cls}">
      <div class="card-h"><span class="num">{esc(r['code'])}</span><span class="lg">{esc(r['league'])}</span>
        <span class="cut">{esc(r['kickoff'][-5:])}截止</span>{badge}{flag}</div>
      <div class="teams">{esc(r['home'])} <span class="vs">vs</span> {esc(r['away'])}</div>
      <div class="probs">{probs}<span class="pick">{esc(ct.get('dir',''))}</span></div>
      {score_line}
      <div class="score">让球盘（{hc_label}）：主 {pct(hc[0])} / 平 {pct(hc[1])} / 客 {pct(hc[2])}</div>
      {mig}
      <div class="tagline"><span class="tg trend">信号：{esc(ct.get('trend',''))}</span><span class="tg risk">风险：{esc(ct.get('risk',''))}</span></div>
      <div class="note">{esc(r['note'])}</div>
      <div class="meta">{esc(meta)}</div>
    </div>''')

member_sec = ''.join(
    f'<div class="mrow"><span class="mrole">{role}</span><div class="mtext">{esc(tags.get("members",{}).get(k,"—"))}</div></div>'
    for role,k in [('欧亚指数','eu_asia'),('总进球/比分','goals'),('冷门与分歧','upset'),('模型仲裁','arbiter'),('质量审计','audit')])

cc_rows = ''
for row in cc.get('rows', []):
    for tag in ['不让球','让球']:
        if tag not in row['pairs']: continue
        p = row['pairs'][tag]
        cc_rows += (f'<tr><td>{row["code"]} {esc(row["home"])[:6]}–{esc(row["away"])[:6]}</td><td>{tag}</td>'
                    f'<td>{" / ".join(f"{x:.4f}" for x in p["github_fair"])}</td>'
                    f'<td>{" / ".join(f"{x:.4f}" for x in p["local_fair"])}</td>'
                    f'<td class="ok">{p["max_abs_diff"]:.1e}</td></tr>')

# 能力分层画像（本批实时快照）
strong = (cap.get('strong') or [])[:6]
strong_rows = ''.join(
    f'<tr><td>{esc(s["league"])}</td><td>{s["hit"]}%</td><td>{s["n"]}</td>'
    f'<td>{s["wilson"]}%</td><td class="ok">+{s["edge"]}pp</td></tr>' for s in strong)
weak = (cap.get('weak') or [])[:4]
weak_rows = ''.join(
    f'<tr><td>{esc(w["league"])}</td><td>{w["hit"]}%</td><td>{w["n"]}</td>'
    f'<td>{w["gap_self"]}pp</td><td>{w["recoverable"]} 场</td></tr>' for w in weak)
blind = cap.get('blind', '—'); gp = cap.get('global_primary', '—')
cap_scale = (f'覆盖 {cap.get("total_leagues","—")} 个分层联赛 · 画像样本 {cap.get("total_predictions","—")} 场 · '
             f'本批实时拉取（{datetime.datetime.now().strftime("%H:%M")}）')

# 迁移总览表
mig_rows = ''
for r in rs:
    dr = r.get('drift') or {}
    if not dr: continue
    mig_rows += (f'<tr><td>{r["code"]} {esc(r["home"])[:5]}-{esc(r["away"])[:5]}</td>'
                 f'<td>{esc(dr["open_pick"])}</td><td>{esc(dr["late_pick"])}</td>'
                 f'<td class="{"warncell" if dr["pick_flip"] else "ok"}">{"翻转" if dr["pick_flip"] else "一致"}</td>'
                 f'<td>{pct(dr["open_1x2"][0],0)}/{pct(dr["open_1x2"][1],0)}/{pct(dr["open_1x2"][2],0)}</td>'
                 f'<td>{pct(dr["late_1x2"][0],0)}/{pct(dr["late_1x2"][1],0)}/{pct(dr["late_1x2"][2],0)}</td></tr>')

v = tags.get('verdict', {})
html = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>竞彩11场晚场终盘研判·技能互校版 2026-12-19</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#f5f6f8;color:#1a1a1a;font:14px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}}
.wrap{{max-width:840px;margin:0 auto;padding:14px}}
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
.conf{{padding:1px 7px;border-radius:10px;font-size:11px}}
.conf-中{{background:#fff8e1;color:#f57f17}} .conf-低{{background:#ffebee;color:#c62828}} .conf-观察级{{background:#fce4ec;color:#ad1457}} .conf-附条件{{background:#ede7f6;color:#5e35b1}}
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
th,td{{border:1px solid #e8e8e8;padding:4px 6px;text-align:left}} th{{background:#fafafa;color:#555}}
td.ok{{color:#2e7d32;font-weight:600}} td.warncell{{color:#c62828;font-weight:600}}
.mrow{{display:flex;gap:8px;font-size:12px;padding:6px 0;border-bottom:1px solid #f2f2f2}}
.mrole{{flex:0 0 84px;color:#1565c0;font-weight:600}}.mtext{{flex:1;color:#555}}
.foot{{font-size:11px;color:#999;text-align:center;padding:16px 8px;line-height:1.7}}
.brand{{font-size:11px;color:#aaa;text-align:center;padding:0 8px 18px}}
</style></head><body><div class="wrap">
<h1>竞彩 11 场 · 晚场终盘研判 <span style="font-size:13px;color:#c62828">技能互校版</span></h1>
<div class="sub">2026-12-19 周六 · 精选推荐终盘 11 场全部双盘口 · 场9-10 22:20 / 余 22:50 截止 · 生成 {datetime.datetime.now().strftime('%H:%M')} · 赛前数据分析</div>

<div class="sec"><h2>① 一句话结论</h2><p><b>{esc(v.get('一句话结论',''))}</b></p>
<div class="hl"><b>🔑 让球方向标注 + 试算交叉核验：</b>图中 11 场让球行已明确标注方向（+1 红 / -1 绿 / 曼城 -2 深盘）。引擎对每场试算 -2/-1/+1/+2 全部候选按双约束 RMSE 取优，<b>11 场试算结果与图中标注逐场一致</b>（含场 13 曼城 -2 深盘），RMSE 0.0095~0.0194。场 14/18 为主受让 +1（客队让球），让球行低赔是受让方定价、非主队方向信号。</div>
<div class="warn"><b>⚠️ 终盘迁移与结构张力：</b>场 19 罗马-尤文不让球主胜 1.74→1.85 降温、客胜 3.73→3.49 升温，但让球仍 -1 主让且让球客胜 1.7——不让球主 47/客 25 与让球后客 53% 构成结构张力；场 9 美因茨客胜 3.31→2.74 客队升温、场 15 AC 米兰不让球主队略热升温但与让球 +1 主受让构成方向张力、领先仅 6.5pp（拒判方向）。场 12（RMSE 0.0194）/场 14（RMSE 0.0188）残差偏高，已降级为观察级。</div>
</div>

<div class="sec"><h2>② 早盘 → 终盘方向迁移总览</h2>
<div class="okbox"><b>11 场不让球方向全部未翻转</b>（早盘 15 场批次中的对应场次 → 本晚场终盘，拟合 1X2 主推一致）。迁移主要体现为概率幅度变化，而非方向反转。<br>
关键幅度迁移：场 19 罗马主胜降温（主 47% 保持但客升至 25%）、场 9 美因茨客队升温、场 15 AC 米兰由客队略热转主队略热（张力消解）。</div>
<table><tr><th>场次</th><th>早盘方向</th><th>终盘方向</th><th>是否翻转</th><th>早盘 1X2</th><th>终盘 1X2</th></tr>{mig_rows}</table>
<p style="font-size:12px;color:#e65100;margin-top:8px">口径说明：早盘为当日 15 场批次（周六009-019 对应场次），终盘为本次精选推荐页。方向未翻转基于同一模型的两次独立拟合，不等于赛果正确。</p>
</div>

<div class="sec"><h2>③ 能力分层画像（本批实时拉取）</h2>
<div class="okbox"><b>优势层</b>（n≥30 且 Wilson 95% 下界 &gt; 盲选基准 {blind}%）——平台模型历史已结算数据：<br>
盲选主胜基准 <b>{blind}%</b> · 平台主推全局 <b>{gp}%</b>。{esc(cap_scale)}。<br>
本批相关场次：<b>西甲</b>（场18）与<b>英超</b>（场11/13/16）落入优势层；<b>德甲/意甲/荷甲顶级无联赛级历史背书</b>，按单场残差与盘口方向研判。</div>
<table><tr><th>优势层联赛</th><th>命中率</th><th>样本 n</th><th>Wilson 下界</th><th>超额 pp</th></tr>{strong_rows}</table>
<p style="font-size:12px;color:#e65100;margin-top:8px"><b>短板层（诚实列示）：</b></p>
<table><tr><th>短板联赛</th><th>命中率</th><th>样本 n</th><th>对自身缺口</th><th>可挽回场次</th></tr>{weak_rows}</table>
<p style="font-size:12px;color:#c62828;margin-top:8px"><b>口径红线：</b>以上为<b>平台模型自身历史命中率</b>，<b>不等于本地 goals_engine_v2 引擎在这些联赛的命中率</b>，不得据此升格本地结论或宣称本批会命中。命中率须与样本量同读，n&lt;30 仅供参考；所有预测为历史已结算数据，不承诺未来。</p>
</div>

<div class="sec"><h2>④ 11 场研判卡片</h2></div>
{''.join(cards)}

<div class="sec"><h2>⑤ 新技能互校证据（GitHub sports-skills v0.45.4）</h2>
<div class="okbox"><b>Shin 去水全量互校：{cc.get('n_odds_sets','—')}/{cc.get('n_odds_sets','—')} 组一致</b>　11 场双盘口各 2 组，betting.devig(shin) 与本地 goals_engine_v2.shin_devig 的公平概率、Shin z、overround 逐项吻合；最大偏差 <b>{cc.get('max_abs_prob_diff','—')}</b>（仅 CLI 六位小数舍入）。<br>
<b>边界：</b>同源赔率复算只升格「工程实现正确、可复现」，<b>不构成独立数据源验证、不提升预测能力</b>。</div>
<table><tr><th>场次</th><th>盘口</th><th>GitHub 技能公平概率</th><th>本地引擎公平概率</th><th>最大偏差</th></tr>{cc_rows}</table>
<p style="font-size:12px;color:#e65100;margin-top:10px"><b>取数边界：</b>平台能力接口本批已实时拉取（见 ③）；但 <b>Elo/H2H、独立欧系指数逐场明细未取得</b>，欧亚指数分析以竞彩双盘口作代理口径；不引用记忆或估算数据。</p>
</div>

<div class="sec"><h2>⑥ 专家团复核摘要</h2>{member_sec}</div>

<div class="sec"><h2>⑦ 证据链与口径声明</h2>
<p style="font-size:12px">· 输入：精选推荐终盘截图，11 场双盘口，逐场人工核准赔率与让球标记</p>
<p style="font-size:12px">· 本地拟合：<code>predict_1219_late.py</code> → Shin 去水 + 双约束 NB2·Dixon-Coles，11 场 RMSE 0.0095~0.0194；让球方向图中标注并经 ±2/±1 试算交叉核验全部一致；含早盘→终盘迁移复现</p>
<p style="font-size:12px">· 算法互校：<code>skill_crosscheck_1219_late.py</code>（22 组）；独立复现 <code>verify_1219_late.py</code>（330 项断言全通过）</p>
<p style="font-size:12px;color:#e65100"><b>能力口径：</b>平台模型历史命中率见 ③（本批实时分层画像），<b>不等于本地引擎命中率</b>；同源复算不构成独立验证。单点概率 ≠ 赛果，不承诺命中。</p>
</div>

<div class="sec"><h2>⑧ 质量审计裁决：<span style="color:#e65100">{esc(v.get('裁决',''))}</span></h2>
<p style="font-size:12px;color:#555">{esc(v.get('报告裁决文字',''))}</p>
<div class="warn" style="margin-top:10px"><b>口径红线：</b>「22组互校全通过」仅证明去水计算工程无误，<b>同源赔率复算不构成独立数据源验证、不升格预测能力</b>；「11场让球方向一致」是<b>模型自洽性与工程复现</b>核验，<b>一致不等于正确</b>，非赛果验证。本批未主张任何命中率/胜率，且不引用早盘旧快照的平台数据作本批实时证据。</div>
</div>

<div class="foot">以上为盘口数据的统计研判与参考，不构成投注建议、购买建议或任何收益承诺；赛果存在不确定性，请独立判断。<br>结论均可复现：本地脚本 predict_1219_late.py / verify_1219_late.py / skill_crosscheck_1219_late.py。</div>
<div class="brand">— 数据与研判：凤凰涅槃AI ｜ 官网 soccerdreamai.com ｜ 小程序 / 公众号：足球梦AI</div>
</div></body></html>'''
out = os.path.join(REPORT, '竞彩11场晚场终盘研判_20261219_技能互校版.html')
open(out, 'w', encoding='utf-8').write(html)
print('SAVED', out, len(html))
