#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

ETF/LOF基金周度画像报告生成器

生成可视化的周度画像报告和策略建议

"""


import pandas as pd

import numpy as np

import matplotlib.pyplot as plt

import matplotlib.font_manager as fm

from matplotlib.patches import Rectangle

import seaborn as sns

from datetime import datetime, timedelta

from typing import Dict, List, Optional

from reportlab.lib import colors

from reportlab.lib.pagesizes import A4

from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from reportlab.lib.units import cm

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

from reportlab.pdfbase import pdfmetrics

from reportlab.pdfbase.ttfonts import TTFont

import warnings

warnings.filterwarnings('ignore')


# 设置中文字体

plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']

plt.rcParams['axes.unicode_minus'] = False



class WeeklyReportGenerator:

    """周度画像报告生成器"""


    def __init__(self, output_dir: str = '/workspace/reports'):

        self.output_dir = output_dir

        self.styles = self._setup_styles()


    def _setup_styles(self) -> Dict:

        """设置样式"""

        styles = getSampleStyleSheet()


        # 添加自定义样式

        styles.add(ParagraphStyle(

            name='ChineseTitle',

            fontName='Helvetica-Bold',

            fontSize=18,

            alignment=1,

            spaceAfter=12

        ))


        styles.add(ParagraphStyle(

            name='ChineseHeading',

            fontName='Helvetica-Bold',

            fontSize=14,

            spaceBefore=12,

            spaceAfter=6

        ))


        styles.add(ParagraphStyle(

            name='ChineseBody',

            fontName='Helvetica',

            fontSize=10,

            spaceBefore=6,

            spaceAfter=6

        ))


        return styles


    def generate_weekly_report(

        self,

        features_df: pd.DataFrame,

        labels_df: pd.DataFrame,

        opportunities_df: pd.DataFrame = None,

        recommendations: List = None,

        week_start: datetime = None,

        week_end: datetime = None

    ) -> str:

        """

        生成周度画像报告


        Args:

            features_df: 特征数据

            labels_df: 标签数据

            opportunities_df: 投资机会数据

            recommendations: 策略推荐列表

            week_start: 周开始日期

            week_end: 周结束日期


        Returns:

            报告文件路径

        """

        if week_end is None:

            week_end = datetime.now()

        if week_start is None:

            week_start = week_end - timedelta(days=7)


        # 创建PDF文档

        filename = f"/workspace/reports/ETF周度画像报告_{week_end.strftime('%Y%m%d')}.pdf"

        doc = SimpleDocTemplate(filename, pagesize=A4)


        # 构建报告内容

        story = []


        # 标题

        story.append(Paragraph(

            f"ETF/LOF基金周度画像报告",

            self.styles['ChineseTitle']

        ))

        story.append(Paragraph(

            f"报告期：{week_start.strftime('%Y-%m-%d')} 至 {week_end.strftime('%Y-%m-%d')}",

            self.styles['ChineseBody']

        ))

        story.append(Spacer(1, 0.5*cm))


        # 市场概况

        story.append(self._generate_market_overview(features_df))


        # 基金画像

        story.append(self._generate_fund_profiles(features_df, labels_df))


        # 投资机会

        if opportunities_df is not None and len(opportunities_df) > 0:

            story.append(self._generate_opportunities_section(opportunities_df))


        # 策略建议

        if recommendations is not None and len(recommendations) > 0:

            story.append(self._generate_strategy_recommendations(recommendations))


        # 生成PDF

        doc.build(story)


        return filename


    def _generate_market_overview(self, features_df: pd.DataFrame) -> Paragraph:

        """生成市场概况"""

        overview_text = f"""

        <b>一、市场概况</b><br/><br/>

        本周共分析 {len(features_df)} 只ETF/LOF基金。<br/><br/>

        整体表现：<br/>

        - 平均周涨幅：{features_df['周累计涨跌幅'].mean():.2f}%<br/>

        - 平均波动率：{features_df['周波动率'].mean()*100:.2f}%（年化）<br/>

        - 上涨基金数量：{len(features_df[features_df['周累计涨跌幅'] > 0])} 只<br/>

        - 下跌基金数量：{len(features_df[features_df['周累计涨跌幅'] < 0])} 只<br/>

        """

        return Paragraph(overview_text, self.styles['ChineseBody'])


    def _generate_fund_profiles(

        self,

        features_df: pd.DataFrame,

        labels_df: pd.DataFrame

    ) -> Paragraph:

        """生成基金画像部分"""

        # 合并特征和标签

        if labels_df is not None:

            merged_df = features_df.merge(labels_df, on='基金代码', how='left')

        else:

            merged_df = features_df.copy()


        # 按周累计涨跌幅排序

        top_performers = merged_df.nlargest(5, '周累计涨跌幅')

        bottom_performers = merged_df.nsmallest(5, '周累计涨跌幅')


        profile_text = f"""

        <b>二、基金画像分析</b><br/><br/>

        <b>表现最佳的5只基金：</b><br/>

        """

        for idx, row in top_performers.iterrows():

            profile_text += f"- {row['基金代码']}: 周涨幅 {row['周累计涨跌幅']:.2f}%, 趋势: {row.get('趋势分类', 'N/A')}<br/>"


        profile_text += f"<br/><b>表现最差的5只基金：</b><br/>"

        for idx, row in bottom_performers.iterrows():

            profile_text += f"- {row['基金代码']}: 周涨幅 {row['周累计涨跌幅']:.2f}%, 趋势: {row.get('趋势分类', 'N/A')}<br/>"


        return Paragraph(profile_text, self.styles['ChineseBody'])


    def _generate_opportunities_section(

        self,

        opportunities_df: pd.DataFrame

    ) -> Paragraph:

        """生成投资机会部分"""

        opp_text = "<b>三、投资机会识别</b><br/><br/>"


        for opp_type in opportunities_df['机会类型'].unique():

            type_opps = opportunities_df[opportunities_df['机会类型'] == opp_type]

            opp_text += f"<b>{opp_type}：</b><br/>"


            for idx, row in type_opps.head(3).iterrows():

                opp_text += f"- {row['基金代码']}: 强度 {row['机会强度']:.2f}, 建议: {row['建议操作']}<br/>"

            opp_text += "<br/>"


        return Paragraph(opp_text, self.styles['ChineseBody'])


    def _generate_strategy_recommendations(

        self,

        recommendations: List

    ) -> Paragraph:

        """生成策略建议部分"""

        strategy_text = "<b>四、策略建议</b><br/><br/>"


        for rec in recommendations[:3]:  # 最多展示3个策略

            strategy_text += f"<b>{rec.strategy_name}：</b><br/>"

            strategy_text += f"- 策略类型：{rec.strategy_type}<br/>"

            strategy_text += f"- 推荐基金：{', '.join(rec.target_funds[:3])}<br/>"

            strategy_text += f"- 预期收益：{rec.expected_return}<br/>"

            strategy_text += f"- 风险等级：{rec.risk_level}<br/>"

            strategy_text += f"- 持有周期：{rec.holding_period}<br/>"

            strategy_text += f"- 投资逻辑：{rec.investment_logic}<br/>"

            strategy_text += "<br/>"


        return Paragraph(strategy_text, self.styles['ChineseBody'])


    def generate_visualization(

        self,

        features_df: pd.DataFrame,

        output_path: str = None

    ) -> str:

        """

        生成可视化图表


        Args:

            features_df: 特征数据

            output_path: 输出路径


        Returns:

            图表文件路径

        """

        if output_path is None:

            output_path = '/workspace/reports/visualization.png'


        fig, axes = plt.subplots(2, 2, figsize=(14, 10))


        # 1. 涨跌幅分布

        ax1 = axes[0, 0]

        ax1.hist(features_df['周累计涨跌幅'], bins=20, color='steelblue', alpha=0.7, edgecolor='black')

        ax1.axvline(x=0, color='red', linestyle='--', linewidth=2)

        ax1.set_title('周涨跌幅分布', fontsize=12, fontweight='bold')

        ax1.set_xlabel('涨跌幅 (%)')

        ax1.set_ylabel('基金数量')


        # 2. 波动率vs涨跌幅散点图

        ax2 = axes[0, 1]

        scatter = ax2.scatter(

            features_df['周波动率'] * 100,

            features_df['周累计涨跌幅'],

            c=features_df['趋势强度'],

            cmap='RdYlGn',

            alpha=0.6,

            s=50

        )

        ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)

        ax2.set_title('波动率 vs 涨跌幅', fontsize=12, fontweight='bold')

        ax2.set_xlabel('波动率 (% 年化)')

        ax2.set_ylabel('周涨跌幅 (%)')

        plt.colorbar(scatter, ax=ax2, label='趋势强度')


        # 3. 趋势分类统计

        ax3 = axes[1, 0]

        trend_counts = features_df['趋势分类'].value_counts()

        colors_trend = ['#2ecc71' if '上涨' in t else '#e74c3c' if '下跌' in t else '#95a5a6'

                       for t in trend_counts.index]

        ax3.bar(range(len(trend_counts)), trend_counts.values, color=colors_trend, alpha=0.8)

        ax3.set_xticks(range(len(trend_counts)))

        ax3.set_xticklabels(trend_counts.index, rotation=45, ha='right')

        ax3.set_title('趋势分类分布', fontsize=12, fontweight='bold')

        ax3.set_ylabel('基金数量')


        # 4. 风险等级分布

        ax4 = axes[1, 1]

        risk_counts = features_df['风险等级'].value_counts()

        colors_risk = ['#e74c3c', '#f39c12', '#27ae60']

        ax4.pie(

            risk_counts.values,

            labels=risk_counts.index,

            colors=colors_risk[:len(risk_counts)],

            autopct='%1.1f%%',

            startangle=90

        )

        ax4.set_title('风险等级分布', fontsize=12, fontweight='bold')


        plt.tight_layout()

        plt.savefig(output_path, dpi=150, bbox_inches='tight')

        plt.close()


        return output_path


    def generate_html_report(

        self,

        features_df: pd.DataFrame,

        labels_df: pd.DataFrame,

        opportunities_df: pd.DataFrame = None,

        recommendations: List = None,

        week_start: datetime = None,

        week_end: datetime = None

    ) -> str:

        """

        生成HTML格式报告


        Args:

            features_df: 特征数据

            labels_df: 标签数据

            opportunities_df: 投资机会数据

            recommendations: 策略推荐列表

            week_start: 周开始日期

            week_end: 周结束日期


        Returns:

            HTML报告文件路径

        """

        if week_end is None:

            week_end = datetime.now()

        if week_start is None:

            week_start = week_end - timedelta(days=7)


        # 生成可视化图表

        viz_path = self.generate_visualization(features_df)


        # HTML模板

        html_content = f"""

