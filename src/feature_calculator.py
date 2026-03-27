#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

ETF/LOF基金特征计算引擎

计算周度波动性、成交量、涨跌统计等技术指标

"""


import pandas as pd

import numpy as np

from datetime import datetime, timedelta

from typing import Dict, List, Optional, Tuple

import warnings

warnings.filterwarnings('ignore')



class FeatureCalculator:

    """特征计算引擎"""


    def __init__(self):

        self.feature_columns = [

            '周波动率', '周振幅', '最大单日涨幅', '最大单日跌幅',

            '周均成交量', '成交量变化率', '换手率',

            '上涨天数', '下跌天数', '平盘天数', '上涨比例',

            '周累计涨跌幅', '周K线形态', '趋势强度'

        ]


    def calculate_weekly_features(

        self,

        df: pd.DataFrame,

        date_col: str = '交易日期',

        code_col: str = '基金代码',

        close_col: str = '收盘价',

        high_col: str = '最高价',

        low_col: str = '最低价',

        volume_col: str = '成交量',

        turnover_col: str = '成交额'

    ) -> pd.DataFrame:

        """

        计算周度特征


        Args:

            df: 日行情数据，需包含连续5个交易日数据

            date_col: 日期列名

            code_col: 基金代码列名

            close_col: 收盘价列名

            high_col: 最高价列名

            low_col: 最低价列名

            volume_col: 成交量列名

            turnover_col: 成交额列名


        Returns:

            周度特征DataFrame

        """

        # 确保日期格式正确

        df[date_col] = pd.to_datetime(df[date_col])


        # 按基金代码分组计算

        results = []

        for code, group in df.groupby(code_col):

            # 按日期排序

            group = group.sort_values(date_col)


            # 检查数据完整性

            if len(group) < 2:

                continue


            # 计算各项特征

            features = self._calculate_single_fund_features(

                group, close_col, high_col, low_col, volume_col, turnover_col

            )


            features['基金代码'] = code

            features['周开始日期'] = group[date_col].min()

            features['周结束日期'] = group[date_col].max()

            features['交易天数'] = len(group)


            results.append(features)


        return pd.DataFrame(results)


    def _calculate_single_fund_features(

        self,

        df: pd.DataFrame,

        close_col: str,

        high_col: str,

        low_col: str,

        volume_col: str,

        turnover_col: str

    ) -> Dict:

        """计算单只基金的周度特征"""


        features = {}


        # 1. 波动性指标

        # 周波动率（日收益率标准差年化）

        daily_returns = df[close_col].pct_change().dropna()

        if len(daily_returns) > 0:

            features['周波动率'] = daily_returns.std() * np.sqrt(252)

        else:

            features['周波动率'] = 0


        # 周振幅

        week_high = df[high_col].max()

        week_low = df[low_col].min()

        week_start_close = df[close_col].iloc[0]

        features['周振幅'] = (week_high - week_low) / week_start_close * 100


        # 最大单日涨幅和跌幅

        if '涨跌幅' in df.columns:

            features['最大单日涨幅'] = df['涨跌幅'].max()

            features['最大单日跌幅'] = df['涨跌幅'].min()

        else:

            daily_pct_change = df[close_col].pct_change() * 100

            features['最大单日涨幅'] = daily_pct_change.max()

            features['最大单日跌幅'] = daily_pct_change.min()


        # 2. 成交量指标

        # 周均成交量

        features['周均成交量'] = df[volume_col].mean()


        # 成交量变化率（相比第一天）

        if df[volume_col].iloc[0] > 0:

            features['成交量变化率'] = (df[volume_col].iloc[-1] - df[volume_col].iloc[0]) / df[volume_col].iloc[0] * 100

        else:

            features['成交量变化率'] = 0


        # 换手率（如果有相关数据）

        if turnover_col in df.columns and '基金规模' in df.columns:

            avg_turnover = df[turnover_col].mean()

            fund_scale = df['基金规模'].iloc[0]

            if fund_scale > 0:

                features['换手率'] = avg_turnover / fund_scale * 100

            else:

                features['换手率'] = 0

        else:

            features['换手率'] = 0


        # 3. 涨跌统计

        if '涨跌幅' in df.columns:

            daily_changes = df['涨跌幅']

        else:

            daily_changes = df[close_col].pct_change() * 100


        features['上涨天数'] = (daily_changes > 0).sum()

        features['下跌天数'] = (daily_changes < 0).sum()

        features['平盘天数'] = (daily_changes == 0).sum()


        total_days = len(daily_changes.dropna())

        if total_days > 0:

            features['上涨比例'] = features['上涨天数'] / total_days * 100

        else:

            features['上涨比例'] = 0


        # 周累计涨跌幅

        features['周累计涨跌幅'] = (df[close_col].iloc[-1] - df[close_col].iloc[0]) / df[close_col].iloc[0] * 100


        # 4. 技术指标

        # 周K线形态识别

        features['周K线形态'] = self._identify_kline_pattern(df, close_col, high_col, low_col)


        # 趋势强度（-1到1）

        features['趋势强度'] = self._calculate_trend_strength(df, close_col)


        return features


    def _identify_kline_pattern(

        self,

        df: pd.DataFrame,

        close_col: str,

        high_col: str,

        low_col: str

    ) -> str:

        """识别周K线形态"""


        open_price = df[close_col].iloc[0]  # 用第一天的收盘价作为周开盘

        close_price = df[close_col].iloc[-1]  # 最后一天的收盘价作为周收盘

        high_price = df[high_col].max()

        low_price = df[low_col].min()


        # 计算实体和影线

        body = close_price - open_price

        body_abs = abs(body)

        total_range = high_price - low_price


        if total_range == 0:

            return '平盘'


        upper_shadow = high_price - max(open_price, close_price)

        lower_shadow = min(open_price, close_price) - low_price


        # 判断形态

        if body > 0:

            # 阳线

            if body_abs / total_range > 0.7:

                return '大阳线'

            elif upper_shadow / total_range > 0.6:

                return '射击之星'

            elif lower_shadow / total_range > 0.6:

                return '锤头线'

            else:

                return '小阳线'

        elif body < 0:

            # 阴线

            if body_abs / total_range > 0.7:

                return '大阴线'

            elif upper_shadow / total_range > 0.6:

                return '倒锤头'

            elif lower_shadow / total_range > 0.6:

                return '上吊线'

            else:

                return '小阴线'

        else:

            return '十字星'


    def _calculate_trend_strength(self, df: pd.DataFrame, close_col: str) -> float:

        """计算趋势强度（-1到1）"""


        prices = df[close_col].values

        n = len(prices)


        if n < 2:

            return 0


        # 使用线性回归斜率标准化

        x = np.arange(n)

        y = prices


        # 计算斜率

        slope = np.polyfit(x, y, 1)[0]


        # 标准化到-1到1

        price_mean = np.mean(y)

        if price_mean > 0:

            normalized_slope = slope * n / price_mean

            # 限制在-1到1

            trend_strength = np.clip(normalized_slope, -1, 1)

        else:

            trend_strength = 0


        return trend_strength


    def classify_volatility(self, volatility: float) -> str:

        """分类波动性"""

        if volatility > 0.4:  # 年化波动率>40%

            return '高波动'

        elif volatility > 0.2:  # 年化波动率20%-40%

            return '中波动'

        else:

            return '低波动'


    def classify_liquidity(self, avg_volume: float, percentiles: Dict = None) -> str:

        """分类流动性"""

        if percentiles is None:

            # 默认阈值

            if avg_volume > 1000:  # 日均成交量>1000万手

                return '高流动性'

            elif avg_volume > 100:  # 日均成交量100-1000万手

                return '中流动性'

            else:

                return '低流动性'

        else:

            if avg_volume > percentiles['high']:

                return '高流动性'

            elif avg_volume > percentiles['low']:

                return '中流动性'

            else:

                return '低流动性'


    def classify_trend(self, trend_strength: float) -> str:

        """分类趋势特征"""

        if trend_strength > 0.3:

            return '强势上涨'

        elif trend_strength > 0.1:

            return '震荡上行'

        elif trend_strength > -0.1:

            return '横盘震荡'

        elif trend_strength > -0.3:

            return '震荡下行'

        else:

            return '弱势下跌'


    def classify_risk_level(

        self,

        volatility: float,

        weekly_amplitude: float,

        trend_strength: float

    ) -> str:

        """综合评估风险等级"""


        risk_score = 0


        # 波动性贡献

        if volatility > 0.4:

            risk_score += 3

        elif volatility > 0.2:

            risk_score += 2

        else:

            risk_score += 1


        # 振幅贡献

        if weekly_amplitude > 10:

            risk_score += 3

        elif weekly_amplitude > 5:

            risk_score += 2

        else:

            risk_score += 1


        # 趋势强度贡献（绝对值）

        if abs(trend_strength) > 0.5:

            risk_score += 3

        elif abs(trend_strength) > 0.3:

            risk_score += 2

        else:

            risk_score += 1


        # 综合评级

        if risk_score >= 7:

            return '高'

        elif risk_score >= 4:

            return '中'

        else:

            return '低'


    def calculate_all_features(self, df: pd.DataFrame) -> pd.DataFrame:

        """计算所有特征并添加分类标签"""


        # 计算基础特征

        features_df = self.calculate_weekly_features(df)


        if len(features_df) == 0:

            return features_df


        # 添加分类标签

        features_df['波动性分类'] = features_df['周波动率'].apply(self.classify_volatility)

        features_df['趋势分类'] = features_df['趋势强度'].apply(self.classify_trend)


        # 计算风险等级

        features_df['风险等级'] = features_df.apply(

            lambda row: self.classify_risk_level(

                row['周波动率'],

                row['周振幅'],

                row['趋势强度']

            ),

            axis=1

        )


        return features_df



class WeeklyLabelGenerator:

    """周度标签生成器"""


    def __init__(self, label_config_path: str = None):

        self.label_config = self._load_label_config(label_config_path)


    def _load_label_config(self, config_path: str) -> Dict:

        """加载标签配置"""

        if config_path is None:

            return {}

        # 这里可以加载JSON配置文件

        return {}


    def generate_labels(self, features_df: pd.DataFrame, fund_info_df: pd.DataFrame = None) -> pd.DataFrame:

        """

        根据特征生成标签


        Args:

            features_df: 特征DataFrame

            fund_info_df: 基金信息DataFrame


        Returns:

            带标签的DataFrame

        """

        labels_df = features_df.copy()


        # 基于特征的自动标签生成

        labels_df['行为标签'] = labels_df.apply(self._generate_behavior_label, axis=1)

        labels_df['资金标签'] = labels_df.apply(self._generate_capital_label, axis=1)


        return labels_df


    def _generate_behavior_label(self, row) -> str:

        """生成行为标签"""


        trend = row.get('趋势分类', '横盘震荡')

        volatility = row.get('波动性分类', '中波动')

        up_ratio = row.get('上涨比例', 50)


        if trend == '强势上涨' and up_ratio > 70:

            return '强势突破'

        elif trend == '震荡上行' and up_ratio > 60:

            return '稳健上涨'

        elif trend == '横盘震荡':

            return '盘整蓄势'

        elif trend == '震荡下行' and up_ratio < 40:

            return '弱势回调'

        elif trend == '弱势下跌':

            return '持续下跌'

        else:

            return '震荡整理'


    def _generate_capital_label(self, row) -> str:

        """生成资金标签"""


        volume_change = row.get('成交量变化率', 0)

        trend = row.get('趋势强度', 0)


        if volume_change > 50 and trend > 0:

            return '资金大幅流入'

        elif volume_change > 20 and trend > 0:

            return '资金流入'

        elif volume_change < -50 and trend < 0:

            return '资金大幅流出'

        elif volume_change < -20 and trend < 0:

            return '资金流出'

        else:

            return '资金平衡'



def main():

    """测试代码"""

    # 创建示例数据

    np.random.seed(42)


    dates = pd.date_range('2025-01-20', periods=5, freq='B')  # 5个交易日

    codes = ['510050', '159915', '510300']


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


    print("\n计算结果:")

    print(features_df.to_string())


    # 生成标签

    label_generator = WeeklyLabelGenerator()

    labels_df = label_generator.generate_labels(features_df)


    print("\n标签结果:")

    print(labels_df[['基金代码', '趋势分类', '波动性分类', '风险等级', '行为标签', '资金标签']].to_string())



if __name__ == '__main__':

    main()