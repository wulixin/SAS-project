"""
update.py — 定期更新四个数据文件并重新生成分析报告
=========================================================
用法：
    python3 update.py              # 更新数据 + 重新生成报告
    python3 update.py --report-only  # 不更新数据，只重新生成报告

数据来源说明：
  - 股票行情.xlsx   ← 深交所每日行情（近一周）
  - 简称变更.xlsx   ← 深交所上市公司简称变更公告
  - 全称变更.xlsx   ← 深交所上市公司全称变更公告
  - A股列表.xlsx    ← 深交所 A 股列表（静态，变化不大）

如果你通过 Tushare / Wind / 东方财富 获取数据，
请在下方 fetch_* 函数中替换为对应接口。

当前默认策略：
  - 若已有本地文件，则尝试从深交所官网下载最新版覆盖
  - 下载失败时保留旧文件并提示
"""

import argparse
import os
import sys
import shutil
import datetime
import requests
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARCHIVE_DIR = os.path.join(BASE_DIR, "archive")

# ─────────────────────────────────────────────
# 深交所数据下载（官方披露 Excel）
# 如无法使用，可手动替换为 Tushare / Wind
# ─────────────────────────────────────────────

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36",
    "Referer": "https://www.szse.cn/",
}

def download_file(url, dest, timeout=30):
    """下载文件到 dest，成功返回 True"""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        if resp.status_code == 200 and len(resp.content) > 1000:
            with open(dest, "wb") as f:
                f.write(resp.content)
            return True
        print(f"  ⚠️  下载返回 {resp.status_code}（内容太小），跳过")
    except Exception as e:
        print(f"  ⚠️  下载失败: {e}")
    return False


def archive_old(filename):
    """备份旧文件到 archive/ 目录"""
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    src = os.path.join(BASE_DIR, filename)
    if os.path.exists(src):
        today = datetime.date.today().strftime("%Y%m%d")
        dst = os.path.join(ARCHIVE_DIR, f"{today}_{filename}")
        shutil.copy2(src, dst)
        print(f"  📦 已备份旧文件: archive/{today}_{filename}")


# ── 深交所官网下载链接（可能随版本更新，如失效请手动替换）──

SZSE_URLS = {
    # 上市公司基本信息（含 A 股列表、简称、全称等）
    "A股列表.xlsx": "https://www.szse.cn/api/report/ShowReport?SHOWTYPE=xlsx&CATALOGID=1110&TABKEY=tab1",
    "简称变更.xlsx": "https://www.szse.cn/api/report/ShowReport?SHOWTYPE=xlsx&CATALOGID=1110x&TABKEY=tab1",
    "全称变更.xlsx": "https://www.szse.cn/api/report/ShowReport?SHOWTYPE=xlsx&CATALOGID=1110x&TABKEY=tab2",
}

# 行情数据：深交所没有直接提供历史行情 Excel
# 如有 Tushare token 可在此填入
TUSHARE_TOKEN = ""  # 填入你的 token，留空则跳过


def fetch_market_data_tushare():
    """通过 Tushare 获取近 5 个交易日深交所行情"""
    if not TUSHARE_TOKEN:
        print("  ℹ️  未配置 Tushare Token，跳过行情数据更新")
        print("     如需自动更新行情，请在 update.py 中设置 TUSHARE_TOKEN")
        return False
    try:
        import tushare as ts
        ts.set_token(TUSHARE_TOKEN)
        pro = ts.pro_api()
        import pandas as pd

        # 获取最近 5 个交易日
        today = datetime.date.today().strftime("%Y%m%d")
        cal = pro.trade_cal(exchange="SZSE", end_date=today, is_open="1")
        trade_dates = cal.sort_values("cal_date", ascending=False).head(5)["cal_date"].tolist()

        rows = []
        for d in trade_dates:
            df_d = pro.daily(trade_date=d, market="SZ")  # 深交所
            rows.append(df_d)

        import pandas as pd
        all_df = pd.concat(rows)
        # 映射到本地格式
        all_df = all_df.rename(columns={
            "trade_date": "交易日期",
            "ts_code": "证券代码",
            "name": "证券简称",
            "pre_close": "前收",
            "open": "开盘",
            "high": "最高",
            "low": "最低",
            "close": "今收",
            "pct_chg": "涨跌幅（%）",
            "vol": "成交量(万股)",
            "amount": "成交金额(万元)",
        })
        all_df.to_excel(os.path.join(BASE_DIR, "股票行情.xlsx"), index=False)
        print("  ✅ 行情数据已通过 Tushare 更新")
        return True
    except ImportError:
        print("  ⚠️  tushare 未安装，请 pip install tushare")
    except Exception as e:
        print(f"  ⚠️  Tushare 更新失败: {e}")
    return False