<!DOCTYPE html>

<html lang="zh-CN">

<head>

    <meta charset="UTF-8">

    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>ETF/LOF基金周度画像报告</title>

    <style>

        body {{

            font-family: 'Microsoft YaHei', Arial, sans-serif;

            margin: 0;

            padding: 20px;

            background-color: #f5f5f5;

        }}

        .container {{

            max-width: 1200px;

            margin: 0 auto;

            background-color: white;

            padding: 30px;

            border-radius: 10px;

            box-shadow: 0 2px 10px rgba(0,0,0,0.1);

        }}

        h1 {{

            color: #2c3e50;

            text-align: center;

            border-bottom: 3px solid #3498db;

            padding-bottom: 15px;

        }}

        h2 {{

            color: #34495e;

            border-left: 4px solid #3498db;

            padding-left: 10px;

            margin-top: 30px;

        }}

        .report-date {{

            text-align: center;

            color: #7f8c8d;

            margin-bottom: 30px;

        }}

        .metric-box {{

            display: inline-block;

            width: 22%;

            margin: 1%;

            padding: 15px;

            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);

            color: white;

            border-radius: 8px;

            text-align: center;

        }}

        .metric-value {{

            font-size: 24px;

            font-weight: bold;

        }}

        .metric-label {{

            font-size: 12px;

            margin-top: 5px;

        }}

        table {{

            width: 100%;

            border-collapse: collapse;

            margin: 20px 0;

        }}

        th, td {{

            border: 1px solid #ddd;

            padding: 12px;

            text-align: left;

        }}

        th {{

            background-color: #3498db;

            color: white;

        }}

        tr:nth-child(even) {{

            background-color: #f2f2f2;

        }}

        .positive {{

            color: #27ae60;

            font-weight: bold;

        }}

        .negative {{

            color: #e74c3c;

            font-weight: bold;

        }}

        .opportunity-card {{

            background-color: #ecf0f1;

            padding: 15px;

            margin: 10px 0;

            border-radius: 5px;

            border-left: 4px solid #3498db;

        }}

        .strategy-box {{

            background-color: #e8f5e9;

            padding: 20px;

            margin: 15px 0;

            border-radius: 8px;

            border: 1px solid #4caf50;

        }}

        .warning {{

            background-color: #fff3cd;

            border-left: 4px solid #ffc107;

            padding: 10px;

            margin: 10px 0;

        }}

        .visualization {{

            text-align: center;

            margin: 30px 0;

        }}

        .visualization img {{

            max-width: 100%;

            border-radius: 8px;

            box-shadow: 0 2px 8px rgba(0,0,0,0.1);

        }}

    </style>

