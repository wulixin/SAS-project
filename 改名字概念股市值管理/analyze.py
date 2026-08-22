"""
改名字概念股分析 — 以中国资本市场逻辑为核心
=========================================================

简称变更细分逻辑：
  ① 新股挂牌流转（N→C→正式）：交易所自动规则，无信息量，全部剔除
  ② 退市变更（加"退"字）：个股终结信号
  ③ ST 相关变更（4类）：
       戴帽 正常→ST / 正常→*ST   ← 风险预警信号
       升级 ST→*ST               ← 风险加深
       降级 *ST→ST               ← 有改善迹象
       摘帽 ST/*ST→正常          ← 风险解除，可能有修复行情
  ④ 主动改名（排除以上所有）：真正的战略/概念方向信号

全称变更：
  - 识别方向关键词（科技/AI/新能源/医药等）
  - 判断「概念植入」vs「去旧概念」vs「品牌重塑」
  - 聚焦 2025-2026 近期事件

报告结构：
  1. 近期（2025-2026）改名事件总览 KPI
  2. ST 动态监控：戴帽/摘帽/升降级趋势 + 行情
  3. 主动改名热点方向（从简称+全称双维度提炼）
  4. 全称变更「概念植入」详情 + 行情
  5. 主动改名 Top 列表（近一周涨跌幅）
"""

import pandas as pd
import numpy as np
import re
import json
import warnings
import plotly.graph_objects as go
import plotly.express as px
import plotly.io as pio
warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────
# 1. 读取原始数据
# ─────────────────────────────────────────────
def load_data(base=""):
    mkt  = pd.read_excel(f"{base}股票行情.xlsx",  dtype={"证券代码": str})
    abbr = pd.read_excel(f"{base}简称变更.xlsx",  dtype={"证券代码": str})
    full = pd.read_excel(f"{base}全称变更.xlsx",  dtype={"证券代码": str})
    lst  = pd.read_excel(f"{base}A股列表.xlsx",   dtype={"A股代码": str})
    return mkt, abbr, full, lst

def normalize_code(s):
    return str(s).strip().split(".")[0].zfill(6)

# ─────────────────────────────────────────────
# 2. 简称变更细分分类（中国资本市场逻辑）
# ─────────────────────────────────────────────
def classify_abbr(before, after):
    b = str(before).strip()
    a = str(after).strip()

    # ── 新股流转（无信息量，剔除）──
    if re.match(r"^N", b):
        return ("新股流转", "N首日→C次日" if re.match(r"^C", a) else "N首日→其他")
    if re.match(r"^C", b) and not re.match(r"^(ST|\*ST)", a):
        return ("新股流转", "C次日→正式简称")

    # ── 退市 ──
    if "退" in a or re.search(r"退$", a):
        return ("退市", "加退字-终止上市")

    # ── ST 相关 ──
    b_st  = bool(re.match(r"^ST",  b))
    b_xst = bool(re.match(r"^\*ST", b))
    a_st  = bool(re.match(r"^ST",  a))
    a_xst = bool(re.match(r"^\*ST", a))
    b_normal = not b_st and not b_xst
    a_normal = not a_st and not a_xst

    if b_normal and a_xst:
        return ("ST变更", "戴帽→*ST(业绩/违规双重警示)")
    if b_normal and a_st:
        return ("ST变更", "戴帽→ST(一般风险警示)")
    if b_st and a_xst:
        return ("ST变更", "ST升级→*ST(风险加深)")
    if b_xst and a_st:
        return ("ST变更", "*ST降级→ST(稍有改善)")
    if b_xst and a_normal:
        return ("ST变更", "*ST摘帽→正常(重大利好)")
    if b_st and a_normal:
        return ("ST变更", "ST摘帽→正常(风险解除)")
    if (b_st or b_xst) and (a_st or a_xst):
        return ("ST变更", "ST内部简称调整")

    return ("主动改名", "战略/品牌/概念方向调整")


# ─────────────────────────────────────────────
# 3. 全称变更关键词与方向识别
# ─────────────────────────────────────────────
KEYWORD_RULES = {
    "半导体/芯片":   r"半导体|芯片|集成电路|晶圆|封装测试|存储|DRAM|SoC",
    "人工智能/AI":   r"人工智能|智能|AI|大模型|机器学习|算法|数字化|智慧",
    "新能源/储能":   r"新能源|储能|光伏|风电|氢能|锂电|电池|充电|绿电",
    "信息技术/软件": r"信息技术|软件|云|SaaS|互联网|数据|网络安全|信息安全",
    "医药/生命科学": r"医药|生物|医疗|健康|基因|制药|诊断|器械|化药|中药",
    "消费/品牌":     r"消费|品牌|零售|电商|食品|饮料|服装|家居",
    "军工/航空":     r"军工|航空|航天|国防|导弹|雷达|卫星",
    "金融/投资":     r"金融|投资|证券|资产管理|财富|基金",
    "房地产/建筑":   r"地产|建筑|建设|装修|工程",
    "化工/材料":     r"化工|材料|新材料|精细化工|塑料|橡胶",
    "汽车/智驾":     r"汽车|智驾|自动驾驶|车联网|整车|零部件",
    "装备/机器人":   r"机器人|装备|机械|工业自动化|智能制造|数控",
}

def tag_keyword(text):
    tags = [t for t, p in KEYWORD_RULES.items()
            if re.search(p, str(text), re.IGNORECASE)]
    return tags[0] if tags else "其他"

def full_change_direction(before, after):
    b_tags = {t for t, p in KEYWORD_RULES.items()
              if re.search(p, str(before), re.IGNORECASE)}
    a_tags = {t for t, p in KEYWORD_RULES.items()
              if re.search(p, str(after),  re.IGNORECASE)}
    added   = a_tags - b_tags
    removed = b_tags - a_tags
    if added:   return ("概念植入", "/".join(sorted(added)))
    if removed: return ("去旧概念", "/".join(sorted(removed)))
    return ("品牌重塑", "无明显行业词变化")