def fetch_szse_files():
    """尝试从深交所官网下载 A股列表、简称变更、全称变更"""
    print("\n🌐 尝试从深交所官网下载数据…")
    success = []
    for fname, url in SZSE_URLS.items():
        print(f"  → {fname} …", end=" ", flush=True)
        tmp = os.path.join(BASE_DIR, fname + ".tmp")
        if download_file(url, tmp):
            archive_old(fname)
            shutil.move(tmp, os.path.join(BASE_DIR, fname))
            print("✅")
            success.append(fname)
        else:
            if os.path.exists(tmp):
                os.remove(tmp)
            print("⚠️  保留旧版本")
    return success


def validate_excel(fpath, required_cols):
    """简单校验 Excel 是否包含必要列"""
    try:
        import pandas as pd
        df = pd.read_excel(fpath, nrows=2)
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            print(f"  ⚠️  {os.path.basename(fpath)} 缺少列: {missing}")
            return False
        return True
    except Exception as e:
        print(f"  ❌ 读取 {fpath} 失败: {e}")
        return False


# ─────────────────────────────────────────────
# 主更新流程
# ─────────────────────────────────────────────
def main(report_only=False):
    print(f"📅 当前时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}")

    if not report_only:
        fetch_szse_files()

        print("\n📈 更新行情数据…")
        if not fetch_market_data_tushare():
            print("  ℹ️  如需自动拉取行情，可集成 Tushare/AKShare，"
                  "也可手动覆盖 '股票行情.xlsx'")

    # 校验文件完整性
    print("\n🔍 校验本地文件…")
    checks = [
        ("股票行情.xlsx",  ["交易日期","证券代码","今收","涨跌幅（%）"]),
        ("简称变更.xlsx",  ["变更日期","证券代码","变更前简称","变更后简称"]),
        ("全称变更.xlsx",  ["变更日期","证券代码","变更前全称","变更后全称"]),
        ("A股列表.xlsx",   ["A股代码","A股简称","所属行业"]),
    ]
    ok = True
    for fname, cols in checks:
        fp = os.path.join(BASE_DIR, fname)
        if not os.path.exists(fp):
            print(f"  ❌ 缺少文件: {fname}")
            ok = False
        elif not validate_excel(fp, cols):
            ok = False
        else:
            print(f"  ✅ {fname}")

    if not ok:
        print("\n❌ 数据文件校验失败，请检查后重试")
        sys.exit(1)

    # 重新生成报告
    print("\n🔄 重新运行分析…")
    orig_dir = os.getcwd()
    os.chdir(BASE_DIR)
    try:
        import importlib, analyze
        importlib.reload(analyze)
        df, mkt, abbr, full = analyze.build_master()
        analyze.export_excel(df, abbr, full, "分析结果.xlsx")
        analyze.build_html(df, "报告.html")
    finally:
        os.chdir(orig_dir)

    print("\n🎉 更新完成！")
    print(f"   输出文件: {BASE_DIR}/分析结果.xlsx")
    print(f"   输出文件: {BASE_DIR}/报告.html")
    print(f"   历史备份: {ARCHIVE_DIR}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="定期更新改名概念股分析数据与报告")
    parser.add_argument("--report-only", action="store_true",
                        help="不更新源数据文件，只重新生成报告")
    args = parser.parse_args()
    main(report_only=args.report_only)
