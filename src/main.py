#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

ETF/LOF基金标签画像系统主程序

整合所有模块，提供完整的系统入口

"""


import pandas as pd

import numpy as np

import argparse

import sys

import os

from datetime import datetime, timedelta

from typing import Dict, List, Optional


# 添加模块路径

sys.path.insert(0, '/workspace/src')


from feature_calculator import FeatureCalculator, WeeklyLabelGenerator

from strategy_engine import StrategyEngine, PortfolioBuilder, InvestmentGoal, RiskTolerance

from report_generator import WeeklyReportGenerator



class ETFLabelingSystem:

    """ETF标签画像系统主类"""


    def __init__(self, config_dir: str = '/workspace/config'):

        self.config_dir = config_dir

        self.calculator = FeatureCalculator()

        self.label_generator = WeeklyLabelGenerator()

        self.strategy_engine = StrategyEngine()

        self.portfolio_builder = PortfolioBuilder()

        self.report_generator = WeeklyReportGenerator()


    def process_weekly_data(

        self,

        daily_quotes_df: pd.DataFrame,

        fund_info_df: pd.DataFrame = None

    ) -> Dict:

        """

        处理周度数据，生成完整画像


        Args:

            daily_quotes_df: 日行情数据

            fund_info_df: 基金基础信息（可选）


        Returns:

            处理结果字典

        """

        results = {}


        print("步骤1: 计算周度特征...")

        features_df = self.calculator.calculate_all_features(daily_quotes_df)

        results['features'] = features_df

        print(f"  - 成功计算 {len(features_df)} 只基金的特征")


        print("步骤2: 生成标签...")

        labels_df = self.label_generator.generate_labels(features_df, fund_info_df)

        results['labels'] = labels_df

        print(f"  - 成功生成标签")


        print("步骤3: 识别投资机会...")

        opportunities_df = self.strategy_engine.identify_opportunities(features_df, labels_df)

        results['opportunities'] = opportunities_df

        print(f"  - 识别到 {len(opportunities_df)} 个投资机会")


        results['success'] = True

        return results


    def recommend_strategies(

        self,

        features_df: pd.DataFrame,

        investment_goal: str = '成长型',

        risk_tolerance: str = '中',

        capital_amount: float = 100000

    ) -> List:

        """

        推荐投资策略


        Args:

            features_df: 特征数据

            investment_goal: 投资目标

            risk_tolerance: 风险承受能力

            capital_amount: 投资金额


        Returns:

            策略推荐列表

        """

        # 转换枚举

        goal_mapping = {

            '成长型': InvestmentGoal.GROWTH,

            '价值型': InvestmentGoal.VALUE,

            '平衡型': InvestmentGoal.BALANCED,

            '收益型': InvestmentGoal.INCOME,

            '保守型': InvestmentGoal.CONSERVATIVE

        }


        risk_mapping = {

            '高': RiskTolerance.HIGH,

            '中': RiskTolerance.MEDIUM,

            '低': RiskTolerance.LOW

        }


        goal = goal_mapping.get(investment_goal, InvestmentGoal.GROWTH)

        risk = risk_mapping.get(risk_tolerance, RiskTolerance.MEDIUM)


        recommendations = self.strategy_engine.recommend_strategy(

            features_df,

            goal,

            risk,

            capital_amount

        )


        return recommendations


    def build_portfolio(

        self,

        funds: List[str],

        features_df: pd.DataFrame,

        optimize: bool = False

    ) -> Dict:

        """

        构建投资组合


        Args:

            funds: 基金代码列表

            features_df: 特征数据

            optimize: 是否优化权重


        Returns:

            投资组合信息

        """

        if optimize:

            weights, opt_info = self.portfolio_builder.optimize_weights(

                funds, features_df

            )

        else:

            n = len(funds)

            weights = [1.0 / n] * n

            opt_info = {}


        portfolio = self.portfolio_builder.build_portfolio(

            funds, weights, features_df

        )


        portfolio['optimization_info'] = opt_info

        return portfolio


    def generate_reports(

        self,

        features_df: pd.DataFrame,

        labels_df: pd.DataFrame,

        opportunities_df: pd.DataFrame = None,

        recommendations: List = None,

        week_start: datetime = None,

        week_end: datetime = None,

        output_format: str = 'html'

    ) -> Dict[str, str]:

        """

        生成报告


        Args:

            features_df: 特征数据

            labels_df: 标签数据

            opportunities_df: 投资机会数据

            recommendations: 策略推荐列表

            week_start: 周开始日期

            week_end: 周结束日期

            output_format: 输出格式（html/pdf/both）


        Returns:

            报告文件路径字典

        """

        report_paths = {}


        if output_format in ['html', 'both']:

            html_path = self.report_generator.generate_html_report(

                features_df,

                labels_df,

                opportunities_df,

                recommendations,

                week_start,

                week_end

            )

            report_paths['html'] = html_path


        if output_format in ['pdf', 'both']:

            try:

                pdf_path = self.report_generator.generate_weekly_report(

                    features_df,

                    labels_df,

                    opportunities_df,

                    recommendations,

                    week_start,

                    week_end

                )

                report_paths['pdf'] = pdf_path

            except Exception as e:

                print(f"PDF报告生成失败: {e}")


        return report_paths


    def run_full_analysis(

        self,

        daily_quotes_df: pd.DataFrame,

        fund_info_df: pd.DataFrame = None,

        investment_goal: str = '成长型',

        risk_tolerance: str = '中',

        capital_amount: float = 100000,

        output_format: str = 'html'

    ) -> Dict:

        """

        运行完整分析流程


        Args:

            daily_quotes_df: 日行情数据

            fund_info_df: 基金基础信息

            investment_goal: 投资目标

            risk_tolerance: 风险承受能力

            capital_amount: 投资金额

            output_format: 输出格式


        Returns:

            完整分析结果

        """

        print("\n" + "="*60)

        print("ETF/LOF基金标签画像系统 - 周度分析")

        print("="*60)


        # 1. 处理数据

        process_results = self.process_weekly_data(daily_quotes_df, fund_info_df)


        if not process_results.get('success'):

            return {'success': False, 'error': '数据处理失败'}


        features_df = process_results['features']

        labels_df = process_results['labels']

        opportunities_df = process_results['opportunities']


        # 2. 推荐策略

        print("\n步骤4: 推荐投资策略...")

        recommendations = self.recommend_strategies(

            features_df,

            investment_goal,

            risk_tolerance,

            capital_amount

        )

        print(f"  - 推荐 {len(recommendations)} 个策略")


        # 3. 生成报告

        print("\n步骤5: 生成报告...")

        week_start = daily_quotes_df['交易日期'].min()

        week_end = daily_quotes_df['交易日期'].max()


        report_paths = self.generate_reports(

            features_df,

            labels_df,

            opportunities_df,

            recommendations,

            week_start,

            week_end,

            output_format

        )


        print(f"  - 报告已生成: {report_paths}")


        return {

            'success': True,

            'features': features_df,

            'labels': labels_df,

            'opportunities': opportunities_df,

            'recommendations': recommendations,

            'reports': report_paths

        }



def load_data_from_excel(file_path: str) -> pd.DataFrame:

    """从Excel文件加载数据"""

    try:

        df = pd.read_excel(file_path)

        print(f"成功加载数据: {file_path}")

        print(f"数据形状: {df.shape}")

        return df

    except Exception as e:

        print(f"加载数据失败: {e}")

        return None



def create_sample_data() -> pd.DataFrame:

    """创建示例数据"""

    np.random.seed(42)


    dates = pd.date_range('2025-03-17', periods=5, freq='B')  # 最近一周

    codes = [

        '510050', '159915', '510300', '159919', '510500',  # 宽基ETF

        '512480', '512760', '159813',  # 半导体ETF

        '518880', '159934',  # 黄金ETF

        '159929', '512170',  # 医药ETF

        '159825', '515050',  # 科技ETF

        '159871', '516390',  # 新能源车ETF

        '515790', '159863',  # 光伏ETF

        '511010', '511260',  # 债券ETF

        '159937', '159981',  # 商品ETF

        '512100', '159916'   # 其他

    ]


    data = []

    for code in codes:

        base_price = np.random.uniform(1, 10)

        base_volume = np.random.uniform(100, 2000)


        for i, date in enumerate(dates):

            # 生成更真实的价格变化

            daily_change = np.random.normal(0.001, 0.02)  # 日均涨幅0.1%，标准差2%

            base_price = base_price * (1 + daily_change)


            high = base_price * (1 + abs(np.random.normal(0.01, 0.01)))

            low = base_price * (1 - abs(np.random.normal(0.01, 0.01)))

            volume = base_volume * (1 + np.random.normal(0, 0.3))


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

    print(f"创建示例数据: {len(codes)} 只基金, {len(dates)} 个交易日")

    return df



def main():

    """主函数"""

    parser = argparse.ArgumentParser(description='ETF/LOF基金标签画像系统')

    parser.add_argument('--data', type=str, help='数据文件路径（Excel格式）')

    parser.add_argument('--goal', type=str, default='成长型',

                       choices=['成长型', '价值型', '平衡型', '收益型', '保守型'],

                       help='投资目标')

    parser.add_argument('--risk', type=str, default='中',

                       choices=['高', '中', '低'],

                       help='风险承受能力')

    parser.add_argument('--capital', type=float, default=100000,

                       help='投资金额')

    parser.add_argument('--output', type=str, default='html',

                       choices=['html', 'pdf', 'both'],

                       help='输出格式')


    args = parser.parse_args()


    # 初始化系统

    system = ETFLabelingSystem()


    # 加载数据

    if args.data:

        daily_quotes_df = load_data_from_excel(args.data)

        if daily_quotes_df is None:

            print("数据加载失败，使用示例数据")

            daily_quotes_df = create_sample_data()

    else:

        print("未指定数据文件，使用示例数据")

        daily_quotes_df = create_sample_data()


    # 运行分析

    results = system.run_full_analysis(

        daily_quotes_df,

        investment_goal=args.goal,

        risk_tolerance=args.risk,

        capital_amount=args.capital,

        output_format=args.output

    )


    if results['success']:

        print("\n" + "="*60)

        print("分析完成!")

        print("="*60)


        # 显示结果摘要

        print(f"\n基金画像数量: {len(results['features'])}")

        print(f"投资机会数量: {len(results['opportunities'])}")

        print(f"策略推荐数量: {len(results['recommendations'])}")

        print(f"\n报告路径:")

        for format_type, path in results['reports'].items():

            print(f"  {format_type.upper()}: {path}")


        # 显示推荐的策略

        if results['recommendations']:

            print("\n推荐策略:")

            for i, rec in enumerate(results['recommendations'][:3], 1):

                print(f"\n{i}. {rec.strategy_name}")

                print(f"   - 推荐基金: {', '.join(rec.target_funds[:3])}")

                print(f"   - 预期收益: {rec.expected_return}")

                print(f"   - 风险等级: {rec.risk_level}")

    else:

        print("\n分析失败!")

        print(f"错误: {results.get('error', '未知错误')}")


    return results



if __name__ == '__main__':

    main()