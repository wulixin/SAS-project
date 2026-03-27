#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

ETF/LOF基金标签画像系统API服务

提供RESTful API接口

"""


from fastapi import FastAPI, UploadFile, File, HTTPException, Query

from fastapi.responses import FileResponse, HTMLResponse

from pydantic import BaseModel

from typing import List, Optional, Dict

import pandas as pd

import numpy as np

import uvicorn

import os

import tempfile

from datetime import datetime


# 导入系统模块

import sys

sys.path.insert(0, '/workspace/src')


from main import ETFLabelingSystem

from feature_calculator import FeatureCalculator

from strategy_engine import StrategyEngine, InvestmentGoal, RiskTolerance, PortfolioBuilder

from report_generator import WeeklyReportGenerator


# 创建FastAPI应用

app = FastAPI(

    title="ETF/LOF基金标签画像系统API",

    description="专业的ETF/LOF基金投研系统API服务",

    version="1.0.0"

)


# 初始化系统

system = ETFLabelingSystem()



# 请求模型

class AnalysisRequest(BaseModel):

    """分析请求"""

    investment_goal: str = "成长型"

    risk_tolerance: str = "中"

    capital_amount: float = 100000.0

    output_format: str = "html"



class PortfolioRequest(BaseModel):

    """投资组合请求"""

    funds: List[str]

    optimize: bool = False



class LabelRequest(BaseModel):

    """标签更新请求"""

    fund_code: str

    label_type: str

    label_name: str

    label_strength: float = 1.0



# 响应模型

class AnalysisResponse(BaseModel):

    """分析响应"""

    success: bool

    message: str

    features_count: Optional[int] = None

    opportunities_count: Optional[int] = None

    recommendations_count: Optional[int] = None

    reports: Optional[Dict[str, str]] = None



class FundProfile(BaseModel):

    """基金画像"""

    fund_code: str

    weekly_change: float

    volatility: float

    trend: str

    risk_level: str

    behavior_label: Optional[str] = None

    capital_label: Optional[str] = None



# API端点

@app.get("/")

async def root():

    """根路径"""

    return {

        "message": "ETF/LOF基金标签画像系统API",

        "version": "1.0.0",

        "docs": "/docs"

    }



@app.post("/api/v1/analyze", response_model=AnalysisResponse)

async def analyze_data(

    file: UploadFile = File(...),

    investment_goal: str = Query("成长型", description="投资目标"),

    risk_tolerance: str = Query("中", description="风险承受能力"),

    capital_amount: float = Query(100000, description="投资金额"),

    output_format: str = Query("html", description="输出格式")

):

    """

    分析上传的数据文件


    Args:

        file: 上传的数据文件（Excel或CSV）

        investment_goal: 投资目标

        risk_tolerance: 风险承受能力

        capital_amount: 投资金额

        output_format: 输出格式（html/pdf/both）


    Returns:

        分析结果

    """

    try:

        # 读取上传的文件

        suffix = os.path.splitext(file.filename)[1]


        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:

            content = await file.read()

            tmp_file.write(content)

            tmp_path = tmp_file.name


        # 读取数据

        if suffix == '.xlsx':

            df = pd.read_excel(tmp_path)

        elif suffix == '.csv':

            df = pd.read_csv(tmp_path)

        else:

            raise HTTPException(status_code=400, detail="不支持的文件格式")


        # 清理临时文件

        os.unlink(tmp_path)


        # 验证数据

        if len(df) == 0:

            raise HTTPException(status_code=400, detail="数据为空")


        # 运行分析

        results = system.run_full_analysis(

            df,

            investment_goal=investment_goal,

            risk_tolerance=risk_tolerance,

            capital_amount=capital_amount,

            output_format=output_format

        )


        if results['success']:

            return AnalysisResponse(

                success=True,

                message="分析完成",

                features_count=len(results['features']),

                opportunities_count=len(results['opportunities']),

                recommendations_count=len(results['recommendations']),

                reports=results['reports']

            )

        else:

            return AnalysisResponse(

                success=False,

                message=results.get('error', '分析失败')

            )


    except Exception as e:

        raise HTTPException(status_code=500, detail=str(e))



@app.get("/api/v1/funds/{fund_code}/profile", response_model=FundProfile)

async def get_fund_profile(fund_code: str):

    """

    获取基金画像


    Args:

        fund_code: 基金代码


    Returns:

        基金画像信息

    """

    # 这里应该从数据库或缓存中获取

    # 简化实现：返回示例数据

    return FundProfile(

        fund_code=fund_code,

        weekly_change=2.5,

        volatility=0.25,

        trend="震荡上行",

        risk_level="中",

        behavior_label="稳健上涨",

        capital_label="资金流入"

    )



@app.post("/api/v1/portfolio/build")

async def build_portfolio(request: PortfolioRequest):

    """

    构建投资组合


    Args:

        request: 投资组合请求


    Returns:

        投资组合信息

    """

    try:

        # 这里应该使用实际的特征数据

        # 简化实现

        funds = request.funds

        n = len(funds)


        if n == 0:

            raise HTTPException(status_code=400, detail="基金列表不能为空")


        weights = [1.0 / n] * n


        return {

            "funds": funds,

            "weights": weights,

            "total_weight": sum(weights),

            "optimization": request.optimize

        }


    except Exception as e:

        raise HTTPException(status_code=500, detail=str(e))



@app.get("/api/v1/reports/{filename}")

async def download_report(filename: str):

    """

    下载报告文件


    Args:

        filename: 报告文件名


    Returns:

        报告文件

    """

    file_path = f"/workspace/reports/{filename}"


    if not os.path.exists(file_path):

        raise HTTPException(status_code=404, detail="文件不存在")


    return FileResponse(

        file_path,

        media_type="application/octet-stream",

        filename=filename

    )



@app.get("/api/v1/labels")

async def get_labels():

    """

    获取所有标签类型


    Returns:

        标签类型列表

    """

    return {

        "macro_cycle": [

            "经济复苏", "经济过热", "经济滞胀", "经济衰退",

            "利率上行", "利率下行", "通胀上升", "通胀回落"

        ],

        "policy_theme": [

            "国企改革", "一带一路", "乡村振兴", "碳中和碳达峰",

            "数字经济", "科技创新", "医疗改革", "新基建"

        ],

        "commodity": [

            "黄金", "白银", "原油", "天然气",

            "铜", "铝", "锂", "稀土"

        ],

        "geopolitical": [

            "地缘政治风险", "战争冲突", "贸易摩擦",

            "金融制裁", "汇率波动", "疫情冲击"

        ],

        "future_industry": [

            "人工智能", "新能源", "生物科技", "半导体",

            "量子科技", "航空航天", "新材料"

        ]

    }



@app.post("/api/v1/labels/update")

async def update_label(request: LabelRequest):

    """

    更新基金标签


    Args:

        request: 标签更新请求


    Returns:

        更新结果

    """

    # 这里应该更新数据库

    # 简化实现

    return {

        "success": True,

        "message": f"已更新基金 {request.fund_code} 的标签",

        "label": {

            "fund_code": request.fund_code,

            "label_type": request.label_type,

            "label_name": request.label_name,

            "label_strength": request.label_strength

        }

    }



@app.get("/api/v1/strategies")

async def get_strategies():

    """

    获取所有策略类型


    Returns:

        策略类型列表

    """

    return {

        "strategies": [

            {

                "name": "趋势跟踪策略",

                "description": "追踪强势上涨趋势的ETF",

                "risk_level": "高",

                "holding_period": "短期-中期"

            },

            {

                "name": "均值回归策略",

                "description": "寻找超跌反弹机会",

                "risk_level": "中",

                "holding_period": "短期"

            },

            {

                "name": "防御保守策略",

                "description": "低风险稳健配置",

                "risk_level": "低",

                "holding_period": "中长期"

            },

            {

                "name": "主题轮动策略",

                "description": "把握热点主题轮动机会",

                "risk_level": "中",

                "holding_period": "短期-中期"

            },

            {

                "name": "波动率策略",

                "description": "利用高波动性获取超额收益",

                "risk_level": "高",

                "holding_period": "短期"

            }

        ]

    }



# 启动脚本

if __name__ == '__main__':

    uvicorn.run(

        "api_server:app",

        host="0.0.0.0",

        port=8000,

        reload=False

    )