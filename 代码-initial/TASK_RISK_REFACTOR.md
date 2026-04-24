你现在是一个资深机器学习工程师 + 金融风控产品工程师。请在我当前这套代码仓库基础上进行“最小必要重构”，把它从“股票收益/涨跌预测”改造成“风险状态识别与组合风险诊断”项目，并输出可供后续前后端平台使用的数据结果。

请严格遵守以下要求。

========================
一、项目背景（非常重要）
========================

当前代码仓库原本是基于论文的多股票时空建模框架，主线是：
- 5 支股票联合样本
- 每支股票 30 日滑窗
- 10 维原始特征
- 每维做 FFT，取 5 个频域分量，共 50 维
- 最终每个时间步输入 60 维
- 输入张量为 (batch, 5, 30, 60)
- 模型主结构大体为：
  - raw/fft 分开嵌入
  - TCN / attention
  - 样本内部动态构图
  - GATv2 风格图层
  - classifier 输出每只股票的 logits

当前最佳版本已经具备以下特征：
- 真实 5 股票联合样本，不是伪联合 reshape
- 图关系在样本内部动态计算
- 训练、评估、结果汇总主流程已经跑通
- 当前最佳损失是 BCE-only
- 目前流程可复现，但指标还接近随机上方，不适合继续讲“收益预测/自动交易”

因此项目现在要转型成：
“面向重点资产池/观察池/组合场景的风险状态识别与组合风险诊断系统”。

========================
二、项目新定义（必须统一到代码和注释里）
========================

请把整个项目从“收益预测/涨跌预测”切换为“风险状态识别”：

1. 风险的定义：
风险不等于价格必然下跌。
本项目中的风险，定义为：
“未来 5 个交易日内，波动放大、最大回撤加深、不确定性上升的概率增加”。

2. 项目定位：
- 不做自动交易
- 不承诺收益
- 不输出买卖指令
- 主要用于：
  - 单资产风险评分
  - 多资产联动分析
  - 组合风险诊断
  - 观察池管理
  - 智能报告生成的数据支撑

3. 应用边界：
- 面向小规模重点资产池（默认 5 支股票）
- 面向观察池/组合/投研辅助场景
- 不追求全市场海量实时大图计算

========================
三、总体改造原则
========================

请遵守以下改造原则：

1. 不要大改主模型结构
保留现有：
- 10 raw + 50 FFT
- 时序编码
- 动态图关系
- 分类头
除非必要，不要彻底重写模型。

2. 不要继续围绕“论文收益指标复现”做主目标
不要再把工程主线绑定在：
- Next_Return 的涨跌预测
- Portfolio return / Sharpe 作为主指标
这些可以保留为附录或兼容字段，但不能再作为主任务。

3. 重点改造：
- 标签定义
- 数据流
- 训练任务口径
- 评估指标
- 输出 JSON / CSV
- 平台可用接口数据

4. 代码风格要求：
- 尽量少改动已有目录结构
- 保持可运行
- 新增代码要有清晰注释
- 所有注释、docstring、日志文案统一使用“risk / risk state / risk scoring / portfolio diagnosis”等口径
- 不要再出现“return prediction / profit prediction / autonomous trading”作为主表述

========================
四、必须完成的改造任务
========================

--------------------------------
任务 1：改造预处理逻辑，新增风险标签
--------------------------------

请重点修改 preprocess_raw_data.py（如果你认为更合理，也可以拆出 build_risk_labels.py，但默认优先在现有预处理文件上改）。

当前已有：
- Open, High, Low, Close, Volume
- Return
- SMA_5
- SMA_10
- RSI_14
- Volatility
- Next_Return
- Label = 1[Next_Return > 0]

请新增以下字段：

1. Future_5D_Return
定义：
Future_5D_Return = Close(t+5) / Close(t) - 1

2. Future_5D_Volatility
定义：
未来 5 个交易日收益率的标准差（或实现波动率）
可使用：
std(Return[t+1:t+5])

3. Future_5D_MDD
定义：
未来 5 个交易日相对于当前 Close 的最大回撤
即未来 5 日窗口中最差价格相对于当前价格的跌幅

4. Risk_Label
默认定义为混合风险标签：
Risk_Label = 1，当以下任一条件满足：
- Future_5D_Volatility 高于训练集/历史分位阈值（建议 0.75 分位）
- Future_5D_MDD 低于某个回撤阈值（例如 -0.05），或低于历史分位阈值

要求：
- 参数化支持 volatility quantile threshold / mdd threshold
- 默认值要合理
- 在日志中打印正负样本比例
- 最终输出 CSV 中同时保留：
  - Return_Label（旧标签）
  - Risk_Label（新标签）
这样方便兼容和对比

--------------------------------
任务 2：改造 dataset.py，使其支持风险任务
--------------------------------

