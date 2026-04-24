# UI Productization

## 目标
本次处理面向最终客户收敛前端文案与页面表达，统一 RiskWeave 品牌口径，移除比赛化、演示化、开发者导向的用户可见文字。

## 本次处理范围
- `frontend/src/components/app-shell.jsx`
- `frontend/src/components/dashboard-overview.jsx`
- `frontend/src/components/portfolio-view.jsx`
- `frontend/src/components/asset-view.jsx`
- `frontend/src/components/report-view.jsx`
- `frontend/src/components/analyze-workbench.jsx`
- `frontend/src/app/not-found.jsx`
- `frontend/src/app/layout.jsx`

## 处理内容
1. 全站统一品牌名为 `RiskWeave`
2. 顶部品牌说明改为正式产品描述
3. 删除比赛展示、截图、PPT、演示、Phase B 等用户可见表达
4. 将页面标题、区块标题、按钮文案统一为正式产品口吻
5. 为主要结果区块补充正式空状态文案
6. 保留页面结构、信息层级与交互逻辑不变

## 重点变化
- `/dashboard`：改为全局风险概览口吻，去掉比赛展示导向描述
- `/analyze`：改为自选资产分析口吻，去掉脚本实现提示与模式解释腔调
- `/portfolio`：改为组合风险诊断口吻，去掉竞赛展示导向表述
- `/asset/[symbol]`：改为资产画像口吻，去掉最近分析说明中的实现痕迹
- `/report`：改为正式日度风险报告口吻，去掉截图与 PPT 表述
- `not-found`：改为客户可理解的资产不存在提示

## 未改内容
- 页面结构与路由
- 动态分析 API 与模型结果来源
- 图表、数值逻辑与结果生成方式
- 主题与布局体系

## 验证建议
1. 运行 `npm run build`
2. 检查 `/dashboard`、`/analyze`、`/portfolio`、`/asset/AAPL`、`/report`
3. 确认不存在比赛、演示、截图、PPT、开发备注等用户可见文字
4. 确认空状态文案简洁、正式、面向客户
