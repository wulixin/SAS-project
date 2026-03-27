#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

ETF/LOF基金策略识别引擎

基于标签画像识别投资机会和构建投资组合

"""


import pandas as pd

import numpy as np

from typing import Dict, List, Tuple, Optional

from dataclasses import dataclass

from enum import Enum

import json



class InvestmentGoal(Enum):

    """投资目标"""

    GROWTH = "成长型"

    VALUE = "价值型"

    BALANCED = "平衡型"

    INCOME = "收益型"

    CONSERVATIVE = "保守型"



class RiskTolerance(Enum):

    """风险承受能力"""

    HIGH = "高"

    MEDIUM = "中"

    LOW = "低"



@dataclass

class StrategyRecommendation:

    """策略推荐结果"""

    strategy_name: str

    strategy_type: str

    target_funds: List[str]

    weights: List[float]

    expected_return: str

    risk_level: str

    holding_period: str

    investment_logic: str

    risk_warnings: List[str]



class StrategyEngine:

    """策略识别引擎"""


    def __init__(self, label_config_dir: str = None):

        self.label_config_dir = label_config_dir

        self.strategies = self._initialize_strategies()


    def _initialize_strategies(self) -> Dict:

        """初始化策略库"""

        return {

            '趋势跟踪策略': {

                'description': '追踪强势上涨趋势的ETF',

                'suitable_goals': [InvestmentGoal.GROWTH],

                'risk_level': RiskTolerance.HIGH,

                'filters': {

                    '趋势分类': ['强势上涨', '震荡上行'],

                    '行为标签': ['强势突破', '稳健上涨'],

                    '资金标签': ['资金大幅流入', '资金流入']

                },

                'holding_period': '短期-中期',

                'expected_return': '高'

            },

            '均值回归策略': {

                'description': '寻找超跌反弹机会',

                'suitable_goals': [InvestmentGoal.VALUE, InvestmentGoal.BALANCED],

                'risk_level': RiskTolerance.MEDIUM,

                'filters': {

                    '趋势分类': ['震荡下行', '弱势下跌'],

                    '行为标签': ['弱势回调', '持续下跌'],

                    '风险等级': ['中', '低']

                },

                'holding_period': '短期',

                'expected_return': '中'

            },

            '防御保守策略': {

                'description': '低风险稳健配置',

                'suitable_goals': [InvestmentGoal.CONSERVATIVE, InvestmentGoal.INCOME],

                'risk_level': RiskTolerance.LOW,

                'filters': {

                    '波动性分类': ['低波动'],

                    '风险等级': ['低'],

                    '趋势强度': (-0.1, 0.1)

                },

                'holding_period': '中长期',

                'expected_return': '低'

            },

            '主题轮动策略': {

                'description': '把握热点主题轮动机会',

                'suitable_goals': [InvestmentGoal.GROWTH, InvestmentGoal.BALANCED],

                'risk_level': RiskTolerance.MEDIUM,

                'filters': {

                    '成交量变化率': (20, 200),  # 成交量显著放大

                    '上涨比例': (50, 100)

                },

                'holding_period': '短期-中期',

                'expected_return': '中高'

            },

            '波动率策略': {

                'description': '利用高波动性获取超额收益',

                'suitable_goals': [InvestmentGoal.GROWTH],

                'risk_level': RiskTolerance.HIGH,

                'filters': {

                    '波动性分类': ['高波动'],

                    '周振幅': (8, 50)

                },

                'holding_period': '短期',

                'expected_return': '高'

            }

        }


    def identify_opportunities(

        self,

        features_df: pd.DataFrame,

        labels_df: pd.DataFrame = None

    ) -> pd.DataFrame:

        """

        识别投资机会


        Args:

            features_df: 特征数据

            labels_df: 标签数据（可选）


        Returns:

            机会识别结果

        """

        if labels_df is not None:

            df = features_df.merge(labels_df, on='基金代码', how='left')

        else:

            df = features_df.copy()


        opportunities = []


        # 1. 强势突破机会

        strong_breakthrough = self._identify_strong_breakthrough(df)

        for _, row in strong_breakthrough.iterrows():

            opportunities.append({

                '基金代码': row['基金代码'],

                '机会类型': '强势突破',

                '机会强度': self._calculate_opportunity_strength(row),

                '建议操作': '追涨买入',

                '风险提示': '注意止盈止损',

                '持有周期': '短期'

            })


        # 2. 超跌反弹机会

        oversold_bounce = self._identify_oversold_bounce(df)

        for _, row in oversold_bounce.iterrows():

            opportunities.append({

                '基金代码': row['基金代码'],

                '机会类型': '超跌反弹',

                '机会强度': self._calculate_opportunity_strength(row),

                '建议操作': '逢低布局',

                '风险提示': '可能继续下跌',

                '持有周期': '短期-中期'

            })


        # 3. 稳健配置机会

        stable_allocation = self._identify_stable_allocation(df)

        for _, row in stable_allocation.iterrows():

            opportunities.append({

                '基金代码': row['基金代码'],

                '机会类型': '稳健配置',

                '机会强度': self._calculate_opportunity_strength(row),

                '建议操作': '长期配置',

                '风险提示': '收益相对较低',

                '持有周期': '中长期'

            })


        # 4. 量价共振机会

        volume_price_resonance = self._identify_volume_price_resonance(df)

        for _, row in volume_price_resonance.iterrows():

            opportunities.append({

                '基金代码': row['基金代码'],

                '机会类型': '量价共振',

                '机会强度': self._calculate_opportunity_strength(row),

                '建议操作': '顺势加仓',

                '风险提示': '成交量可能不可持续',

                '持有周期': '短期-中期'

            })


        return pd.DataFrame(opportunities)


    def _identify_strong_breakthrough(self, df: pd.DataFrame) -> pd.DataFrame:

        """识别强势突破"""

        # 确保列存在

        trend_strength = df['趋势强度'] if '趋势强度' in df.columns else pd.Series(0, index=df.index)

        up_ratio = df['上涨比例'] if '上涨比例' in df.columns else pd.Series(50, index=df.index)

        volume_change = df['成交量变化率'] if '成交量变化率' in df.columns else pd.Series(0, index=df.index)


        filters = (trend_strength > 0.3) & (up_ratio > 70) & (volume_change > 20)

        return df[filters] if filters.any() else pd.DataFrame()


    def _identify_oversold_bounce(self, df: pd.DataFrame) -> pd.DataFrame:

        """识别超跌反弹"""

        weekly_change = df['周累计涨跌幅'] if '周累计涨跌幅' in df.columns else pd.Series(0, index=df.index)

        trend_strength = df['趋势强度'] if '趋势强度' in df.columns else pd.Series(0, index=df.index)

        risk_level = df['风险等级'] if '风险等级' in df.columns else pd.Series('中', index=df.index)


        filters = (weekly_change < -5) & (trend_strength < -0.2) & (risk_level != '高')

        return df[filters] if filters.any() else pd.DataFrame()


    def _identify_stable_allocation(self, df: pd.DataFrame) -> pd.DataFrame:

        """识别稳健配置"""

        volatility_class = df['波动性分类'] if '波动性分类' in df.columns else pd.Series('中波动', index=df.index)

        risk_level = df['风险等级'] if '风险等级' in df.columns else pd.Series('中', index=df.index)

        trend_strength = df['趋势强度'] if '趋势强度' in df.columns else pd.Series(0, index=df.index)


        filters = (volatility_class == '低波动') & (risk_level == '低') & (abs(trend_strength) < 0.1)

        return df[filters] if filters.any() else pd.DataFrame()


    def _identify_volume_price_resonance(self, df: pd.DataFrame) -> pd.DataFrame:

        """识别量价共振"""

        volume_change = df['成交量变化率'] if '成交量变化率' in df.columns else pd.Series(0, index=df.index)

        weekly_change = df['周累计涨跌幅'] if '周累计涨跌幅' in df.columns else pd.Series(0, index=df.index)

        up_ratio = df['上涨比例'] if '上涨比例' in df.columns else pd.Series(50, index=df.index)


        filters = (volume_change > 50) & (weekly_change > 3) & (up_ratio > 60)

        return df[filters] if filters.any() else pd.DataFrame()


    def _calculate_opportunity_strength(self, row: pd.Series) -> float:

        """计算机会强度（0-1）"""

        strength = 0.5


        # 趋势贡献

        trend = abs(row.get('趋势强度', 0))

        strength += trend * 0.2


        # 成交量贡献

        volume_change = abs(row.get('成交量变化率', 0))

        if volume_change > 50:

            strength += 0.15

        elif volume_change > 20:

            strength += 0.1


        # 上涨比例贡献

        up_ratio = row.get('上涨比例', 50)

        if up_ratio > 70:

            strength += 0.15

        elif up_ratio > 60:

            strength += 0.1


        return min(max(strength, 0), 1)


    def recommend_strategy(

        self,

        features_df: pd.DataFrame,

        investment_goal: InvestmentGoal,

        risk_tolerance: RiskTolerance,

        capital_amount: float = 100000

    ) -> List[StrategyRecommendation]:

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

        recommendations = []


        for strategy_name, strategy_config in self.strategies.items():

            # 检查是否匹配投资目标和风险承受能力

            if investment_goal not in strategy_config['suitable_goals']:

                continue

            if strategy_config['risk_level'] != risk_tolerance:

                # 可以推荐风险略低但不适配风险更高的策略

                if self._risk_level_value(strategy_config['risk_level']) > self._risk_level_value(risk_tolerance):

                    continue


            # 筛选符合策略的基金

            matched_funds = self._apply_strategy_filters(features_df, strategy_config['filters'])


            if len(matched_funds) > 0:

                # 计算权重（等权或按评分加权）

                weights = self._calculate_weights(matched_funds)


                recommendation = StrategyRecommendation(

                    strategy_name=strategy_name,

                    strategy_type=strategy_config['description'],

                    target_funds=matched_funds['基金代码'].tolist()[:5],  # 最多推荐5只

                    weights=weights[:5],

                    expected_return=strategy_config['expected_return'],

                    risk_level=strategy_config['risk_level'].value,

                    holding_period=strategy_config['holding_period'],

                    investment_logic=self._generate_investment_logic(strategy_name, matched_funds),

                    risk_warnings=self._generate_risk_warnings(strategy_name, risk_tolerance)

                )

                recommendations.append(recommendation)


        return recommendations


    def _risk_level_value(self, risk_level: RiskTolerance) -> int:

        """风险等级数值化"""

        mapping = {RiskTolerance.LOW: 1, RiskTolerance.MEDIUM: 2, RiskTolerance.HIGH: 3}

        return mapping.get(risk_level, 2)


    def _apply_strategy_filters(

        self,

        df: pd.DataFrame,

        filters: Dict

    ) -> pd.DataFrame:

        """应用策略筛选条件"""

        result = df.copy()


        for key, condition in filters.items():

            if key not in result.columns:

                continue


            if isinstance(condition, list):

                result = result[result[key].isin(condition)]

            elif isinstance(condition, tuple):

                min_val, max_val = condition

                result = result[(result[key] >= min_val) & (result[key] <= max_val)]


        return result


    def _calculate_weights(self, df: pd.DataFrame) -> List[float]:

        """计算权重"""

        n = len(df)

        if n == 0:

            return []


        # 等权配置

        return [1.0 / n] * n


    def _generate_investment_logic(self, strategy_name: str, funds: pd.DataFrame) -> str:

        """生成投资逻辑说明"""

        logics = {

            '趋势跟踪策略': '基于动量效应，追踪市场强势品种，顺势而为获取超额收益。',

            '均值回归策略': '基于均值回归理论，在超跌位置布局，等待价格回归合理区间。',

            '防御保守策略': '配置低波动、低风险品种，追求稳健收益，适合保守型投资者。',

            '主题轮动策略': '把握市场热点主题轮动机会，灵活调整仓位，捕捉结构性机会。',

            '波动率策略': '利用高波动品种的价格波动，通过择时交易获取收益。'

        }

        return logics.get(strategy_name, '基于量化模型的投资策略。')


    def _generate_risk_warnings(

        self,

        strategy_name: str,

        risk_tolerance: RiskTolerance

    ) -> List[str]:

        """生成风险提示"""

        warnings = []


        if strategy_name == '趋势跟踪策略':

            warnings.extend([

                '趋势可能突然反转，需要设置止损位',

                '追涨策略在震荡市中可能失效',

                '需要注意市场整体风险'

            ])

        elif strategy_name == '均值回归策略':

            warnings.extend([

                '价格可能继续下跌，需要控制仓位',

                '反弹时间不确定，需要耐心持有',

                '价值陷阱风险'

            ])

        elif strategy_name == '波动率策略':

            warnings.extend([

                '高波动伴随高风险',

                '需要较强的风险承受能力',

                '建议设置严格止损'

            ])


        if risk_tolerance == RiskTolerance.LOW:

            warnings.append('该策略风险等级高于您的风险承受能力，请谨慎决策')


        return warnings



class PortfolioBuilder:

    """投资组合构建器"""


    def __init__(self):

        self.risk_free_rate = 0.03  # 无风险利率


    def build_portfolio(

        self,

        funds: List[str],

        weights: List[float],

        features_df: pd.DataFrame,

        historical_returns: pd.DataFrame = None

    ) -> Dict:

        """

        构建投资组合


        Args:

            funds: 基金代码列表

            weights: 权重列表

            features_df: 特征数据

            historical_returns: 历史收益率数据


        Returns:

            投资组合信息

        """

        portfolio = {

            'funds': funds,

            'weights': weights,

            'metrics': {},

            'risk_analysis': {},

            'optimization_suggestion': {}

        }


        # 计算组合特征

        portfolio_funds = features_df[features_df['基金代码'].isin(funds)]


        if len(portfolio_funds) == 0:

            return portfolio


        # 组合预期风险

        portfolio['metrics']['预期波动率'] = self._calculate_portfolio_volatility(

            portfolio_funds, weights

        )

        portfolio['metrics']['风险等级'] = self._assess_portfolio_risk(

            portfolio['metrics']['预期波动率']

        )


        # 组合趋势

        portfolio['metrics']['组合趋势'] = self._calculate_portfolio_trend(

            portfolio_funds, weights

        )


        # 风险分析

        portfolio['risk_analysis'] = self._analyze_portfolio_risk(

            portfolio_funds, weights

        )


        # 优化建议

        portfolio['optimization_suggestion'] = self._generate_optimization_suggestions(

            portfolio_funds, weights, portfolio['metrics']

        )


        return portfolio


    def _calculate_portfolio_volatility(

        self,

        funds_df: pd.DataFrame,

        weights: List[float]

    ) -> float:

        """计算组合波动率"""

        # 简化计算：加权平均波动率

        volatilities = funds_df['周波动率'].values

        portfolio_vol = np.average(volatilities, weights=weights[:len(volatilities)])

        return portfolio_vol


    def _assess_portfolio_risk(self, volatility: float) -> str:

        """评估组合风险等级"""

        if volatility > 0.35:

            return '高风险'

        elif volatility > 0.2:

            return '中风险'

        else:

            return '低风险'


    def _calculate_portfolio_trend(

        self,

        funds_df: pd.DataFrame,

        weights: List[float]

    ) -> str:

        """计算组合趋势"""

        trends = funds_df['趋势强度'].values

        portfolio_trend = np.average(trends, weights=weights[:len(trends)])


        if portfolio_trend > 0.2:

            return '强势上涨'

        elif portfolio_trend > 0.05:

            return '震荡上行'

        elif portfolio_trend > -0.05:

            return '横盘震荡'

        elif portfolio_trend > -0.2:

            return '震荡下行'

        else:

            return '弱势下跌'


    def _analyze_portfolio_risk(

        self,

        funds_df: pd.DataFrame,

        weights: List[float]

    ) -> Dict:

        """分析组合风险"""

        analysis = {}


        # 集中度风险

        analysis['集中度风险'] = max(weights) if weights else 0


        # 波动性风险

        volatility = self._calculate_portfolio_volatility(funds_df, weights)

        analysis['波动性风险'] = '高' if volatility > 0.3 else '中' if volatility > 0.15 else '低'


        # 趋势一致性

        trends = funds_df['趋势分类'].values

        unique_trends = len(set(trends))

        analysis['趋势一致性'] = '高' if unique_trends <= 2 else '中' if unique_trends <= 3 else '低'


        return analysis


    def _generate_optimization_suggestions(

        self,

        funds_df: pd.DataFrame,

        weights: List[float],

        metrics: Dict

    ) -> Dict:

        """生成优化建议"""

        suggestions = {}


        # 风险优化建议

        if metrics.get('预期波动率', 0) > 0.3:

            suggestions['风险优化'] = '建议增加低波动品种配置，降低组合整体风险'


        # 集中度优化

        if max(weights) > 0.5:

            suggestions['集中度优化'] = '建议分散投资，单一品种权重不宜超过50%'


        # 趋势优化

        trend = metrics.get('组合趋势', '横盘震荡')

        if '下跌' in trend:

            suggestions['趋势优化'] = '组合整体趋势偏弱，建议降低仓位或调整持仓'


        return suggestions


    def optimize_weights(

        self,

        funds: List[str],

        features_df: pd.DataFrame,

        objective: str = 'min_volatility'

    ) -> Tuple[List[float], Dict]:

        """

        优化权重配置


        Args:

            funds: 基金代码列表

            features_df: 特征数据

            objective: 优化目标（min_volatility, max_return, max_sharpe）


        Returns:

            优化后的权重列表和优化信息

        """

        portfolio_funds = features_df[features_df['基金代码'].isin(funds)]

        n = len(portfolio_funds)


        if n == 0:

            return [], {}


        # 简化的优化：根据特征评分分配权重

        scores = self._calculate_fund_scores(portfolio_funds)

        total_score = scores.sum()


        if total_score > 0:

            weights = (scores / total_score).tolist()

        else:

            weights = [1.0 / n] * n


        optimization_info = {

            'objective': objective,

            'method': 'score_based',

            'scores': scores.tolist()

        }


        return weights, optimization_info


    def _calculate_fund_scores(self, funds_df: pd.DataFrame) -> pd.Series:

        """计算基金评分"""

        scores = pd.Series(0.0, index=funds_df.index)


        # 趋势贡献（正向）

        scores += funds_df['趋势强度'] * 0.3


        # 上涨比例贡献（正向）

        if '上涨比例' in funds_df.columns:

            scores += (funds_df['上涨比例'] - 50) / 100 * 0.2


        # 波动率贡献（反向，适度波动更好）

        if '周波动率' in funds_df.columns:

            # 波动率在20%-30%之间最优

            volatility_score = -abs(funds_df['周波动率'] - 0.25)

            scores += volatility_score * 0.2


        # 成交量变化贡献（适度放量更好）

        if '成交量变化率' in funds_df.columns:

            volume_score = np.clip(funds_df['成交量变化率'] / 100, -0.2, 0.2)

            scores += volume_score * 0.3


        return scores



def main():

    """测试代码"""

    # 创建示例数据

    from feature_calculator import FeatureCalculator


    np.random.seed(42)


    # 创建测试数据

    dates = pd.date_range('2025-01-20', periods=5, freq='B')

    codes = ['510050', '159915', '510300', '159919', '510500']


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


    # 初始化策略引擎

    engine = StrategyEngine()


    # 识别投资机会

    print("\n=== 投资机会识别 ===")

    opportunities = engine.identify_opportunities(features_df)

    if len(opportunities) > 0:

        print(opportunities.to_string())

    else:

        print("当前未发现符合条件的投资机会")


    # 推荐策略

    print("\n=== 策略推荐 ===")

    recommendations = engine.recommend_strategy(

        features_df,

        InvestmentGoal.GROWTH,

        RiskTolerance.HIGH,

        100000

    )


    for rec in recommendations:

        print(f"\n策略名称: {rec.strategy_name}")

        print(f"策略类型: {rec.strategy_type}")

        print(f"推荐基金: {rec.target_funds}")

        print(f"权重配置: {[f'{w:.2%}' for w in rec.weights]}")

        print(f"预期收益: {rec.expected_return}")

        print(f"风险等级: {rec.risk_level}")

        print(f"持有周期: {rec.holding_period}")

        print(f"投资逻辑: {rec.investment_logic}")

        print(f"风险提示: {', '.join(rec.risk_warnings)}")


    # 构建投资组合

    print("\n=== 投资组合构建 ===")

    builder = PortfolioBuilder()


    if len(features_df) > 0:

        funds = features_df['基金代码'].tolist()[:3]

        weights = [1/3, 1/3, 1/3]


        portfolio = builder.build_portfolio(funds, weights, features_df)

        print(f"\n组合基金: {portfolio['funds']}")

        print(f"权重配置: {[f'{w:.2%}' for w in portfolio['weights']]}")

        print(f"组合指标: {portfolio['metrics']}")

        print(f"风险分析: {portfolio['risk_analysis']}")

        print(f"优化建议: {portfolio['optimization_suggestion']}")



if __name__ == '__main__':

    main()