当前 dataset 是按 Start_Date 聚合 5 支股票，构造成联合样本，然后对 10 维特征做 FFT 扩展。

请保留这一逻辑，但做以下修改：

1. 支持 label_col 参数
默认改为：
label_col = "Risk_Label"

2. 返回 metadata
除了张量和标签外，请额外保留/返回每个样本的重要元信息，至少包括：
- Start_Date
- Stock symbols
- Future_5D_Return
- Future_5D_Volatility
- Future_5D_MDD
- Return_Label
- Risk_Label

这样方便 evaluate.py 和后续导出页面 JSON。

3. FFT 扩展逻辑保留
不要删除原始 10 维和 FFT 50 维的双通道设计。

4. 尽量不要破坏现有真实联合样本语义
每个样本天然包含 5 支股票，图关系仍在样本内部构建。

--------------------------------
任务 3：统一 model.py 的任务口径
--------------------------------

请修改 model.py，但以“最小改动”为原则。

必须完成：

1. 将所有注释 / docstring / 说明文案从：
- return prediction
- next-day up/down prediction
- profit / trading
改为：
- risk state classification
- future risk scoring
- portfolio risk diagnosis support

2. forward 支持可选返回中间表征
建议增加参数，例如：
return_features: bool = False

当 return_features=True 时，返回：
- logits
- stock embeddings / temporal embeddings
- graph outputs（如果方便）

目的：
后续用于：
- 联动关系图
- 解释性展示
- 组合风险贡献分析

3. 不要大改模型结构
保留当前：
- raw / fft embedding
- temporal encoder
- dynamic graph construction
- graph layer
- classifier head

--------------------------------
任务 4：改造 training.py，使其成为“风险任务训练器”
--------------------------------

请修改 training.py，实现以下目标：

1. 默认任务切换为 Risk_Label
- dataset 默认使用 label_col="Risk_Label"

2. 默认损失为 BCE-only
- contrastive_weight 默认 0
- focal_weight 默认 0
- bce_weight 默认 1

3. 支持 pos_weight
因为 Risk_Label 可能类别不平衡，请：
- 自动根据训练集正负样本比例计算 pos_weight
- 允许通过参数覆盖

4. 训练日志中增加以下统计：
- risk positive ratio
- validation AUC / F1 / precision / recall
- best threshold
- 每 epoch 的 loss / metrics

5. 不要删除现有阈值搜索逻辑
现有基于验证集选阈值的逻辑可以保留，并继续将最佳 threshold 写入 checkpoint

6. 训练输出目录结构清晰
例如：
outputs/
  checkpoints/
  logs/
  config.json
  training_summary.json

--------------------------------
任务 5：重写 evaluate.py 的核心评估方向
--------------------------------

这是本次改造的重点之一。

当前 evaluate.py 里如果有以收益回测为主的逻辑，请改成“风险验证优先，收益指标降级为附加项”。

要求输出以下结果：

A. 分类评估
至少输出：
- Accuracy
- Precision
- Recall
- F1
- AUC
- Confusion Matrix
- ROC curve
- PR curve（建议新增）

B. 风险分层评估（必须做）
将 test 样本按 risk_score 分成至少 3 组：
- low risk
- medium risk
- high risk

对每组统计未来：
- Future_5D_Volatility 的均值 / 中位数
- Future_5D_MDD 的均值 / 中位数
- Future_5D_Return 的均值（可选）
并输出表格与图

目标：
验证高风险组确实对应更高波动、更深回撤

C. Top-K 风险命中分析（必须做）
例如：
- top 10% risk score 样本
- top 20% risk score 样本
统计这些样本的未来波动/回撤是否显著更差

D. 股票级指标
输出每只股票：
- AUC
- F1
- high-risk hit rate
- avg future volatility in top-risk group
- avg future mdd in top-risk group

E. 收益类指标降为附录（可选保留）
如果已有：
- portfolio return
- sharpe
- calmar
可以保留到一个 appendix / optional section 中，但不要作为主结果摘要

输出文件建议包括：
- evaluation_summary.csv
- per_stock_risk_metrics.csv
- risk_group_stats.csv
- topk_risk_hits.csv
- predictions_with_meta.csv
- confusion_matrix.png
- roc_curve.png
- pr_curve.png
- risk_group_boxplot.png 或 risk_group_barplot.png

--------------------------------
任务 6：清理/改造 results.py，只保留正式比赛可用图表
--------------------------------

请检查 results.py，把所有不严谨、不正式、随机示例、占位逻辑删掉。

只保留正式可展示结果，建议最终生成以下图表：

1. 训练/验证 loss 曲线
2. 主模型 vs baseline 的 AUC/F1 对比图
3. 风险分组后的 Future_5D_Volatility / Future_5D_MDD 对比图
4. 每只股票的风险指标对比图
5. 可选：联动热力图或组合风险贡献图