</head>

<body>

    <div class="container">

        <h1>ETF/LOF基金周度画像报告</h1>

        <div class="report-date">

            报告期：{week_start.strftime('%Y-%m-%d')} 至 {week_end.strftime('%Y-%m-%d')}

        </div>


        <h2>一、市场概况</h2>

        <div class="metrics">

            <div class="metric-box">

                <div class="metric-value">{len(features_df)}</div>

                <div class="metric-label">分析基金数量</div>

            </div>

            <div class="metric-box">

                <div class="metric-value">{features_df['周累计涨跌幅'].mean():.2f}%</div>

                <div class="metric-label">平均周涨幅</div>

            </div>

            <div class="metric-box">

                <div class="metric-value">{features_df['周波动率'].mean()*100:.1f}%</div>

                <div class="metric-label">平均波动率</div>

            </div>

            <div class="metric-box">

                <div class="metric-value">{len(features_df[features_df['周累计涨跌幅'] > 0])}</div>

                <div class="metric-label">上涨基金数</div>

            </div>

        </div>


        <div class="visualization">

            <img src="visualization.png" alt="数据可视化">

        </div>


        <h2>二、基金画像分析</h2>

        {self._generate_fund_table_html(features_df, labels_df)}


        <h2>三、投资机会识别</h2>

        {self._generate_opportunities_html(opportunities_df) if opportunities_df is not None else '<p>暂无投资机会</p>'}


        <h2>四、策略建议</h2>

        {self._generate_strategies_html(recommendations) if recommendations is not None else '<p>暂无策略建议</p>'}


        <div class="warning">

            <strong>风险提示：</strong>本报告仅供参考，不构成投资建议。投资有风险，入市需谨慎。

        </div>


        <div style="text-align: center; margin-top: 40px; color: #95a5a6; font-size: 12px;">

            报告生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

        </div>

    </div>