# ─────────────────────────────────────────────
# 4. 主整合逻辑
# ─────────────────────────────────────────────
def build_events(base=""):
    mkt, abbr, full, lst = load_data(base)

    for df, col in [(mkt, "证券代码"), (abbr, "证券代码"), (full, "证券代码")]:
        df["code"] = df[col].apply(normalize_code)
    lst["code"] = lst["A股代码"].apply(normalize_code)

    abbr["变更日期"] = pd.to_datetime(abbr["变更日期"])
    full["变更日期"] = pd.to_datetime(full["变更日期"])
    mkt["交易日期"]  = pd.to_datetime(mkt["交易日期"])

    def to_num(s):
        return pd.to_numeric(s.astype(str).str.replace(",", ""), errors="coerce")

    mkt["涨跌幅_num"] = to_num(mkt["涨跌幅（%）"])
    mkt["成交额_num"] = to_num(mkt["成交金额(万元)"])

    mkt_agg = (
        mkt.groupby("code")
           .agg(
               近一周累计涨跌幅=("涨跌幅_num", "sum"),
               近一周均价=("今收", "mean"),
               近一周成交额_万元=("成交额_num", "sum"),
               市盈率=("市盈率", "last"),
           ).reset_index()
    )
    latest_day = mkt["交易日期"].max()
    mkt_last = (mkt[mkt["交易日期"] == latest_day]
                [["code", "今收", "涨跌幅_num"]]
                .rename(columns={"今收": "最新收盘", "涨跌幅_num": "最新日涨跌幅"}))

    lst_base = lst[["code", "公司全称", "A股简称", "板块", "所属行业",
                    "地      区", "省    份"]].copy()
    lst_base.columns = ["code", "公司全称", "A股简称", "板块", "所属行业", "地区", "省份"]

    abbr[["大类", "细分"]] = abbr.apply(
        lambda r: pd.Series(classify_abbr(r["变更前简称"], r["变更后简称"])), axis=1
    )
    abbr["year"]  = abbr["变更日期"].dt.year
    abbr["month"] = abbr["变更日期"].dt.month
    abbr["ym"]    = abbr["变更日期"].dt.to_period("M").astype(str)

    abbr_ev = (abbr.merge(lst_base, on="code", how="left")
                   .merge(mkt_agg,  on="code", how="left")
                   .merge(mkt_last, on="code", how="left"))

    full[["变更方向", "涉及概念"]] = full.apply(
        lambda r: pd.Series(full_change_direction(r["变更前全称"], r["变更后全称"])), axis=1
    )
    full["关键词_变更后"] = full["变更后全称"].apply(tag_keyword)
    full["year"]  = full["变更日期"].dt.year
    full["month"] = full["变更日期"].dt.month
    full["ym"]    = full["变更日期"].dt.to_period("M").astype(str)

    full_ev = (full.merge(lst_base, on="code", how="left")
                   .merge(mkt_agg,  on="code", how="left")
                   .merge(mkt_last, on="code", how="left"))

    return abbr_ev, full_ev, mkt_agg, lst_base, latest_day

# ─────────────────────────────────────────────
# 5. 输出 Excel（8 个 Sheet）
# ─────────────────────────────────────────────
def export_excel(abbr_ev, full_ev, out="分析结果.xlsx"):
    abbr_valid  = abbr_ev[abbr_ev["大类"] != "新股流转"].copy()
    abbr_recent = abbr_valid[abbr_valid["year"] >= 2025]
    full_recent = full_ev[full_ev["year"] >= 2025]

    with pd.ExcelWriter(out, engine="openpyxl") as w:
        abbr_recent.to_excel(w, sheet_name="简称变更2025起", index=False)
        full_recent.to_excel(w, sheet_name="全称变更2025起", index=False)

        st_ev = abbr_valid[abbr_valid["大类"] == "ST变更"].sort_values("变更日期", ascending=False)
        st_ev.to_excel(w, sheet_name="ST变更明细", index=False)

        active = abbr_valid[abbr_valid["大类"] == "主动改名"].sort_values(
            ["year", "近一周累计涨跌幅"], ascending=[False, False])
        active.to_excel(w, sheet_name="主动改名明细", index=False)

        concept = full_ev[full_ev["变更方向"] == "概念植入"].sort_values(
            "变更日期", ascending=False)
        concept.to_excel(w, sheet_name="全称概念植入", index=False)

        st_yr = (abbr_valid[abbr_valid["大类"] == "ST变更"]
                 .groupby(["year", "细分"]).size().unstack(fill_value=0).reset_index())
        st_yr.to_excel(w, sheet_name="ST年度统计", index=False)

        active_yr = (abbr_valid[abbr_valid["大类"] == "主动改名"]
                     .groupby("year").size().reset_index(name="次数"))
        active_yr.to_excel(w, sheet_name="主动改名年度统计", index=False)

        full_dir = (full_ev[full_ev["year"] >= 2020]
                    .groupby(["year", "变更方向"]).size().unstack(fill_value=0).reset_index())
        full_dir.to_excel(w, sheet_name="全称变更方向统计", index=False)

    print(f"✅ Excel 已输出: {out}")