注意：
- 不要再出现随机 baseline、随机注意力热力图、伪示例数据
- 所有图必须来自真实评估结果文件

--------------------------------
任务 7：新增组合风险诊断脚本
--------------------------------

请新增一个脚本，建议命名为：
build_portfolio_analysis.py

功能：
输入：
- 某一时刻 / 某一批样本的各股票 risk_score
- 用户组合权重（若无则可默认等权）

输出：
- portfolio_risk_score
- portfolio_risk_level
- risk_contribution_by_asset
- concentration_score
- concentration_warning
- suggested_actions

建议公式：
PortfolioRisk =
  加权单资产风险 +
  联动放大项 +
  集中度惩罚项

其中：
- 单资产风险：sum(w_i * risk_i)
- 联动项：sum(w_i * w_j * relation_ij)
- 集中度项：例如 Herfindahl 指数或最大单资产占比

需要输出成：
- portfolio_analysis.json
- portfolio_analysis.csv

--------------------------------
任务 8：新增平台演示输出脚本
--------------------------------

请新增一个脚本，建议命名为：
export_demo_json.py

目的：
将评估结果导出成平台原型可直接使用的 JSON 数据。

至少输出以下文件：

1. market_overview.json
字段建议：
- date
- market_risk_score
- high_risk_assets_count
- avg_risk_score
- top_risk_assets
- sector_risk_heat（若暂无行业信息可先用股票列表模拟）
- relation_matrix

2. asset_detail_<SYMBOL>.json
字段建议：
- symbol
- recent_close_series
- recent_risk_score_series
- current_risk_score
- current_risk_level
- future_risk_summary
- explanation_tags
- related_assets_topk

3. portfolio_analysis.json
字段来自 build_portfolio_analysis.py

4. daily_report.json
字段建议：
- summary
- key_risk_alerts
- risky_assets
- portfolio_commentary
- suggested_actions

要求：
- JSON 结构清晰、字段命名稳定
- 便于后续前端直接读取
- 如果某些字段暂时无法精确生成，可先生成规则化占位字段，但必须基于真实模型输出，不允许纯随机

--------------------------------
任务 9：为未来前后端部署预留接口设计说明
--------------------------------

请新增一个文档，例如：
API_CONTRACT.md

内容包括建议的后端接口草案（即使现在不实现 HTTP 服务，也要先定义好输入输出）：

建议接口：

1. GET /api/market-overview
返回 market_overview.json 对应结构

2. GET /api/asset/<symbol>
返回 asset_detail_<symbol>.json

3. POST /api/portfolio/analyze
输入：
{
  "positions": [
    {"symbol": "AAPL", "weight": 0.2},
    ...
  ]
}
输出：
portfolio_analysis.json 结构

4. GET /api/report/daily
返回 daily_report.json

请在文档中说明：
- 每个接口字段定义
- 数据来源于哪个脚本/CSV/JSON
- 后续若做 Flask/FastAPI，该如何接入

========================
五、非目标（不要做）
========================

请不要做以下事情：

1. 不要把项目继续朝“自动交易/收益承诺”方向写
2. 不要强行把当前工程改成全市场几千资产的大图系统
3. 不要彻底推倒重写模型
4. 不要引入大量与当前仓库无关的新框架
5. 不要为了追论文数值大规模乱改主结构

========================
六、输出要求
========================

请你完成后给出：

1. 修改后的文件列表
2. 每个文件做了什么改动
3. 新增了哪些文件
4. 新的运行命令
5. 训练、评估、导出演示 JSON 的完整执行顺序
6. 如果有需要我人工确认的点，请集中列出，不要一边改一边频繁打断

========================
七、验收标准（必须满足）
========================

请以以下标准验收：

1. 代码可以从“原始日线 CSV”一路跑到：
- 风险标签生成
- 联合样本训练
- 风险评估
- 结果图表
- 页面 JSON 输出

2. 训练任务已经默认使用 Risk_Label，而不是 Return_Label

3. evaluate.py 的主结果已经围绕：
- AUC / F1
- 风险分层
- Top-K 风险命中
而不是收益回测

4. 至少能输出以下 JSON：
- market_overview.json
- asset_detail_AAPL.json（或任一股票）
- portfolio_analysis.json
- daily_report.json

5. 所有注释、说明、日志口径已经统一为“风险状态识别 / 组合风险诊断”

========================
八、如果你需要做具体实现选择，请遵循的优先级
========================

优先级从高到低：
1. 保证代码自洽、可跑通
2. 保证任务口径从收益预测成功切换到风险识别
3. 保证评估输出能支撑比赛材料
4. 保证 JSON 输出能支撑后续前端原型
5. 最后才是局部优化和代码美化

请开始改造。