</body>

</html>

        """


        # 保存HTML文件

        html_path = f"/workspace/reports/ETF周度画像报告_{week_end.strftime('%Y%m%d')}.html"

        with open(html_path, 'w', encoding='utf-8') as f:

            f.write(html_content)


        return html_path


    def _generate_fund_table_html(

        self,

        features_df: pd.DataFrame,

        labels_df: pd.DataFrame

    ) -> str:

        """生成基金表格HTML"""

        if labels_df is not None and len(labels_df) > 0:

            merged_df = features_df.merge(labels_df, on='基金代码', how='left')

        else:

            merged_df = features_df.copy()


        # 检查是否有数据

        if len(merged_df) == 0:

            return "<p>暂无数据</p>"


        # 排序

        sort_col = '周累计涨跌幅' if '周累计涨跌幅' in merged_df.columns else merged_df.columns[0]

        sorted_df = merged_df.sort_values(sort_col, ascending=False)


        html = """

        <table>

            <tr>

                <th>基金代码</th>

                <th>周涨跌幅</th>

                <th>波动率</th>

                <th>趋势分类</th>

                <th>风险等级</th>

            </tr>

        """


        for idx, row in sorted_df.head(20).iterrows():

            weekly_change = row.get('周累计涨跌幅', 0)

            change_class = 'positive' if weekly_change > 0 else 'negative'

            weekly_vol = row.get('周波动率', 0)

            html += f"""

            <tr>

                <td>{row.get('基金代码', 'N/A')}</td>

                <td class="{change_class}">{weekly_change:.2f}%</td>

                <td>{weekly_vol*100:.1f}%</td>

                <td>{row.get('趋势分类', 'N/A')}</td>

                <td>{row.get('风险等级', 'N/A')}</td>

            </tr>

            """


        html += "</table>"

        return html


    def _generate_opportunities_html(self, opportunities_df: pd.DataFrame) -> str:

        """生成投资机会HTML"""

        # 检查数据是否为空

        if opportunities_df is None or len(opportunities_df) == 0:

            return "<p>暂无投资机会</p>"


        # 检查必需列是否存在

        if '机会类型' not in opportunities_df.columns:

            return "<p>数据格式不正确</p>"


        html = ""


        for opp_type in opportunities_df['机会类型'].unique():

            type_opps = opportunities_df[opportunities_df['机会类型'] == opp_type]

            html += f"<h3>{opp_type}</h3>"


            for idx, row in type_opps.head(5).iterrows():

                html += f"""

                <div class="opportunity-card">

                    <strong>{row.get('基金代码', 'N/A')}</strong><br>

                    机会强度: {row.get('机会强度', 0):.2f}<br>

                    建议操作: {row.get('建议操作', 'N/A')}<br>

                    风险提示: {row.get('风险提示', 'N/A')}

                </div>

                """


        return html


    def _generate_strategies_html(self, recommendations: List) -> str:

        """生成策略建议HTML"""

        html = ""


        for rec in recommendations[:5]:

            html += f"""

            <div class="strategy-box">

                <h3>{rec.strategy_name}</h3>

                <p><strong>策略类型：</strong>{rec.strategy_type}</p>

                <p><strong>推荐基金：</strong>{', '.join(rec.target_funds[:5])}</p>

                <p><strong>权重配置：</strong>{', '.join([f'{w:.1%}' for w in rec.weights[:5]])}</p>

                <p><strong>预期收益：</strong>{rec.expected_return}</p>

                <p><strong>风险等级：</strong>{rec.risk_level}</p>

                <p><strong>持有周期：</strong>{rec.holding_period}</p>

                <p><strong>投资逻辑：</strong>{rec.investment_logic}</p>

                <p><strong>风险提示：</strong>{', '.join(rec.risk_warnings)}</p>

            </div>

            """


        return html



def main():

    """测试代码"""

    from feature_calculator import FeatureCalculator

    from strategy_engine import StrategyEngine, InvestmentGoal, RiskTolerance


    # 创建测试数据

    np.random.seed(42)


    dates = pd.date_range('2025-01-20', periods=5, freq='B')

    codes = ['510050', '159915', '510300', '159919', '510500', '512480', '518880', '159929', '159825', '515050']


    data = []

    for code in codes:

        base_price = np.random.uniform(2, 5)

        for i, date in enumerate(dates):

            daily_change = np.random.uniform(-0.03, 0.03)

            base_price = base_price * (1 + daily_change)


            high = base_price * (1 + np.random.uniform(0, 0.02))

            low = base_price * (1 - np.random.uniform(0, 0.02))

            volume = np.random.uniform(100, 1000)


            data.append({

                '交易日期': date,

                '基金代码': code,

                '开盘价': base_price,

                '最高价': high,

                '最低价': low,

                '收盘价': base_price,

                '成交量': volume,

                '成交额': volume * base_price,

                '涨跌幅': daily_change * 100

            })


    df = pd.DataFrame(data)


    # 计算特征

    calculator = FeatureCalculator()

    features_df = calculator.calculate_all_features(df)


    # 生成标签

    from feature_calculator import WeeklyLabelGenerator

    label_generator = WeeklyLabelGenerator()

    labels_df = label_generator.generate_labels(features_df)


    # 识别机会

    engine = StrategyEngine()

    opportunities_df = engine.identify_opportunities(features_df, labels_df)


    # 推荐策略

    recommendations = engine.recommend_strategy(

        features_df,

        InvestmentGoal.GROWTH,

        RiskTolerance.HIGH,

        100000

    )


    # 生成报告

    report_gen = WeeklyReportGenerator()


    week_start = dates[0]

    week_end = dates[-1]


    # 生成HTML报告

    html_path = report_gen.generate_html_report(

        features_df,

        labels_df,

        opportunities_df,

        recommendations,

        week_start,

        week_end

    )


    print(f"\nHTML报告已生成: {html_path}")


    # 生成PDF报告

    try:

        pdf_path = report_gen.generate_weekly_report(

            features_df,

            labels_df,

            opportunities_df,

            recommendations,

            week_start,

            week_end

        )

        print(f"PDF报告已生成: {pdf_path}")

    except Exception as e:

        print(f"PDF报告生成失败: {e}")



if __name__ == '__main__':

    main()