# ─────────────────────────────────────────────
# 6. Plotly 气泡图生成函数
# ─────────────────────────────────────────────
def make_abbr_bubble_html(df_day, df_mo):
    """
    生成简称变更气泡图的 Plotly HTML（含日视图/月视图切换）
    df_day: 日粒度数据（简称变更）
    df_mo:  月粒度数据
    """
    ABBR_COLORS = {
        "主动改名":                       "#1565C0",
        "戴帽→ST(一般风险警示)":         "#FF5722",
        "戴帽→*ST(业绩/违规双重警示)":   "#B71C1C",
        "ST升级→*ST(风险加深)":         "#E53935",
        "*ST降级→ST(稍有改善)":         "#FB8C00",
        "*ST摘帽→正常(重大利好)":        "#43A047",
        "ST摘帽→正常(风险解除)":         "#66BB6A",
        "加退字-终止上市":                "#757575",
        "ST内部简称调整":                 "#BDBDBD",
    }
    FALLBACK = "#90A4AE"

    # ── 日视图 ──
    fig_day = go.Figure()
    for label in df_day["细分"].unique():
        sub = df_day[df_day["细分"] == label].copy()
        if len(sub) == 0:
            continue
        sub = sub.sort_values("变更日期")
        color = ABBR_COLORS.get(label, FALLBACK)
        sizes = np.clip(np.log1p(sub["近一周成交额_万元"].fillna(0)) * 4, 6, 40).tolist()
        fig_day.add_trace(go.Scatter(
            x=sub["变更日期_str"],
            y=sub["最新收盘"].fillna(0),
            mode="markers",
            marker=dict(size=sizes, color=color, opacity=0.75,
                        line=dict(width=1, color=color)),
            name=label,
            customdata=np.stack([
                sub["A股简称"].fillna("").tolist(),
                sub["code"].fillna("").tolist(),
                sub["近一周成交额_万元"].fillna(0).round(0).tolist(),
                sub["近一周累计涨跌幅"].fillna(0).round(2).tolist(),
                sub["所属行业"].fillna("N/A").tolist(),
            ], axis=-1),
            hovertemplate=(
                "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                "变更日: %{x}<br>"
                "收盘价: ¥%{y:.2f}<br>"
                "成交额: ¥%{customdata[2]:.0f}万<br>"
                "近一周涨跌: %{customdata[3]:+.2f}%<br>"
                "行业: %{customdata[4]}<br>"
                "<extra></extra>"
            ),
        ))

    fig_day.update_layout(
        title=dict(text="日视图 — 简称变更 × 股价 × 成交额", font=dict(size=13)),
        xaxis_title="变更日期",
        yaxis_title="最新收盘价（元）",
        font=dict(family="'PingFang SC','Microsoft YaHei',sans-serif", size=11),
        legend=dict(orientation="h", y=-0.22, font=dict(size=10)),
        margin=dict(b=80, l=60, r=20, t=40),
        height=360,
    )
    fig_day.update_xaxes(tickangle=-30)
    fig_day.update_yaxes(gridcolor="#f3f4f6")

    # ── 月视图 ──
    fig_mo = go.Figure()
    for label in df_mo["细分"].unique():
        sub = df_mo[df_mo["细分"] == label].copy()
        if len(sub) == 0:
            continue
        sub = sub.sort_values("ym")
        color = ABBR_COLORS.get(label, FALLBACK)
        sizes = np.clip(np.log1p(sub["total_amount"].fillna(0) / sub["count"].replace(0, np.nan).fillna(1)) * 3, 8, 50).tolist()
        fig_mo.add_trace(go.Scatter(
            x=sub["ym"],
            y=sub["avg_close"].fillna(0),
            mode="markers",
            marker=dict(size=sizes, color=color, opacity=0.8,
                        line=dict(width=1, color=color)),
            name=f"{label} (月)",
            customdata=np.stack([
                sub["count"].fillna(0).astype(int).tolist(),
                sub["avg_pct"].fillna(0).round(2).tolist(),
            ], axis=-1),
            hovertemplate=(
                "<b>%{fullData.name}</b><br>"
                "月份: %{x}<br>"
                "均股价: ¥%{y:.2f}<br>"
                "事件数: %{customdata[0]}<br>"
                "均涨跌幅: %{customdata[1]:+.2f}%<br>"
                "<extra></extra>"
            ),
        ))

    fig_mo.update_layout(
        title=dict(text="月视图 — 简称变更 × 均价 × 事件数", font=dict(size=13)),
        xaxis_title="月份",
        yaxis_title="平均收盘价（元）",
        font=dict(family="'PingFang SC','Microsoft YaHei',sans-serif", size=11),
        legend=dict(orientation="h", y=-0.22, font=dict(size=10)),
        margin=dict(b=80, l=60, r=20, t=40),
        height=360,
    )
    fig_mo.update_xaxes(tickangle=-30)
    fig_mo.update_yaxes(gridcolor="#f3f4f6")

    html_day = pio.to_html(fig_day, full_html=False, include_plotlyjs="cdn")
    html_mo  = pio.to_html(fig_mo,  full_html=False, include_plotlyjs=False)
    return html_day, html_mo


def make_full_bubble_html(df_day, df_mo):
    """
    生成全称变更气泡图的 Plotly HTML（含日视图/月视图切换）
    """
    CONCEPT_COLORS = {
        "AI/大模型":     "#9C27B0",
        "半导体/芯片":   "#283593",
        "新能源/储能":   "#00695C",
        "机器人/智造":   "#E65100",
        "军工/国防":     "#BF360C",
        "医药/生命":     "#1B5E20",
        "数据/算力":     "#0D47A1",
        "新材料":        "#880E4F",
        "低空/商业航天": "#4A148C",
        "汽车/智驾":     "#E53935",
        "消费/品牌":     "#F57F17",
        "其他":          "#546E7A",
    }
    FALLBACK = "#90A4AE"

    # ── 日视图 ──
    fig_day = go.Figure()
    for label in df_day["涉及概念"].unique():
        sub = df_day[df_day["涉及概念"] == label].copy()
        if len(sub) == 0:
            continue
        sub = sub.sort_values("变更日期")
        color = CONCEPT_COLORS.get(label, FALLBACK)
        sizes = np.clip(np.log1p(sub["近一周成交额_万元"].fillna(0)) * 4, 6, 40).tolist()
        fig_day.add_trace(go.Scatter(
            x=sub["变更日期_str"],
            y=sub["最新收盘"].fillna(0),
            mode="markers",
            marker=dict(size=sizes, color=color, opacity=0.75,
                        line=dict(width=1, color=color)),
            name=label,
            customdata=np.stack([
                sub["A股简称"].fillna("").tolist(),
                sub["code"].fillna("").tolist(),
                sub["近一周成交额_万元"].fillna(0).round(0).tolist(),
                sub["近一周累计涨跌幅"].fillna(0).round(2).tolist(),
                sub["变更后全称"].fillna("").tolist(),
            ], axis=-1),
            hovertemplate=(
                "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                "变更日: %{x}<br>"
                "收盘价: ¥%{y:.2f}<br>"
                "成交额: ¥%{customdata[2]:.0f}万<br>"
                "近一周涨跌: %{customdata[3]:+.2f}%<br>"
                "新全称: %{customdata[4]}<br>"
                "<extra></extra>"
            ),
        ))

    fig_day.update_layout(
        title=dict(text="日视图 — 全称变更 × 股价 × 成交额", font=dict(size=13)),
        xaxis_title="变更日期",
        yaxis_title="最新收盘价（元）",
        font=dict(family="'PingFang SC','Microsoft YaHei',sans-serif", size=11),
        legend=dict(orientation="h", y=-0.22, font=dict(size=10)),
        margin=dict(b=80, l=60, r=20, t=40),
        height=360,
    )
    fig_day.update_xaxes(tickangle=-30)
    fig_day.update_yaxes(gridcolor="#f3f4f6")

    # ── 月视图 ──
    fig_mo = go.Figure()
    for label in df_mo["涉及概念"].unique():
        sub = df_mo[df_mo["涉及概念"] == label].copy()
        if len(sub) == 0:
            continue
        sub = sub.sort_values("ym")
        color = CONCEPT_COLORS.get(label, FALLBACK)
        sizes = np.clip(np.log1p(sub["total_amount"].fillna(0) / sub["count"].replace(0, np.nan).fillna(1)) * 3, 8, 50).tolist()
        fig_mo.add_trace(go.Scatter(
            x=sub["ym"],
            y=sub["avg_close"].fillna(0),
            mode="markers",
            marker=dict(size=sizes, color=color, opacity=0.8,
                        line=dict(width=1, color=color)),
            name=f"{label} (月)",
            customdata=np.stack([
                sub["count"].fillna(0).astype(int).tolist(),
                sub["avg_pct"].fillna(0).round(2).tolist(),
            ], axis=-1),
            hovertemplate=(
                "<b>%{fullData.name}</b><br>"
                "月份: %{x}<br>"
                "均股价: ¥%{y:.2f}<br>"
                "事件数: %{customdata[0]}<br>"
                "均涨跌幅: %{customdata[1]:+.2f}%<br>"
                "<extra></extra>"
            ),
        ))

    fig_mo.update_layout(
        title=dict(text="月视图 — 全称变更 × 均价 × 事件数", font=dict(size=13)),
        xaxis_title="月份",
        yaxis_title="平均收盘价（元）",
        font=dict(family="'PingFang SC','Microsoft YaHei',sans-serif", size=11),
        legend=dict(orientation="h", y=-0.22, font=dict(size=10)),
        margin=dict(b=80, l=60, r=20, t=40),
        height=360,
    )
    fig_mo.update_xaxes(tickangle=-30)
    fig_mo.update_yaxes(gridcolor="#f3f4f6")

    html_day = pio.to_html(fig_day, full_html=False, include_plotlyjs="cdn")
    html_mo  = pio.to_html(fig_mo,  full_html=False, include_plotlyjs=False)
    return html_day, html_mo


