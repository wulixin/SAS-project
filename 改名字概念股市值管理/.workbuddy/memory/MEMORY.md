# 长期记忆

## 项目背景
用户是A股市场金融研究者，专注控股权变更与并购套利研究。目前正在研究"并购六条"政策对A股控股权转移溢价的影响（DID分析）。

## 本项目：改名字概念股分析
- **路径**：/Users/wulixin/Documents/GitHub/SAS-project/改名字概念股市值管理/
- **目的**：分析深交所A股简称变更+全称变更与股价表现相关性
- **数据**：4个Excel文件 + df_all.csv（行情、简称变更、全称变更、A股列表）

## 关键经验教训
1. **Python f-string + JS 混合模板是大坑**：Chart.js 配置用 Python f-string 模板生成时，`{{`/`}}` 逃义规则复杂（`}}` 输出 1 个 `}`，`}}}}` 输出 2 个 `}`），极易出现不成对大括号导致 JS 语法错误。2026-04-24 尝试多次修复失败。

2. **正确解法：用 Plotly 代替 Chart.js 做气泡图**：
   - Plotly 的 `pio.to_html()` 在 Python 端生成完整自包含 HTML div
   - 不需要任何 JS 模板逃逸，零错误
   - 支持悬停详情、缩放、拖拽，比 Chart.js 更专业
   - 气泡图用 `go.Scatter(mode='markers')`，大小用 `marker.size` 控制
   - `customdata` + `hovertemplate` 实现多字段悬停

3. **Plotly HTML 嵌入方式**：日视图用 `include_plotlyjs="cdn"`（加载一次），月视图用 `include_plotlyjs=False`（复用已加载的 Plotly.js）

4. **Python 版本**：项目脚本使用 Python f-string 语法（`f"""..."""`），兼容 Python 3.6+

## 用户偏好
- 偏好结构化 Excel 输出
- 分步骤协作：先生成框架，再手动整理
- 习惯用中文交互
