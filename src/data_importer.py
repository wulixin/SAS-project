#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

ETF/LOF基金数据导入工具

支持Excel、CSV等多种格式的数据导入

"""


import pandas as pd

import numpy as np

from typing import Dict, List, Optional

import argparse



class DataImporter:

    """数据导入工具"""


    def __init__(self):

        self.required_columns = ['交易日期', '基金代码', '收盘价', '成交量']


    def import_from_excel(

        self,

        file_path: str,

        sheet_name: str = None,

        **kwargs

    ) -> pd.DataFrame:

        """

        从Excel文件导入数据


        Args:

            file_path: Excel文件路径

            sheet_name: 工作表名称

            **kwargs: 其他pandas.read_excel参数


        Returns:

            导入的数据DataFrame

        """

        try:

            if sheet_name:

                df = pd.read_excel(file_path, sheet_name=sheet_name, **kwargs)

            else:

                df = pd.read_excel(file_path, **kwargs)


            # 验证数据格式

            self._validate_data(df)


            print(f"成功导入数据: {len(df)} 行")

            return df


        except Exception as e:

            print(f"导入失败: {e}")

            return None


    def import_from_csv(

        self,

        file_path: str,

        encoding: str = 'utf-8',

        **kwargs

    ) -> pd.DataFrame:

        """

        从CSV文件导入数据


        Args:

            file_path: CSV文件路径

            encoding: 文件编码

            **kwargs: 其他pandas.read_csv参数


        Returns:

            导入的数据DataFrame

        """

        try:

            df = pd.read_csv(file_path, encoding=encoding, **kwargs)


            # 验证数据格式

            self._validate_data(df)


            print(f"成功导入数据: {len(df)} 行")

            return df


        except Exception as e:

            print(f"导入失败: {e}")

            return None


    def _validate_data(self, df: pd.DataFrame) -> bool:

        """验证数据格式"""

        missing_cols = [col for col in self.required_columns if col not in df.columns]


        if missing_cols:

            print(f"警告: 缺少必需列: {missing_cols}")

            print(f"当前列: {df.columns.tolist()}")


            # 尝试智能匹配

            df.rename(columns=self._auto_match_columns(df.columns), inplace=True)


        return True


    def _auto_match_columns(self, columns: List[str]) -> Dict[str, str]:

        """自动匹配列名"""

        mapping = {}


        # 日期列匹配

        date_keywords = ['日期', 'date', '交易日期', 'trade_date', 'Date']

        for col in columns:

            if any(keyword in col.lower() for keyword in date_keywords):

                mapping[col] = '交易日期'

                break


        # 代码列匹配

        code_keywords = ['代码', 'code', '基金代码', 'fund_code', 'Code', 'ticker']

        for col in columns:

            if any(keyword in col.lower() for keyword in code_keywords):

                mapping[col] = '基金代码'

                break


        # 价格列匹配

        price_keywords = ['收盘', 'close', '价格', 'price', '收盘价']

        for col in columns:

            if any(keyword in col.lower() for keyword in price_keywords):

                mapping[col] = '收盘价'

                break


        # 成交量列匹配

        volume_keywords = ['成交量', 'volume', '成交', 'vol', 'Volume']

        for col in columns:

            if any(keyword in col.lower() for keyword in volume_keywords):

                mapping[col] = '成交量'

                break


        return mapping


    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:

        """数据清洗"""

        print("开始数据清洗...")


        # 1. 处理日期格式

        if '交易日期' in df.columns:

            df['交易日期'] = pd.to_datetime(df['交易日期'])

            print(f"  - 日期格式转换完成")


        # 2. 处理缺失值

        missing_before = df.isnull().sum().sum()

        if missing_before > 0:

            # 删除关键列缺失的行

            df = df.dropna(subset=['交易日期', '基金代码', '收盘价'])

            print(f"  - 删除缺失值行: {missing_before - df.isnull().sum().sum()}")


        # 3. 处理重复值

        duplicates_before = len(df)

        df = df.drop_duplicates(subset=['交易日期', '基金代码'])

        print(f"  - 删除重复行: {duplicates_before - len(df)}")


        # 4. 计算涨跌幅（如果没有）

        if '涨跌幅' not in df.columns and '收盘价' in df.columns:

            df = df.sort_values(['基金代码', '交易日期'])

            df['涨跌幅'] = df.groupby('基金代码')['收盘价'].pct_change() * 100

            print(f"  - 计算涨跌幅完成")


        # 5. 数据排序

        df = df.sort_values(['基金代码', '交易日期'])

        print(f"  - 数据排序完成")


        print(f"数据清洗完成，最终数据: {len(df)} 行")


        return df


    def generate_sample_data(

        self,

        output_path: str = None,

        num_funds: int = 20,

        num_days: int = 5

    ) -> pd.DataFrame:

        """

        生成示例数据


        Args:

            output_path: 输出文件路径

            num_funds: 基金数量

            num_days: 交易日数量


        Returns:

            示例数据DataFrame

        """

        np.random.seed(42)


        dates = pd.date_range(end=pd.Timestamp.now(), periods=num_days, freq='B')


        # 常见ETF代码

        common_etfs = [

            '510050', '159915', '510300', '159919', '510500',  # 宽基

            '512480', '512760', '159813', '159825', '515050',  # 科技

            '518880', '159934', '159937', '159981',  # 商品

            '159929', '512170', '159882', '159883',  # 医药

            '159871', '516390', '515790', '159863',  # 新能源

            '511010', '511260', '511220'  # 债券

        ]


        codes = common_etfs[:num_funds]


        data = []

        for code in codes:

            base_price = np.random.uniform(1, 10)

            base_volume = np.random.uniform(100, 2000)


            for date in dates:

                daily_change = np.random.normal(0.001, 0.02)

                base_price = base_price * (1 + daily_change)


                high = base_price * (1 + abs(np.random.normal(0.01, 0.01)))

                low = base_price * (1 - abs(np.random.normal(0.01, 0.01)))

                volume = base_volume * (1 + np.random.normal(0, 0.3))


                data.append({

                    '交易日期': date,

                    '基金代码': code,

                    '开盘价': round(base_price, 4),

                    '最高价': round(high, 4),

                    '最低价': round(low, 4),

                    '收盘价': round(base_price, 4),

                    '成交量': round(volume, 2),

                    '成交额': round(volume * base_price, 2),

                    '涨跌幅': round(daily_change * 100, 2)

                })


        df = pd.DataFrame(data)


        if output_path:

            if output_path.endswith('.xlsx'):

                df.to_excel(output_path, index=False)

            else:

                df.to_csv(output_path, index=False)

            print(f"示例数据已保存: {output_path}")


        return df



def main():

    """主函数"""

    parser = argparse.ArgumentParser(description='ETF数据导入工具')

    parser.add_argument('--input', type=str, help='输入文件路径')

    parser.add_argument('--output', type=str, help='输出文件路径（用于生成示例数据）')

    parser.add_argument('--format', type=str, default='excel', choices=['excel', 'csv'],

                       help='输入文件格式')

    parser.add_argument('--generate-sample', action='store_true',

                       help='生成示例数据')

    parser.add_argument('--num-funds', type=int, default=20,

                       help='示例数据基金数量')

    parser.add_argument('--num-days', type=int, default=5,

                       help='示例数据交易日数量')


    args = parser.parse_args()


    importer = DataImporter()


    if args.generate_sample:

        # 生成示例数据

        output_path = args.output or '/workspace/sample_data.xlsx'

        df = importer.generate_sample_data(

            output_path,

            num_funds=args.num_funds,

            num_days=args.num_days

        )

        print(f"\n示例数据预览:")

        print(df.head(10))


    elif args.input:

        # 导入数据

        if args.format == 'excel':

            df = importer.import_from_excel(args.input)

        else:

            df = importer.import_from_csv(args.input)


        if df is not None:

            # 清洗数据

            df = importer.clean_data(df)


            print(f"\n数据预览:")

            print(df.head(10))


            print(f"\n数据统计:")

            print(f"基金数量: {df['基金代码'].nunique()}")

            print(f"交易日数量: {df['交易日期'].nunique()}")

            print(f"数据范围: {df['交易日期'].min()} 至 {df['交易日期'].max()}")


            # 保存清洗后的数据

            if args.output:

                if args.output.endswith('.xlsx'):

                    df.to_excel(args.output, index=False)

                else:

                    df.to_csv(args.output, index=False)

                print(f"\n清洗后数据已保存: {args.output}")


    else:

        print("请指定 --input 参数或使用 --generate-sample 生成示例数据")



if __name__ == '__main__':

    main()