# ─────────────────────────────────────────────
# 7. HTML 可视化报告
# ─────────────────────────────────────────────
def build_html(abbr_ev, full_ev, latest_day, out="报告.html"):

    abbr_valid  = abbr_ev[abbr_ev["大类"] != "新股流转"].copy()
    abbr_recent = abbr_valid[abbr_valid["year"] >= 2025].copy()
    full_recent = full_ev[full_ev["year"] >= 2025].copy()
    mkt_date    = str(latest_day)[:10]

    # ── KPI ──
    n_active_2025   = int((abbr_recent["大类"] == "主动改名").sum())
    n_st_add        = int(abbr_recent["细分"].str.contains("戴帽").sum())
    n_st_remove     = int(abbr_recent["细分"].str.contains("摘帽").sum())
    n_st_up         = int(abbr_recent["细分"].str.contains("升级").sum())
    n_full_concept  = int((full_recent["变更方向"] == "概念植入").sum())

    # ── ST 月度趋势（2023 至今）──
    st_mo = (abbr_valid[abbr_valid["大类"] == "ST变更"]
             .groupby(["ym", "细分"]).size().unstack(fill_value=0).reset_index())
    st_mo = st_mo[pd.to_datetime(st_mo["ym"].astype(str) + "-01") >= "2023-01-01"]
    st_mo_labels = st_mo["ym"].tolist()
    ST_SUBTYPES  = [c for c in st_mo.columns if c != "ym"]
    ST_COLORS = {
        "戴帽→ST(一般风险警示)":       "#FF5722",
        "戴帽→*ST(业绩/违规双重警示)": "#B71C1C",
        "ST升级→*ST(风险加深)":       "#E53935",
        "*ST降级→ST(稍有改善)":       "#FB8C00",
        "*ST摘帽→正常(重大利好)":      "#43A047",
        "ST摘帽→正常(风险解除)":       "#66BB6A",
        "加退字-终止上市":              "#757575",
        "ST内部简称调整":               "#BDBDBD",
    }

    # ── 主动改名月度趋势（2022 至今）──
    active_mo = (abbr_valid[abbr_valid["大类"] == "主动改名"]
                 .groupby("ym").size().reset_index(name="次数"))
    active_mo = active_mo[pd.to_datetime(active_mo["ym"].astype(str) + "-01") >= "2022-01-01"]

    # ── 2025-2026 主动改名关键词 ──
    active_recent = abbr_valid[(abbr_valid["大类"] == "主动改名") & (abbr_valid["year"] >= 2025)].copy()
    active_recent["方向词"] = active_recent.apply(
        lambda r: tag_keyword(str(r["变更后简称"]) + " " + str(r.get("公司全称", ""))), axis=1
    )
    kw_cnt = (active_recent.groupby("方向词")
              .agg(次数=("code","count"),
                   平均近一周涨跌=("近一周累计涨跌幅","mean"))
              .reset_index().sort_values("次数", ascending=False))

    # ── 全称变更方向月度（2022 至今）──
    full_mo = (full_ev.groupby(["ym", "变更方向"]).size().unstack(fill_value=0).reset_index())
    full_mo = full_mo[pd.to_datetime(full_mo["ym"].astype(str) + "-01") >= "2022-01-01"]
    full_mo_labels = full_mo["ym"].tolist()
    FULL_DIR_COLORS = {"概念植入": "#1565C0", "去旧概念": "#E65100", "品牌重塑": "#78909C"}

    # ── 全称概念植入按关键词统计 ──
    concept_kw = (full_recent[full_recent["变更方向"] == "概念植入"]
                  .groupby("涉及概念")
                  .agg(次数=("code","count"), 平均近一周涨跌=("近一周累计涨跌幅","mean"))
                  .reset_index().sort_values("次数", ascending=False))

    # ── 行情对比数据 ──
    st_add_perf = abbr_valid[abbr_valid["细分"].str.contains("戴帽")]["近一周累计涨跌幅"].dropna()
    st_rm_perf  = abbr_valid[abbr_valid["细分"].str.contains("摘帽")]["近一周累计涨跌幅"].dropna()
    active_perf = abbr_valid[abbr_valid["大类"] == "主动改名"]["近一周累计涨跌幅"].dropna()
    all_perf    = abbr_ev["近一周累计涨跌幅"].dropna()

    avg_add = round(float(st_add_perf.mean()),  2) if len(st_add_perf)  else 0
    avg_rm  = round(float(st_rm_perf.mean()),   2) if len(st_rm_perf)   else 0
    avg_act = round(float(active_perf.mean()),  2) if len(active_perf)  else 0
    avg_all = round(float(all_perf.mean()),     2) if len(all_perf)     else 0

    # ── Top 列表 ──
    top_active = (active_recent
                  .sort_values("近一周累计涨跌幅", ascending=False)
                  [["变更日期","code","A股简称","变更前简称","变更后简称","所属行业",
                    "近一周累计涨跌幅","最新收盘","市盈率"]]
                  .head(25))

    top_concept = (full_recent[full_recent["变更方向"] == "概念植入"]
                   .sort_values("近一周累计涨跌幅", ascending=False)
                   [["变更日期","code","A股简称","变更前全称","变更后全称",
                     "涉及概念","近一周累计涨跌幅","最新收盘"]]
                   .head(20))

    st_recent_add = (abbr_recent[abbr_recent["细分"].str.contains("戴帽")]
                     .sort_values("变更日期", ascending=False)
                     [["变更日期","code","A股简称","变更前简称","变更后简称","细分",
                       "所属行业","近一周累计涨跌幅","最新收盘"]]
                     .head(20))

    st_recent_rm = (abbr_recent[abbr_recent["细分"].str.contains("摘帽")]
                    .sort_values("变更日期", ascending=False)
                    [["变更日期","code","A股简称","变更前简称","变更后简称","细分",
                      "所属行业","近一周累计涨跌幅","最新收盘"]]
                    .head(20))

    # ─────────────────────────────────────────────
    # 气泡图数据准备
    # ─────────────────────────────────────────────
    abbr_bubble_daily = (abbr_recent[
        ["变更日期", "code", "A股简称", "变更后简称",
         "细分", "所属行业", "最新收盘", "近一周累计涨跌幅",
         "近一周成交额_万元", "ym"]
    ].dropna(subset=["最新收盘"]).copy())
    abbr_bubble_daily["变更日期"] = pd.to_datetime(abbr_bubble_daily["变更日期"]).dt.strftime("%Y-%m-%d")
    abbr_bubble_daily["变更日期_str"] = abbr_bubble_daily["变更日期"]
    abbr_bubble_daily = abbr_bubble_daily.sort_values("变更日期")

    abbr_bubble_mo = (abbr_bubble_daily
                      .groupby(["ym", "细分"])
                      .agg(
                          avg_close=("最新收盘", "mean"),
                          total_amount=("近一周成交额_万元", "sum"),
                          count=("code", "count"),
                          avg_pct=("近一周累计涨跌幅", "mean"),
                      )
                      .reset_index())

    full_bubble_daily = (full_recent[
        ["变更日期", "code", "A股简称",
         "变更前全称", "变更后全称", "涉及概念",
         "变更方向", "最新收盘", "近一周累计涨跌幅",
         "近一周成交额_万元", "ym"]
    ].dropna(subset=["最新收盘"]).copy())
    full_bubble_daily["变更日期"] = pd.to_datetime(full_bubble_daily["变更日期"]).dt.strftime("%Y-%m-%d")
    full_bubble_daily["变更日期_str"] = full_bubble_daily["变更日期"]
    full_bubble_daily = full_bubble_daily.sort_values("变更日期")

    full_bubble_mo = (full_bubble_daily
                      .groupby(["ym", "涉及概念"])
                      .agg(
                          avg_close=("最新收盘", "mean"),
                          total_amount=("近一周成交额_万元", "sum"),
                          count=("code", "count"),
                          avg_pct=("近一周累计涨跌幅", "mean"),
                      )
                      .reset_index())

    # ── 用 Plotly 生成气泡图 HTML ──
    print("  🫧 生成简称变更气泡图（Plotly）…")
    abbr_bubble_day_html, abbr_bubble_mo_html = make_abbr_bubble_html(
        abbr_bubble_daily, abbr_bubble_mo)

    print("  🫧 生成全称变更气泡图（Plotly）…")
    full_bubble_day_html, full_bubble_mo_html = make_full_bubble_html(
        full_bubble_daily, full_bubble_mo)

    # ── JS 数据（Chart.js 部分）──
    kw_labels_js  = json.dumps(kw_cnt["方向词"].tolist(),       ensure_ascii=False)
    kw_counts_js  = json.dumps(kw_cnt["次数"].tolist())
    kw_avgs_js    = json.dumps([round(float(x),2) if pd.notna(x) else 0
                                for x in kw_cnt["平均近一周涨跌"]])

    ck_labels_js  = json.dumps(concept_kw["涉及概念"].tolist(), ensure_ascii=False)
    ck_counts_js  = json.dumps(concept_kw["次数"].tolist())
    ck_avgs_js    = json.dumps([round(float(x),2) if pd.notna(x) else 0
                                for x in concept_kw["平均近一周涨跌"]])

    # ── 辅助函数 ──
    def ds_stacked(df, col_list, color_dict):
        return json.dumps([{
            "label": c,
            "data":  df[c].tolist() if c in df.columns else [0]*len(df),
            "backgroundColor": color_dict.get(c, "#BDBDBD"),
            "stack": "total",
        } for c in col_list if c in df.columns], ensure_ascii=False)

    def make_table(df_t, max_rows=25):
        df_t = df_t.head(max_rows).copy()
        header = "".join(f"<th>{c}</th>" for c in df_t.columns)
        rows = ""
        for _, r in df_t.iterrows():
            cells = ""
            for col in df_t.columns:
                val = r[col]
                style = ""
                if "涨跌" in col:
                    try:
                        v = float(str(val).replace(",",""))
                        style = "color:#c53030;font-weight:600;" if v > 0 else (
                                "color:#276749;font-weight:600;" if v < 0 else "")
                        val = f"{v:+.2f}%"
                    except: pass
                if "日期" in col:
                    try: val = str(val)[:10]
                    except: pass
                cells += f'<td style="{style}">{val}</td>'
            rows += f"<tr>{cells}</tr>"
        return f"<table><thead><tr>{header}</tr></thead><tbody>{rows}</tbody></table>"

    def hist_data(series, bins=range(-25, 30, 5)):
        labels = [f"{b}~{b+5}%" for b in list(bins)[:-1]]
        cut = pd.cut(series, bins=list(bins), labels=labels, right=False)
        vc = cut.value_counts().sort_index()
        return labels, vc.tolist()

    hist_labels, hist_add = hist_data(st_add_perf)
    _,           hist_rm  = hist_data(st_rm_perf)
    _,           hist_act = hist_data(active_perf)

    # ══════════════════════════════════════════════
    # 气泡图切换 JS（Plotly 版本）
    # ══════════════════════════════════════════════
    # 提前把 Plotly HTML 注入（Plotly 的 div 是自包含的，不需要额外 JS 包裹）

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>深交所改名概念股分析 · {mkt_date}</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: 'PingFang SC','Microsoft YaHei',sans-serif; background: #f0f2f5; color: #1a202c; font-size: 14px; }}
.hdr {{ background: linear-gradient(135deg,#0d1b5e 0%,#1e3a8a 60%,#1d4ed8 100%); color: #fff; padding: 26px 44px 22px; }}
.hdr h1 {{ font-size: 21px; letter-spacing: .5px; font-weight: 700; }}
.hdr p {{ margin-top: 7px; opacity: .8; font-size: 12.5px; line-height: 1.6; }}
.wrap {{ max-width: 1360px; margin: 20px auto; padding: 0 18px; }}
/* KPI */
.kpi-grid {{ display: grid; grid-template-columns: repeat(5,1fr); gap: 12px; margin-bottom: 18px; }}
.kpi {{ background: #fff; border-radius: 10px; padding: 15px 18px; box-shadow: 0 1px 4px rgba(0,0,0,.07); }}
.kpi .lbl {{ font-size: 11px; color: #6b7280; margin-bottom: 5px; }}
.kpi .val {{ font-size: 26px; font-weight: 700; letter-spacing: -0.5px; }}
.kpi .sub {{ font-size: 11px; color: #9ca3af; margin-top: 3px; }}
.kpi.red .val {{ color: #b91c1c; }}
.kpi.green .val {{ color: #15803d; }}
.kpi.blue .val {{ color: #1e3a8a; }}
.kpi.orange .val {{ color: #c2410c; }}
/* 分区 */
.sec {{ background: #fff; border-radius: 10px; padding: 20px 22px; margin-bottom: 18px; box-shadow: 0 1px 4px rgba(0,0,0,.07); }}
.sec-title {{ font-size: 14.5px; font-weight: 700; color: #1e3a8a; border-left: 4px solid #3b82f6; padding-left: 10px; margin-bottom: 6px; }}
.sec-desc {{ font-size: 12px; color: #6b7280; margin-bottom: 14px; line-height: 1.65; padding-left: 14px; }}
.row2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
.ch {{ position: relative; height: 260px; }}
.ch-md {{ position: relative; height: 300px; }}
.ch-tall {{ position: relative; height: 360px; }}
.ch-label {{ font-size: 12px; font-weight: 600; color: #374151; margin-bottom: 8px; }}
/* 表格 */
.tbl-wrap {{ overflow-x: auto; }}
table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
thead tr {{ background: #eff6ff; color: #1e3a8a; }}
th {{ padding: 8px 10px; text-align: left; border-bottom: 2px solid #bfdbfe; white-space: nowrap; }}
td {{ padding: 7px 10px; border-bottom: 1px solid #e5e7eb; white-space: nowrap; max-width: 280px; overflow: hidden; text-overflow: ellipsis; }}
tbody tr:hover {{ background: #f8faff; }}
/* 标签 */
.tag {{ display: inline-block; padding: 2px 7px; border-radius: 8px; font-size: 11px; margin: 1px; }}
.tag-red {{ background: #fee2e2; color: #991b1b; }}
.tag-green {{ background: #dcfce7; color: #14532d; }}
.tag-blue {{ background: #dbeafe; color: #1e3a8a; }}
.badge {{ display: inline-block; padding: 3px 10px; border-radius: 8px; font-size: 12px; font-weight: 600; }}
.b-up {{ background: #fee2e2; color: #b91c1c; border: 1px solid #fecaca; }}
.b-dn {{ background: #dcfce7; color: #15803d; border: 1px solid #bbf7d0; }}
.b-flat {{ background: #f3f4f6; color: #6b7280; border: 1px solid #d1d5db; }}
.divider {{ height: 1px; background: #e5e7eb; margin: 12px 0; }}
/* 气泡图 Plotly 容器 */
.bubble-wrap {{ display: flex; gap: 6px; margin-bottom: 10px; }}
.bubble-tab {{ border: 1px solid #1565C0; background: #fff; color: #1565C0; border-radius: 4px; padding: 3px 14px; font-size: 12px; cursor: pointer; }}
.bubble-tab:hover {{ background: #E3F2FD; }}
.bubble-tab.active {{ background: #1565C0; color: #fff; }}
.plot-container {{ display: none; }}
.plot-container.active {{ display: block; }}
</style>
</head>
<body>
<div class="hdr">
  <h1>📊 深交所改名概念股分析报告</h1>
  <p>
    聚焦 2025–2026 年 · 已剔除 N/C 新股挂牌流转 · 近一周行情截至 {mkt_date}<br>
    简称变更细分：主动改名 / ST戴帽 / ST摘帽 / ST升降级 / 退市 ｜ 全称变更：概念植入 / 去旧概念 / 品牌重塑
  </p>
</div>

<div class="wrap">

<!-- KPI -->
<div class="kpi-grid">
  <div class="kpi blue"><div class="lbl">2025起 主动改名（次）</div><div class="val">{n_active_2025}</div><div class="sub">不含新股N/C流转</div></div>
  <div class="kpi red"><div class="lbl">2025起 ST新增戴帽</div><div class="val">{n_st_add}</div><div class="sub">含 →ST 和 →*ST</div></div>
  <div class="kpi green"><div class="lbl">2025起 ST摘帽</div><div class="val">{n_st_remove}</div><div class="sub">ST/\*ST → 正常</div></div>
  <div class="kpi orange"><div class="lbl">2025起 ST升级→\*ST</div><div class="val">{n_st_up}</div><div class="sub">风险加深信号</div></div>
  <div class="kpi blue"><div class="lbl">2025起 全称概念植入</div><div class="val">{n_full_concept}</div><div class="sub">全称向热点方向靠拢</div></div>
</div>

<!-- 平均涨跌幅对比横幅 -->
<div class="sec" style="padding:14px 22px">
  <div style="display:flex;align-items:center;gap:28px;flex-wrap:wrap">
    <span style="font-size:12.5px;color:#6b7280;font-weight:600">近一周平均涨跌幅对比</span>
    <span>ST戴帽组：<span class="badge {'b-up' if avg_add>=0 else 'b-dn'}">{avg_add:+.2f}%</span></span>
    <span>ST摘帽组：<span class="badge {'b-up' if avg_rm>=0 else 'b-dn'}">{avg_rm:+.2f}%</span></span>
    <span>主动改名组：<span class="badge {'b-up' if avg_act>=0 else 'b-dn'}">{avg_act:+.2f}%</span></span>
    <span>全市场均值：<span class="badge {'b-up' if avg_all>=0 else 'b-dn'}">{avg_all:+.2f}%</span></span>
  </div>
</div>

<!-- ① ST 动态监控 -->
<div class="sec">
  <div class="sec-title">① ST 动态监控（2023年至今月度趋势）</div>
  <div class="sec-desc">
    红色系 = 风险信号（戴帽/升级），绿色系 = 风险解除（摘帽），灰色 = 退市终止。<br>
    戴帽高峰往往与年报季（4月）、半年报季（8-9月）吻合；摘帽集中在业绩改善或处置完成后。
  </div>
  <div class="ch-tall"><canvas id="stMoChart"></canvas></div>
  <div class="divider"></div>
  <div class="row2" style="margin-top:14px">
    <div>
      <div class="ch-label">ST戴帽 vs 摘帽 vs 主动改名 — 近一周涨跌幅分布</div>
      <div class="ch-md"><canvas id="distChart"></canvas></div>
    </div>
    <div>
      <div class="ch-label">各类型近一周平均涨跌幅</div>
      <div class="ch-md"><canvas id="avgChart"></canvas></div>
    </div>
  </div>
</div>

<!-- ② 主动改名热点方向 -->
<div class="sec">
  <div class="sec-title">② 主动改名热点方向（2025–2026，从简称变化提取）</div>
  <div class="sec-desc">
    从变更后简称中识别行业方向词。「其他」=无明确行业词（多为品牌调整）。
    柱高=改名次数，折线=该方向公司近一周平均涨跌幅。
  </div>
  <div class="row2">
    <div class="ch-md"><canvas id="kwChart"></canvas></div>
    <div>
      <div class="ch-label" style="margin-bottom:12px">全称概念植入涉及方向（2025起）</div>
      <div class="ch-md"><canvas id="ckChart"></canvas></div>
    </div>
  </div>
</div>

<!-- ③ 全称变更月度趋势 -->
<div class="sec">
  <div class="sec-title">③ 全称变更方向月度趋势（2022–今）</div>
  <div class="sec-desc">
    蓝色柱 = 概念植入（向热点方向靠拢）｜橙色 = 去旧概念（剥离旧标签）｜灰色 = 品牌重塑
  </div>
  <div class="ch-md"><canvas id="fullMoChart"></canvas></div>
</div>

<!-- ④ 主动改名 Top 25 -->
<div class="sec">
  <div class="sec-title">④ 2025起 主动改名公司 — 近一周涨跌幅 Top 25</div>
  <div class="sec-desc">已剔除 ST 变更和新股 N/C 流转，保留真实战略/品牌/概念方向变更。</div>
  <div class="tbl-wrap">{make_table(top_active, 25)}</div>
</div>

<!-- ⑤ 全称概念植入 Top 20 -->
<div class="sec">
  <div class="sec-title">⑤ 2025起 全称「概念植入」变更 — 近一周涨跌幅 Top 20</div>
  <div class="sec-desc">全称变更后新增行业关键词（如：普通制造 → 智能制造/AI/新能源），代表主动向政策热点方向转型。</div>
  <div class="tbl-wrap">{make_table(top_concept, 20)}</div>
</div>

<!-- ⑥ ST 戴帽 / 摘帽 列表 -->
<div class="sec">
  <div class="sec-title">⑥ 2025起 ST 变更明细</div>
  <div class="row2">
    <div>
      <div class="ch-label" style="color:#b91c1c">🔴 近期 ST 新增戴帽（风险预警）</div>
      <div class="tbl-wrap">{make_table(st_recent_add, 20)}</div>
    </div>
    <div>
      <div class="ch-label" style="color:#15803d">🟢 近期 ST 摘帽（风险解除 / 关注修复行情）</div>
      <div class="tbl-wrap">{make_table(st_recent_rm, 20)}</div>
    </div>
  </div>
</div>

<!-- ⑦ 简称变更 × 股价气泡图（Plotly）-->
<div class="sec">
  <div class="sec-title">⑦ 简称变更 × 股价 × 成交额气泡图（2025起）</div>
  <div class="sec-desc">
    横轴 = 变更日期；纵轴 = 最新收盘价（元）；气泡大小 = 成交金额，颜色 = 变更类型。
    Plotly 交互：悬停查看详情，支持缩放/拖拽/下载。
  </div>
  <div class="bubble-wrap">
    <button class="bubble-tab active" id="tab-abbr-day" onclick="showAbbrPlot('day')">日视图</button>
    <button class="bubble-tab" id="tab-abbr-mo" onclick="showAbbrPlot('month')">月视图</button>
  </div>
  <div id="abbr-bubble-day" class="plot-container active">{abbr_bubble_day_html}</div>
  <div id="abbr-bubble-month" class="plot-container">{abbr_bubble_mo_html}</div>
</div>

<!-- ⑧ 全称变更 × 股价气泡图（Plotly）-->
<div class="sec">
  <div class="sec-title">⑧ 全称变更 × 股价 × 成交额气泡图（2025起）</div>
  <div class="sec-desc">
    横轴 = 变更日期；纵轴 = 最新收盘价（元）；气泡大小 = 成交金额，颜色 = 概念方向。
    Plotly 交互：悬停查看详情，支持缩放/拖拽/下载。
  </div>
  <div class="bubble-wrap">
    <button class="bubble-tab active" id="tab-full-day" onclick="showFullPlot('day')">日视图</button>
    <button class="bubble-tab" id="tab-full-mo" onclick="showFullPlot('month')">月视图</button>
  </div>
  <div id="full-bubble-day" class="plot-container active">{full_bubble_day_html}</div>
  <div id="full-bubble-month" class="plot-container">{full_bubble_mo_html}</div>
</div>

</div><!-- /wrap -->

<script>
Chart.defaults.font.family = "'PingFang SC','Microsoft YaHei',sans-serif";
Chart.defaults.font.size = 11;

// ① ST月度堆叠柱
new Chart('stMoChart', {{
  type:'bar',
  data:{{
    labels: {json.dumps(st_mo_labels)},
    datasets: {ds_stacked(st_mo, ST_SUBTYPES, ST_COLORS)}
  }},
  options:{{
    responsive:true, maintainAspectRatio:false,
    plugins:{{legend:{{position:'bottom',labels:{{boxWidth:10,font:{{size:10}}}}}}}},
    scales:{{
      x:{{stacked:true,ticks:{{maxRotation:60,font:{{size:9}}}}}},
      y:{{stacked:true,title:{{display:true,text:'变更次数'}}}}
    }}
  }}
}});

// 分布图
const histLabels = {json.dumps(hist_labels)};
new Chart('distChart', {{
  type:'bar',
  data:{{
    labels: histLabels,
    datasets:[
      {{label:'ST戴帽组',   data:{json.dumps(hist_add)},  backgroundColor:'rgba(185,28,28,0.75)'}},
      {{label:'ST摘帽组',   data:{json.dumps(hist_rm)},   backgroundColor:'rgba(21,128,61,0.75)'}},
      {{label:'主动改名组', data:{json.dumps(hist_act)},  backgroundColor:'rgba(30,58,138,0.65)'}},
    ]
  }},
  options:{{
    responsive:true,maintainAspectRatio:false,
    plugins:{{legend:{{position:'top'}}}},
    scales:{{y:{{title:{{display:true,text:'公司数量'}}}}}}
  }}
}});

// 均值对比
const avgLabels = ['ST戴帽组','ST摘帽组','主动改名组','全市场'];
const avgVals   = [{avg_add},{avg_rm},{avg_act},{avg_all}];
new Chart('avgChart', {{
  type:'bar',
  data:{{
    labels: avgLabels,
    datasets:[{{
      label:'近一周平均涨跌幅(%)',
      data: avgVals,
      backgroundColor: avgVals.map(v => v>=0 ? 'rgba(185,28,28,0.8)' : 'rgba(21,128,61,0.8)')
    }}]
  }},
  options:{{
    responsive:true,maintainAspectRatio:false,
    plugins:{{legend:{{display:false}}}},
    scales:{{y:{{title:{{display:true,text:'%'}}}}}}
  }}
}});

// 主动改名关键词
const kwLabels = {kw_labels_js};
const kwCounts = {kw_counts_js};
const kwAvgs   = {kw_avgs_js};
new Chart('kwChart', {{
  type:'bar',
  data:{{
    labels: kwLabels,
    datasets:[
      {{type:'bar', label:'改名次数', data:kwCounts, backgroundColor:'rgba(30,58,138,0.75)', yAxisID:'y'}},
      {{type:'line', label:'平均涨跌幅', data:kwAvgs,
        borderColor:'#e65100', backgroundColor:'transparent',
        pointBackgroundColor: kwAvgs.map(v=>v>=0?'#c53030':'#15803d'),
        yAxisID:'y1', tension:.3, pointRadius:5}}
    ]
  }},
  options:{{
    responsive:true,maintainAspectRatio:false,
    plugins:{{legend:{{position:'top'}}}},
    scales:{{
      y:{{title:{{display:true,text:'次数'}},position:'left'}},
      y1:{{title:{{display:true,text:'涨跌幅%'}},position:'right',grid:{{drawOnChartArea:false}}}}
    }}
  }}
}});

// 全称概念植入
const ckLabels = {ck_labels_js};
const ckCounts = {ck_counts_js};
const ckAvgs   = {ck_avgs_js};
new Chart('ckChart', {{
  type:'bar',
  data:{{
    labels: ckLabels,
    datasets:[
      {{type:'bar', label:'植入次数', data:ckCounts, backgroundColor:'rgba(30,58,138,0.75)', yAxisID:'y'}},
      {{type:'line', label:'平均涨跌幅', data:ckAvgs,
        borderColor:'#e65100', backgroundColor:'transparent',
        pointBackgroundColor: ckAvgs.map(v=>v>=0?'#c53030':'#15803d'),
        yAxisID:'y1', tension:.3, pointRadius:5}}
    ]
  }},
  options:{{
    responsive:true,maintainAspectRatio:false,
    plugins:{{legend:{{position:'top'}}}},
    scales:{{
      y:{{title:{{display:true,text:'次数'}},position:'left'}},
      y1:{{title:{{display:true,text:'涨跌幅%'}},position:'right',grid:{{drawOnChartArea:false}}}}
    }}
  }}
}});

// 全称变更月度
new Chart('fullMoChart', {{
  type:'bar',
  data:{{
    labels: {json.dumps(full_mo_labels)},
    datasets: {ds_stacked(full_mo, ['概念植入','去旧概念','品牌重塑'], FULL_DIR_COLORS)}
  }},
  options:{{
    responsive:true,maintainAspectRatio:false,
    plugins:{{legend:{{position:'top'}}}},
    scales:{{
      x:{{stacked:true,ticks:{{maxRotation:60,font:{{size:9}}}}}},
      y:{{stacked:true,title:{{display:true,text:'变更次数'}}}}
    }}
  }}
}});

// ══════════════════════════════════════════════
// Plotly 气泡图切换（纯 CSS + 极简 JS）
// ══════════════════════════════════════════════
function showAbbrPlot(mode) {{
  document.getElementById('tab-abbr-day').classList.toggle('active', mode === 'day');
  document.getElementById('tab-abbr-mo').classList.toggle('active', mode === 'month');
  document.getElementById('abbr-bubble-day').classList.toggle('active', mode === 'day');
  document.getElementById('abbr-bubble-month').classList.toggle('active', mode === 'month');
}}

function showFullPlot(mode) {{
  document.getElementById('tab-full-day').classList.toggle('active', mode === 'day');
  document.getElementById('tab-full-mo').classList.toggle('active', mode === 'month');
  document.getElementById('full-bubble-day').classList.toggle('active', mode === 'day');
  document.getElementById('full-bubble-month').classList.toggle('active', mode === 'month');
}}
</script>
</body>
</html>"""

    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✅ HTML 报告已输出: {out}")


# ─────────────────────────────────────────────
# 入口
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("📥 加载数据…")
    abbr_ev, full_ev, mkt_agg, lst_base, latest_day = build_events()

    abbr_valid = abbr_ev[abbr_ev["大类"] != "新股流转"]
    abbr_2025  = abbr_valid[abbr_valid["year"] >= 2025]
    full_2025  = full_ev[full_ev["year"] >= 2025]

    print(f"\n📊 简称变更细分（2025–2026）:")
    print(abbr_2025.groupby(["大类","细分"]).size().to_string())

    print(f"\n📊 全称变更方向（2025–2026）:")
    print(full_2025.groupby(["变更方向","涉及概念"]).size()
          .sort_values(ascending=False).head(20).to_string())

    print("\n💾 输出 Excel…")
    export_excel(abbr_ev, full_ev, "分析结果.xlsx")

    print("\n🌐 生成 HTML 报告…")
    build_html(abbr_ev, full_ev, latest_day, "报告.html")

    print("\n✅ 全部完成！")
