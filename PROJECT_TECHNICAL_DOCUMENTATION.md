# 股票风险状态识别与组合风险分析平台技术文档

## 目录
- [1. 项目概述](#1-项目概述)
- [2. 项目整体功能](#2-项目整体功能)
- [3. 项目整体架构](#3-项目整体架构)
- [4. 详细工作流](#4-详细工作流)
- [5. 模型与算法详细说明](#5-模型与算法详细说明)
- [6. 代码文件说明](#6-代码文件说明)
- [7. 输入输出与核心产物说明](#7-输入输出与核心产物说明)
- [8. 跑通项目的完整流程与命令](#8-跑通项目的完整流程与命令)
- [9. 平台功能与展示逻辑](#9-平台功能与展示逻辑)
- [10. 商业分析同学需要理解的重点](#10-商业分析同学需要理解的重点)
- [11. 项目优势、亮点与创新点](#11-项目优势亮点与创新点)
- [12. 当前局限与后续可拓展方向](#12-当前局限与后续可拓展方向)

---

## 1. 项目概述

### 1.1 项目是什么
本项目是一个面向小型股票观察池和小型投资组合的**风险状态识别与组合风险分析平台**。项目的核心不是做单纯的涨跌预测，也不是构建自动交易系统，而是围绕“未来短期风险是否上升”这一问题，构建一套可以从原始股票数据出发，最终生成模型结果、分析结论、组合诊断、结构化 JSON 和前端展示页面的完整系统。

当前项目已经具备以下关键能力：
- 对多只股票的历史数据进行统一预处理
- 基于未来 5 个交易日的波动率与最大回撤构造风险标签
- 通过多股票联合样本训练风险识别模型
- 对单资产和组合进行风险诊断
- 输出面向平台页面的结构化 JSON
- 支持交互式选择 1 到 5 支股票做动态分析
- 支持 latest_runtime 目录，作为平台级最新运行结果

### 1.2 解决什么问题
传统股票类项目经常聚焦于“明天涨还是跌”“收益率是否为正”“价格会不会上涨”这类方向。但在真实金融场景、比赛展示场景和投研辅助场景中，很多时候更重要的问题并不是收益最大化，而是：
- 当前这只股票未来一段时间是否更可能出现波动扩张
- 当前这只股票未来一段时间是否更可能承受更深回撤
- 当前选定的几个资产组合在一起时，风险是否被放大
- 组合的风险主要由哪几只资产贡献
- 对于一个观察池，今天最值得重点关注的高风险资产有哪些

本项目就是围绕这些问题展开的。

### 1.3 目标用户是谁
项目面向的用户和使用场景包括：
- 投资风险监控场景中的观察池分析
- 小型组合的风险诊断与复盘
- 投研辅助和研究展示
- 教学演示和课程项目展示
- 商业分析、产品包装、比赛答辩展示
- 非交易型金融科技产品原型验证

### 1.4 与普通价格预测项目的区别
本项目与普通价格预测项目的区别主要体现在以下几个方面：

| 维度 | 普通价格预测项目 | 本项目 |
| --- | --- | --- |
| 核心任务 | 预测价格或涨跌 | 识别风险状态 |
| 标签定义 | 收益率正负、价格方向 | 未来 5 日波动扩张与回撤风险 |
| 输出含义 | 涨跌信号 | 风险评分、风险等级、风险命中 |
| 资产视角 | 常见为单股票 | 同时支持单资产与多资产联合 |
| 结果表达 | 指标或预测值 | 指标、组合分析、JSON、前端平台 |
| 应用场景 | 偏交易预测 | 偏风险监控、组合诊断、展示平台 |

### 1.5 现实意义与商业化潜力
本项目具备较强的现实表达能力和商业化叙事空间，原因包括：
- 风险识别比收益预测更容易与真实业务场景对接
- 组合诊断、风险贡献、关系矩阵等输出适合产品化包装
- JSON 输出和 latest_runtime 机制使系统具备平台化展示能力
- 可解释的风险等级和摘要文本，便于商业同学转化为业务语言
- 支持用户自选股票与权重分析，具备交互式产品原型价值

从比赛和项目展示角度，它不是一个“模型分数演示器”，而是一套**从数据到模型到分析再到平台页面的完整风险产品雏形**。

---

## 2. 项目整体功能

本项目当前已经形成较为完整的功能链条，核心模块如下。

### 2.1 原始股票数据读取与预处理
**作用**：读取 Yahoo Finance 风格 CSV，进行日期清洗、字段规范化、共同交易日对齐、技术指标生成和风险标签准备。

**解决的问题**：
- 原始 CSV 格式不统一
- 多只股票日期不一致
- 训练前缺少统一特征和统一标签

**输入**：
- `raw_data/universe_v1/*.csv`
- `代码-initial/configs/ticker_universe_v1.json`

**输出**：
- `processed_stock_sequences_universe_v1.csv`
- `primitive_daily_data_universe_v1.csv`

**衔接关系**：
- 为 `dataset.py` 提供训练样本表
- 为 `evaluate.py` 和 `build_portfolio_analysis.py` 提供基础字段
- 为 latest runtime 刷新提供基础数据来源

### 2.2 技术指标构建
**作用**：从 OHLCV 原始价格量数据中构造基础特征集。

当前基础 10 维特征包括：
- Open
- High
- Low
- Close
- Volume
- Return
- SMA_5
- SMA_10
- RSI_14
- Volatility

**解决的问题**：
- 仅用价格序列信息不足以表达状态变化
- 风险识别需要结合价格变化、趋势和波动水平

**输入**：原始日线 OHLCV

**输出**：10 维基础特征序列

**衔接关系**：
- 被写入 `Sequence`
- 后续由 `dataset.py` 进一步做 FFT 扩维，形成 60 维输入

### 2.3 风险标签生成
**作用**：围绕未来 5 个交易日的风险验证字段构造 `Risk_Label`。

当前生成的未来字段包括：
- `Future_5D_Return`
- `Future_5D_Volatility`
- `Future_5D_MDD`
- `Return_Label`
- `Risk_Label`

**解决的问题**：
- 将传统“涨跌预测”重构为“风险状态识别”任务
- 为风险模型提供更合理的监督目标

**输入**：价格序列、收益率序列

**输出**：风险标签与未来验证字段

**衔接关系**：
- `training.py` 默认以 `Risk_Label` 为训练目标
- `evaluate.py` 基于这些字段进行风险分层和 Top-K 风险命中分析

### 2.4 多股票滑窗样本构建
**作用**：将日度数据构造成以滑动窗口为单位的训练样本。

**设计方式**：
- 窗口长度为 30 个交易日
- 每个窗口对应一个 `Start_Date`、`End_Date`、`Prediction_Date`
- 每个 `Start_Date` 下包含多只股票的对应窗口样本

**解决的问题**：
- 将日度表转为深度学习可消费的时间序列样本
- 为多股票联合建模提供统一样本结构

**输入**：按股票对齐后的日度特征表

**输出**：`processed_stock_sequences*.csv`

### 2.5 数据集封装
**作用**：将预处理后的 CSV 转为 PyTorch 数据集对象。

**功能**：
- 读取 `Sequence`
- 做归一化
- 可选加噪声增强
- 对 10 维基础特征做 FFT 扩维
- 按 `Start_Date` 聚合成 grouped sample

**输出张量**：
- 形状为 `(num_stocks, seq_len, feature_dim)`
- 当前 Universe v1 下为 `(12, 30, 60)`

### 2.6 风险识别模型训练
**作用**：训练多资产联合风险识别模型。

**解决的问题**：
- 识别未来风险状态
- 学习时间模式与股票间关系模式

**输入**：
- grouped sample
- `Risk_Label`

**输出**：
- `best_model.pth`
- `last_good_model.pth`
- 分阶段 checkpoint
- 训练日志与训练曲线
- `training_summary.json`

### 2.7 模型评估与结果分析
**作用**：基于测试集生成风险预测结果和可解释指标。

**核心输出**：
- `evaluation_summary.csv`
- `predictions_with_meta.csv`
- `risk_group_stats.csv`
- `topk_risk_hits.csv`
- `per_stock_risk_metrics.csv`
- ROC、PR、混淆矩阵、风险分组图

**解决的问题**：
- 不是只看单一准确率，而是从排序能力、召回、命中、高风险组表现等多个维度评价风险识别模型

### 2.8 单资产风险分析
**作用**：对某一只股票生成独立的风险状态分析结果。

**输出内容**：
- 当前风险评分
- 风险等级
- 最近 10 期风险变化
- 单股指标
- 解释标签与摘要文本

### 2.9 组合风险分析
**作用**：对选定 2 到 5 支股票构成的组合进行联合风险诊断。

**输出内容**：
- 组合风险分数
- 风险等级
- 分散化惩罚
- 集中度
- 风险贡献度
- 关系矩阵
- 建议动作

### 2.10 风险贡献度分析
**作用**：将组合风险拆解到资产层面，解释“组合风险主要由谁贡献”。

### 2.11 风险等级映射
**作用**：将连续风险分数映射为 `Low / Medium / High`，便于展示与业务表达。

### 2.12 每日摘要、市场概览、资产详情 JSON 导出
**作用**：将模型与分析结果转为前端可直接读取的 JSON。

### 2.13 平台运行时数据刷新
**作用**：维护 `latest_runtime`，使平台主页面和最新交互分析自然衔接。

### 2.14 交互式组合分析
**作用**：支持用户动态选择 1 到 5 支股票，并按指定权重获得实时分析结果。

### 2.15 前端/展示端数据支撑能力
**作用**：将复杂风险分析结果包装为适合竞赛页面、截图和答辩展示的数据结构。

---

## 3. 项目整体架构

### 3.1 数据层
数据层负责定义“项目以什么数据为基础，生成什么中间数据和产物”。

主要组成如下：
- 原始数据：`raw_data/universe_v1/*.csv`
- 配置文件：`代码-initial/configs/ticker_universe_v1.json`
- 预处理样本：`processed_stock_sequences_universe_v1.csv`
- 原始日度表：`primitive_daily_data_universe_v1.csv`
- 训练结果：`risk_universe_v1_outputs/checkpoints/`
- 评估结果：`risk_universe_v1_outputs/evaluation_results/`
- 交互分析结果：`risk_universe_v1_outputs/interactive_analysis/`
- 最新运行结果：`risk_universe_v1_outputs/latest_runtime/`

### 3.2 算法层
算法层负责把“原始股票时间序列”转成“风险评分与风险诊断”。

主要组成包括：
- 风险标签定义逻辑
- 10 维基础特征构建
- FFT 频域扩维到 60 维
- 多股票 grouped sample 构建
- 时序建模模块
- 股票关系图模块
- BCE 为主的风险分类训练
- 阈值选择机制
- 风险分组、Top-K 命中和组合分析逻辑

### 3.3 应用层
应用层负责把模型结果转成可直接理解和可直接展示的分析结果。

包括：
- 市场概览
- 单资产详情
- 组合风险分析
- 每日报告
- 动态交互分析
- latest runtime 同步

### 3.4 展示层 / 平台层
展示层负责把结构化输出供前端页面读取和展示。

当前前端页面包括：
- `/dashboard`
- `/analyze`
- `/portfolio`
- `/asset/[symbol]`
- `/report`

### 3.5 从原始数据到平台输出的全链路
```text
原始股票 CSV
    ↓
配置股票池与起始日期
    ↓
preprocess_raw_data.py
    ↓
processed_stock_sequences_universe_v1.csv
primitive_daily_data_universe_v1.csv
    ↓
dataset.py
    ↓
多股票 grouped sample: (num_stocks, 30, 60)
    ↓
model.py + training.py
    ↓
best_model.pth + training_summary.json
    ↓
evaluate.py
    ↓
predictions_with_meta.csv
risk_group_stats.csv
per_stock_risk_metrics.csv
topk_risk_hits.csv
evaluation_summary.csv
    ↓
build_portfolio_analysis.py / export_demo_json.py
    ↓
portfolio_analysis.json
market_overview.json
daily_report.json
asset_detail_*.json
    ↓
run_selected_portfolio_analysis.py / update_daily_data.py
    ↓
interactive_analysis/ + latest_runtime/
    ↓
前端页面展示与动态分析
```

---

## 4. 详细工作流

### 4.1 数据准备阶段
#### 4.1.1 原始数据来源
当前项目原始数据采用 Yahoo Finance 风格的日频历史 CSV，存放在：
- `raw_data/universe_v1/`

Universe v1 当前包含 12 支股票：
- AAPL
- MSFT
- GOOGL
- AMZN
- META
- NVDA
- TSLA
- AMD
- JPM
- XOM
- UNH
- COST

#### 4.1.2 股票池配置
股票池由：
- `代码-initial/configs/ticker_universe_v1.json`
控制。

该配置文件定义了：
- 股票池名称
- 起始日期
- 股票列表
- 默认演示观察池
- 最少/最多可选资产数量
- 数据频率

#### 4.1.3 日期过滤与对齐
在 `preprocess_raw_data.py` 中，系统会：
1. 读取配置的股票列表
2. 从 `raw_data_dir` 中找到对应 CSV
3. 过滤 `start_date` 之后的数据
4. 取所有股票的共同交易日交集
5. 以共同交易日为基础继续生成特征和样本

这样做的目的，是保证多股票样本在时间上完全对齐，便于后续图建模和 grouped sample 构造。

### 4.2 预处理阶段
`preprocess_raw_data.py` 是整个离线数据准备的起点。

#### 4.2.1 技术指标生成
对每只股票，脚本会先从 Close 和 Return 出发生成：
- Return
- SMA_5
- SMA_10
- RSI_14
- Volatility

再与 OHLCV 拼接，形成 10 维基础特征。

#### 4.2.2 未来 5 日验证字段生成
脚本会额外生成：
- `Future_5D_Return`
- `Future_5D_Volatility`
- `Future_5D_MDD`

这些字段的目的不是给模型输入未来信息，而是用于：
- 生成标签
- 评估风险分层是否真实有效
- 做组合风险分析与后验解释

#### 4.2.3 Risk_Label 构造逻辑
当前风险标签遵循如下规则：
- 使用样本级 `Prediction_Date` 定义训练区间
- 仅使用训练样本来估计未来 5 日波动率阈值
- 只有未来 5 日窗口完全落在训练区间内的样本才参与阈值估计
- 若样本满足以下任一条件，则记为高风险：
  - `Future_5D_Volatility` 高于训练集波动率分位阈值
  - `Future_5D_MDD` 低于给定回撤阈值

这使得 `Risk_Label` 不再等价于“未来涨跌方向”，而是更接近“未来短期风险是否扩张”。

#### 4.2.4 滑动窗口构造
脚本以 30 个交易日为窗口，构造序列样本。

每个样本包含：
- `Start_Date`
- `End_Date`
- `Prediction_Date`
- `Stock`
- `Sequence`
- `Label`
- `Return_Label`
- `Risk_Label`
- `Next_Return`
- `Future_5D_Return`
- `Future_5D_Volatility`
- `Future_5D_MDD`

#### 4.2.5 预处理输出
预处理阶段主要输出两类 CSV：
1. `processed_stock_sequences_universe_v1.csv`
2. `primitive_daily_data_universe_v1.csv`

前者用于训练与评估，后者用于保留原始日度级信息和后续分析参考。

### 4.3 数据集构建阶段
`dataset.py` 负责把预处理后的样本表转成模型可用张量。

#### 4.3.1 读取方式
`StockSequenceDataset` 直接读取 `processed_stock_sequences*.csv`。

#### 4.3.2 grouped sample 的核心逻辑
项目当前采用**按 `Start_Date` 聚合**的多股票样本方案。也就是说：
- 同一个 `Start_Date` 下
- 每只股票各有一条窗口序列
- 这些股票共同组成一个联合样本

这样做的结果是：
- 每个 batch item 对应同一个时间窗口下的多资产联合状态
- 图模块中的股票节点关系才有明确语义

#### 4.3.3 为什么最终输入是 `(num_stocks, seq_len, feature_dim)`
这是项目从“伪联合路径”改到“真实联合样本”的关键设计。

以前常见的草稿写法是：
- 先单股票建样本
- 再在 batch 维上假设相邻若干条样本可以拼成股票图

当前实现已经改成：
- 一个样本天然就是多股票联合样本
- 输入形状明确为 `(num_stocks, 30, 60)`

这样图建模才真正对应“同一时间窗口内的股票关系”。

#### 4.3.4 FFT 扩维逻辑
当前每只股票的基础序列是 `(30, 10)`。

在 `dataset.py` 中，脚本会：
- 对每一个原始特征做 FFT
- 取前 5 个频率分量
- 一共得到 `10 * 5 = 50` 个频域特征
- 再与原始 10 维拼接，形成 `60` 维输入

所以最终输入特征维度为：
- 10 原始特征
- 50 FFT 频域特征
- 合计 60 维

#### 4.3.5 数据划分方式
当前数据集划分方式为：
- train: 70%
- val: 15%
- test: 15%

划分对象不是单条股票记录，而是 grouped sample 序列集合。

### 4.4 模型训练阶段
`training.py` 负责训练主模型。

#### 4.4.1 模型输入输出
输入：
- `x`: `(batch, num_stocks, seq_len, feature_dim)`
- 当前 Universe v1 实际是 `(batch, 12, 30, 60)`

输出：
- `logits`: `(batch, num_stocks)`
- 每只股票一个二分类 logit，对应风险状态预测

#### 4.4.2 模型整体流程
训练时模型主要经历以下步骤：
1. 读取 grouped sample
2. 将 60 维特征拆为：
   - 前 10 维基础特征
   - 后 50 维 FFT 特征
3. 分别做嵌入后融合
4. 加入位置编码
5. 通过多层时间模块进行建模
6. 将每只股票的时间表示汇总为股票级表示
7. 基于股票表示构造动态图
8. 通过图模块建模股票间关系
9. 展平后进入分类头
10. 输出每只股票的风险 logit

#### 4.4.3 损失函数设计
当前训练脚本中支持：
- BCEWithLogitsLoss
- Focal Loss
- Contrastive Loss

当前风险主线默认采用：
- `Risk_Label`
- BCE 优先
- 自动 `pos_weight`
- `contrastive_weight` 默认为 0 或极低

各项作用如下：
- `pos_weight`：缓解正负样本不平衡
- `label_smoothing`：减少模型过度自信
- `focal_loss`：在极端不平衡场景下可强化难样本学习
- `contrastive_loss`：辅助表示学习，但当前主线强调稳定性，因此不是主损失

#### 4.4.4 学习率调度与训练稳定机制
当前训练脚本包含以下机制：
- warmup
- AdamW with gradient centralization
- CosineAnnealingWarmRestarts
- ReduceLROnPlateau
- gradient accumulation
- AMP 混合精度
- early stopping
- last good checkpoint 回退

这些机制的设计目标是：
- 在较复杂的多资产图模型下维持训练稳定
- 避免梯度发散
- 尽量减少塌缩和训练异常

#### 4.4.5 训练输出
训练完成后会输出：
- `best_model.pth`
- `last_good_model.pth`
- 中途 checkpoint
- `train_log_detailed.csv`
- `training_curves.png`
- `config.json`
- `training_summary.json`

当前 Universe v1 训练摘要为：
- `epochs_ran = 47`
- `best_val_acc = 0.8172`
- `best_val_auc = 0.8072`
- `best_val_f1 = 0.6364`
- `best_decision_threshold = 0.58`

### 4.5 模型评估阶段
`evaluate.py` 负责将训练好的模型转为正式评估结果。

#### 4.5.1 checkpoint 加载
评估时优先加载：
- `best_model.pth`

也支持显式传入：
- `--checkpoint-path`

#### 4.5.2 predictions_with_meta.csv 的生成
评估脚本会：
1. 使用测试集前向推理
2. 得到每只股票的 `Risk_Logit`
3. 转成 `Risk_Score`
4. 根据决策阈值得到 `Pred_Label`
5. 再把预测结果与 metadata 拼接，导出 `predictions_with_meta.csv`

其中包含至少以下字段：
- `Prediction_Date`
- `Start_Date`
- `End_Date`
- `Stock`
- `Risk_Label`
- `Risk_Score`
- `Pred_Label`
- `Future_5D_Return`
- `Future_5D_Volatility`
- `Future_5D_MDD`
- 兼容字段 `Return_Label` 和 `Next_Return`

#### 4.5.3 Risk_Score / Pred_Label / Risk_Group
- `Risk_Score`：logit 经过 sigmoid 后的风险概率
- `Pred_Label`：根据阈值得到的高风险或低风险预测
- `Risk_Group`：通常按风险分数分成 `Low / Medium / High` 分组，用于评估和平台展示

#### 4.5.4 主要评估结果
评估阶段会生成：
- `evaluation_summary.csv`
- `risk_group_stats.csv`
- `topk_risk_hits.csv`
- `per_stock_risk_metrics.csv`
- `confusion_matrix.png`
- `roc_curve.png`
- `pr_curve.png`
- `risk_group_barplot.png`

当前 Universe v1 的关键测试指标为：
- Acc = 0.7842
- Precision = 0.6738
- Recall = 0.5565
- F1 = 0.6095
- AUC = 0.7639
- Decision_Threshold = 0.58

### 4.6 组合分析与平台输出阶段
#### 4.6.1 从单股票预测到组合分析
`build_portfolio_analysis.py` 会读取 `predictions_with_meta.csv`，选择最新截面，对各资产风险进行组合层面的聚合。

#### 4.6.2 关系矩阵和风险贡献度
当前关系矩阵主要基于历史 `Risk_Score` 序列相关性构造。随后脚本会结合：
- 资产权重
- 单资产风险评分
- 平均相关度

计算：
- `portfolio_risk_score`
- `portfolio_risk_level`
- `risk_contribution_by_asset`
- `concentration_score`
- `diversification_penalty`

#### 4.6.3 JSON 导出
`export_demo_json.py` 会将评估与组合分析结果输出为：
- `market_overview.json`
- `asset_detail_<SYMBOL>.json`
- `daily_report.json`
- `portfolio_analysis.json`

这些 JSON 就是前端页面和展示层读取的核心数据源。

### 4.7 运行时更新阶段
`update_daily_data.py` 的作用不是改模型结构，而是维护平台的最新运行结果。

#### 4.7.1 update_daily_data.py 做了什么
它主要做以下事情：
- 读取 Universe v1 配置
- 校验原始数据是否完整
- 必要时重跑 `preprocess_raw_data.py`
- 调用 `build_portfolio_analysis.py`
- 调用 `export_demo_json.py`
- 对 latest runtime 的 JSON 进行产品化摘要增强
- 同步最近一次交互分析结果到 latest runtime
- 写出 `runtime_manifest.json`

#### 4.7.2 latest_runtime 目录作用
`latest_runtime` 是平台主页面面向最新结果的稳定读取位置。

其中典型文件包括：
- `market_overview.json`
- `portfolio_analysis.json`
- `daily_report.json`
- `asset_detail_*.json`
- `latest_selected_summary.json`
- `latest_selected_report.json`
- `runtime_manifest.json`

这些文件主要供：
- `/dashboard`
- `/portfolio`
- `/report`
- `/asset/[symbol]`
读取。

---

## 5. 模型与算法详细说明

### 5.1 任务定义
本项目将任务定义为**风险状态识别**，而不是价格方向预测。

风险在这里表示：
> 在未来短期窗口内，股票更可能出现更高波动、更深回撤或更高不确定性。

这使得模型输出更适合：
- 风险监控
- 投研辅助
- 组合诊断
- 平台化产品表达

### 5.2 标签定义
当前核心标签是 `Risk_Label`。

其构造思想是：
- 先计算未来 5 日波动率和未来 5 日最大回撤
- 再用训练样本内部估计的波动率分位阈值和固定回撤阈值来标记高风险状态

这意味着模型并不是在学“涨跌”，而是在学“未来短期风险是否抬升”。

### 5.3 输入特征说明
当前模型输入由两部分构成：
1. 10 维基础特征
2. 50 维 FFT 扩展特征

合计 60 维。

基础特征包括：
- OHLCV
- 收益率
- 短期均线
- RSI
- 波动率

FFT 扩维使模型不仅看到时域变化，还能看到频域信息，从而更好捕捉序列中的波动节律和结构性模式。

### 5.4 样本组织方式
项目当前采用多股票 grouped sample，而不是单股票独立样本。

原因是：
- 组合风险本身就是多资产问题
- 股票之间存在关系和联动
- 如果每次只看单股票，很难表达组合层面风险结构

因此模型输入被组织成：
- `(num_stocks, seq_len, feature_dim)`

当前 Universe v1 下为：
- `(12, 30, 60)`

### 5.5 模型结构
当前主模型的主要结构如下：

#### 5.5.1 特征嵌入
- 前 10 维基础特征走一条嵌入线
- 后 50 维 FFT 特征走另一条嵌入线
- 然后融合到统一嵌入空间

#### 5.5.2 位置编码
模型为每个时间步加入：
- 正弦位置编码
- 可学习位置编码

#### 5.5.3 TCN 与注意力时间模块
时间模块结合：
- Dilated TCN
- 线性多头注意力
- FFN 与 LayerNorm

这样既能提取局部模式，也能保留全局时间依赖。

#### 5.5.4 图模块
股票间关系通过动态图构建：
- 每只股票先得到时间汇总后的股票级表示
- 再根据股票表示计算相似性
- 相似性矩阵作为图邻接关系
- 通过 GATv2 风格图层更新股票节点表示

#### 5.5.5 分类头
图输出被展平后输入分类头，最终对每只股票输出一个二分类 logit。

### 5.6 输出含义
模型直接输出：
- `logits`

后处理后得到：
- `Risk_Score`
- `Pred_Label`
- `Risk_Group`

这三层输出分别对应：
- 连续风险概率
- 二元高低风险判断
- 分组展示级别

### 5.7 相对普通 LSTM / MLP / 单股票分类器的优势
相对于普通单股票模型，当前方案的优势主要在于：
- 同时建模时间模式和股票关系
- 支持多资产联合样本
- 能更自然地延伸到组合分析
- 能输出更适合平台展示的结构化结果
- 风险标签更符合实际风险监控场景

---

## 6. 代码文件说明

### 6.1 preprocess_raw_data.py
**作用**：预处理主入口。

**输入**：
- 原始 CSV
- 股票池配置
- 起始日期
- 风险阈值参数

**核心逻辑**：
- 读取原始数据
- 统一字段
- 技术指标构建
- 风险验证字段构建
- 风险标签生成
- 共同交易日对齐
- 30 日滑窗构造

**输出**：
- `processed_stock_sequences*.csv`
- `primitive_daily_data*.csv`

**位置**：整个流程的第一步。

### 6.2 dataset.py
**作用**：将样本表转成 grouped sample。

**输入**：
- `processed_stock_sequences*.csv`

**核心逻辑**：
- 按 `Start_Date` 聚合
- 解析 `Sequence`
- 归一化
- FFT 扩维
- 输出张量和 metadata

**输出**：
- `torch.Tensor` 输入
- 标签
- 元信息字典

### 6.3 model.py
**作用**：定义多资产风险识别模型。

**输入**：
- `(batch, num_stocks, seq_len, 60)`

**核心逻辑**：
- 原始特征嵌入
- FFT 特征嵌入
- 融合
- 位置编码
- TCN + 注意力
- 股票图建模
- 分类头

**输出**：
- `logits`
- 可选 contrastive loss

### 6.4 training.py
**作用**：训练主脚本。

**输入**：
- 样本 CSV
- 训练参数
- 标签列名

**核心逻辑**：
- 加载 train / val 数据集
- 自动计算 `pos_weight`
- 初始化模型
- BCE / Focal / Contrastive 训练
- 阈值搜索
- early stopping
- checkpoint 保存

**输出**：
- checkpoint
- 日志
- 配置文件
- 训练摘要

### 6.5 evaluate.py
**作用**：模型评估与风险结果导出。

**输入**：
- checkpoint
- 样本 CSV

**核心逻辑**：
- 加载 test split
- 推理
- 生成 `Risk_Score` 与 `Pred_Label`
- 构造 `Risk_Group`
- 生成 summary、per stock、risk group、top-k
- 绘图

**输出**：
- `evaluation_summary.csv`
- `predictions_with_meta.csv`
- 图表与多维统计文件

### 6.6 results.py
**作用**：将评估结果汇总成适合展示的图表和表格。

**输出**：
- `paper_metrics_table.csv`
- `paper_metrics_table.tex`
- 各类汇总图

### 6.7 build_portfolio_analysis.py
**作用**：把单资产预测结果进一步上升到组合层分析。

**输入**：
- `predictions_with_meta.csv`
- 可选权重 JSON

**输出**：
- `portfolio_analysis.json`
- `portfolio_analysis.csv`
- `relation_matrix.csv`

### 6.8 export_demo_json.py
**作用**：将评估结果导出为前端和演示端可直接读取的 JSON。

**输出**：
- `market_overview.json`
- `daily_report.json`
- `portfolio_analysis.json`
- `asset_detail_*.json`

### 6.9 run_selected_portfolio_analysis.py
**作用**：支持用户选择 1 到 5 支股票进行动态分析。

**输入**：
- 股票列表
- 可选权重
- 可选分析日期
- Universe v1 评估产物

**输出**：
- `request_payload.json`
- `selected_market_snapshot.json`
- `selected_asset_analysis.json` 或 `selected_portfolio_analysis.json`
- `selected_report.json`

### 6.10 update_daily_data.py
**作用**：维护 latest runtime 平台运行结果。

**输入**：
- 股票配置
- 原始数据目录
- 评估结果目录
- interactive analysis 目录

**输出**：
- `latest_runtime/` 下的一整套平台级最新结果
- `runtime_manifest.json`

---

## 7. 输入输出与核心产物说明

### 7.1 原始输入类文件

| 文件 | 用途 | 生成者 | 使用者 |
| --- | --- | --- | --- |
| `raw_data/universe_v1/*.csv` | 原始股票历史数据 | 外部数据准备 | `preprocess_raw_data.py` |
| `configs/ticker_universe_v1.json` | 股票池配置、起始日期、可选股票范围 | 人工维护 | `preprocess_raw_data.py`、`update_daily_data.py`、前端平台逻辑 |

### 7.2 预处理输出类文件

| 文件 | 用途 | 生成脚本 | 下游使用 |
| --- | --- | --- | --- |
| `processed_stock_sequences_universe_v1.csv` | 训练与评估主样本表 | `preprocess_raw_data.py` | `dataset.py`、`training.py`、`evaluate.py` |
| `primitive_daily_data_universe_v1.csv` | 日度原始增强表 | `preprocess_raw_data.py` | 分析参考、兼容性用途 |

### 7.3 训练输出类文件

| 文件 | 用途 | 生成脚本 | 下游使用 |
| --- | --- | --- | --- |
| `best_model.pth` | 最佳模型 checkpoint | `training.py` | `evaluate.py` |
| `last_good_model.pth` | 最近稳定模型 | `training.py` | 容灾与回退 |
| `train_log_detailed.csv` | 每轮训练日志 | `training.py` | 训练分析、答辩材料 |
| `training_summary.json` | 训练摘要 | `training.py` | 技术说明、答辩展示 |
| `training_curves.png` | 训练曲线 | `training.py` | 展示材料 |

### 7.4 评估输出类文件

| 文件 | 用途 | 生成脚本 | 下游使用 |
| --- | --- | --- | --- |
| `evaluation_summary.csv` | 总体指标摘要 | `evaluate.py` | `results.py`、平台摘要 |
| `predictions_with_meta.csv` | 股票级预测与元信息表 | `evaluate.py` | `build_portfolio_analysis.py`、动态分析 |
| `risk_group_stats.csv` | 风险分组统计 | `evaluate.py` | 报告、仪表盘 |
| `per_stock_risk_metrics.csv` | 单股票指标 | `evaluate.py` | 资产详情页、分析报告 |
| `topk_risk_hits.csv` | Top-K 命中统计 | `evaluate.py` | 展示与答辩 |

### 7.5 组合分析与平台 JSON 文件

| 文件 | 用途 | 生成脚本 | 使用方 |
| --- | --- | --- | --- |
| `portfolio_analysis.json` | 组合风险分析结果 | `build_portfolio_analysis.py` | 前端 `/portfolio` |
| `portfolio_analysis.csv` | 组合风险贡献表 | `build_portfolio_analysis.py` | 展示与分析 |
| `relation_matrix.csv` | 股票关系矩阵 | `build_portfolio_analysis.py` | 组合诊断、前端可视化 |
| `market_overview.json` | 仪表盘市场总览 | `export_demo_json.py` | `/dashboard` |
| `daily_report.json` | 每日报告 | `export_demo_json.py` | `/report` |
| `asset_detail_*.json` | 单资产详情 | `export_demo_json.py` | `/asset/[symbol]` |

### 7.6 latest_runtime 下的重要文件

| 文件 | 用途 |
| --- | --- |
| `market_overview.json` | 最新平台市场总览 |
| `portfolio_analysis.json` | 默认组合分析 |
| `daily_report.json` | 最新日报 |
| `asset_detail_*.json` | 最新单资产详情 |
| `latest_selected_summary.json` | 最近一次交互分析摘要 |
| `latest_selected_report.json` | 最近一次交互分析报告 |
| `runtime_manifest.json` | latest runtime 生成信息与环境信息 |

---

## 8. 跑通项目的完整流程与命令

### 8.1 环境要求
建议使用当前项目已有环境：
- Python
- PyTorch
- pandas
- numpy
- matplotlib
- seaborn
- tqdm
- Next.js 前端环境

### 8.2 环境激活
```bash
cd /server15/yxw/fyy/蓝桥杯
source /nvme1/anaconda3/etc/profile.d/conda.sh
conda activate finance
```

### 8.3 原始数据准备
确保以下目录存在：
```text
raw_data/universe_v1/
```
并包含 12 支股票的历史 CSV。

### 8.4 预处理命令
```bash
python 代码-initial/preprocess_raw_data.py \
  --stocks-config 代码-initial/configs/ticker_universe_v1.json \
  --raw-data-dir raw_data/universe_v1 \
  --start-date 2016-01-01 \
  --output-path 代码-initial/processed_stock_sequences_universe_v1.csv \
  --primitive-output-path 代码-initial/primitive_daily_data_universe_v1.csv \
  --train-ratio 0.7 \
  --risk-vol-quantile 0.75 \
  --risk-mdd-threshold -0.05
```

成功后检查：
- `processed_stock_sequences_universe_v1.csv`
- `primitive_daily_data_universe_v1.csv`

### 8.5 训练命令
```bash
python 代码-initial/training.py \
  --data-path 代码-initial/processed_stock_sequences_universe_v1.csv \
  --label-col Risk_Label \
  --epochs 100 \
  --batch-size 64 \
  --num-workers 0 \
  --learning-rate 5e-4 \
  --output-root 代码-initial/risk_universe_v1_outputs
```

成功后检查：
- `checkpoints/best_model.pth`
- `logs/train_log_detailed.csv`
- `training_summary.json`

### 8.6 评估命令
```bash
python 代码-initial/evaluate.py \
  --data-path 代码-initial/processed_stock_sequences_universe_v1.csv \
  --label-col Risk_Label \
  --checkpoint-path 代码-initial/risk_universe_v1_outputs/checkpoints/best_model.pth \
  --output-root 代码-initial/risk_universe_v1_outputs \
  --result-dir 代码-initial/risk_universe_v1_outputs/evaluation_results
```

成功后检查：
- `evaluation_summary.csv`
- `predictions_with_meta.csv`
- `risk_group_stats.csv`
- `per_stock_risk_metrics.csv`
- `topk_risk_hits.csv`

### 8.7 结果分析命令
```bash
python 代码-initial/results.py \
  --result-dir 代码-initial/risk_universe_v1_outputs/evaluation_results
```

成功后检查：
- `paper_metrics_table.csv`
- 汇总图表 PNG

### 8.8 组合分析命令
```bash
python 代码-initial/build_portfolio_analysis.py \
  --result-dir 代码-initial/risk_universe_v1_outputs/evaluation_results
```

成功后检查：
- `portfolio_analysis.json`
- `portfolio_analysis.csv`
- `relation_matrix.csv`

### 8.9 JSON 导出命令
```bash
python 代码-initial/export_demo_json.py \
  --result-dir 代码-initial/risk_universe_v1_outputs/evaluation_results \
  --output-dir 代码-initial/risk_universe_v1_outputs/demo_json
```

成功后检查：
- `market_overview.json`
- `daily_report.json`
- `portfolio_analysis.json`
- `asset_detail_*.json`

### 8.10 动态分析命令
单资产：
```bash
python 代码-initial/run_selected_portfolio_analysis.py --symbols AAPL
```

多资产：
```bash
python 代码-initial/run_selected_portfolio_analysis.py \
  --symbols AAPL NVDA TSLA \
  --weights 0.4 0.35 0.25
```

成功后检查：
- `interactive_analysis/request_payload.json`
- `interactive_analysis/selected_market_snapshot.json`
- `interactive_analysis/selected_asset_analysis.json` 或 `selected_portfolio_analysis.json`
- `interactive_analysis/selected_report.json`

### 8.11 latest runtime 刷新命令
```bash
python 代码-initial/update_daily_data.py
```

成功后检查：
- `risk_universe_v1_outputs/latest_runtime/`
- `runtime_manifest.json`
- `latest_selected_summary.json`

### 8.12 前端启动命令
```bash
cd /server15/yxw/fyy/蓝桥杯/frontend
npm install
npm run dev
```

访问：
- `http://localhost:3000/dashboard`
- `http://localhost:3000/analyze`
- `http://localhost:3000/portfolio`
- `http://localhost:3000/asset/AAPL`
- `http://localhost:3000/report`

### 8.13 常见报错点
- 原始 CSV 缺失或命名不匹配
- 预处理输出路径写错
- checkpoint 路径不存在
- `.next` 缓存异常导致页面 dev runtime 报错
- conda / pandas / libstdc++ 环境不兼容

---

## 9. 平台功能与展示逻辑

### 9.1 市场风险总览页
页面：`/dashboard`

可展示内容：
- 平台级摘要
- AUC、F1、Precision、Recall、Decision Threshold
- 风险分层结果
- Top-K 风险命中
- 最新观察池快照
- 最近一次交互分析摘要

数据来源：
- `market_overview.json`
- `daily_report.json`
- `latest_selected_summary.json`

### 9.2 单资产风险详情页
页面：`/asset/[symbol]`

可展示内容：
- 最新风险信号
- 风险评分
- 风险等级
- 单股指标
- 最近 10 期风险曲线
- 最近分析资产快捷切换

数据来源：
- `asset_detail_<symbol>.json`
- latest runtime 中的最近交互分析结果

### 9.3 组合风险分析页
页面：`/portfolio`

可展示内容：
- 组合风险分
- 风险等级
- 分散化惩罚
- 集中度
- 风险贡献分解
- 建议动作

数据来源：
- `portfolio_analysis.json`
- `latest_selected_portfolio_analysis.json`

### 9.4 每日报告页
页面：`/report`

可展示内容：
- 平台摘要
- 核心结论
- 高风险关注名单
- 观察池快照

数据来源：
- `daily_report.json`
- `market_overview.json`
- latest runtime 中的最近交互分析结果

### 9.5 用户自选组合分析能力
页面：`/analyze`

能力包括：
- 选择 1 到 5 支股票
- 可等权或手动设置权重
- 触发单资产模式或组合模式
- 读取真实 Universe v1 结果并动态生成输出

### 9.6 风险贡献分析与关系矩阵展示
平台不仅展示单点风险分数，还展示：
- 哪个资产贡献了最多的组合风险
- 资产间关系矩阵如何变化

这对比赛展示非常关键，因为它体现了“平台化”和“组合分析”属性。

---

## 10. 商业分析同学需要理解的重点

### 10.1 这个项目到底在做什么
可以把这个项目理解成：

> 一个帮助用户观察股票池和小型投资组合短期风险状态的分析平台。

它不是告诉用户“买哪只股票能赚钱”，而是告诉用户：
- 哪些资产当前风险抬升
- 哪些资产未来更容易出现波动和回撤
- 当前组合风险主要来自哪里
- 应该重点关注哪些风险贡献资产

### 10.2 技术系统如何转化成产品能力
技术层的输出包括：
- 风险评分
- 风险等级
- 风险命中率
- 风险分组统计
- 组合风险分和风险贡献度

这些会被产品化为：
- 风险监控页面
- 单资产详情页
- 组合诊断页
- 每日报告页
- 动态分析交互能力

### 10.3 为什么有现实价值
真实用户并不总是需要收益率预测，他们更需要：
- 风险预警
- 组合暴露诊断
- 观察池优先级排序
- 研究支持和汇报支持

因此，本项目比单纯“涨跌预测”更容易包装成：
- 风险管理工具
- 投研辅助平台
- 金融教学演示平台
- 面向中小型投资组合的风险观察系统

### 10.4 如何理解几个核心概念
- **风险评分**：模型认为该资产当前处于风险状态的概率强度
- **风险等级**：将风险评分映射为低、中、高风险，便于非技术用户理解
- **组合风险**：考虑多个资产共同持有时，整体风险暴露程度
- **风险贡献**：组合风险中每只资产贡献了多少
- **关系矩阵**：不同资产之间的风险状态相关性和联动结构

### 10.5 商业化表达方式
可以把平台包装为：
- 观察池风险监控平台
- 中小组合风险诊断平台
- 投研风控辅助平台
- 面向教育和竞赛演示的金融科技产品原型

### 10.6 答辩中如何用业务语言解释技术成果
推荐表达方式：
- 我们不是做简单的股价涨跌预测，而是做短期风险状态识别
- 我们关注的是未来波动扩张和回撤风险，而不是单纯价格方向
- 我们的系统不仅能分析单个资产，还能分析用户自选组合的整体风险
- 我们最终交付的是一个可展示、可交互、可扩展的平台原型，而不是单一模型分数

---

## 11. 项目优势、亮点与创新点

### 11.1 风险识别而非简单涨跌预测
这是项目最重要的定位升级。

### 11.2 单资产与组合风险双层分析
项目不是只有模型推理，还具备组合层诊断能力。

### 11.3 时间建模与股票关系建模结合
模型同时考虑：
- 时间序列模式
- 股票间关系图

### 11.4 真实多股票联合样本
当前已经从早期伪联合路径改为真实 grouped sample。

### 11.5 完整评估体系
不是只看 Accuracy，而是看：
- AUC
- F1
- Precision / Recall
- 风险分层
- Top-K 风险命中
- 每股票表现

### 11.6 结构化 JSON 与平台展示能力
结果不仅用于离线分析，还能直接驱动前端平台页面。

### 11.7 可交互式分析能力
用户可选 1 到 5 支股票，并实时得到单资产或组合分析结果。

### 11.8 latest runtime 机制
latest runtime 让平台具备“每日运行结果”和“最新交互分析结果”同步能力，使系统更像真实产品，而不是离线脚本集合。

---

## 12. 当前局限与后续可拓展方向

### 12.1 当前局限
1. **数据源仍然有限**
   - 当前主要使用日频股票历史 CSV
   - 资产类别仍局限于股票

2. **股票池规模有限**
   - 当前 Universe v1 为 12 支股票
   - 适合观察池和小组合场景，不是全市场大规模部署

3. **风险标签仍带规则化特征**
   - 当前 `Risk_Label` 基于未来 5 日波动率和回撤阈值规则构造
   - 具有明确解释性，但仍可进一步丰富

4. **实时在线数据源尚未接入**
   - 当前更偏离线刷新和本地 MVP

5. **解释性仍有提升空间**
   - 目前已有风险等级、贡献、摘要文本
   - 但更细致的因子解释和事件归因仍可继续扩展

6. **前端仍是 MVP 级产品原型**
   - 已具备良好展示性
   - 但还可以进一步提升视觉统一性、交互体验和多页面联动逻辑

### 12.2 后续可扩展方向
1. 增加更多资产类别
   - ETF
   - 行业指数
   - 商品
   - 债券相关资产

2. 接入更实时的数据刷新机制
   - 进一步接近真实风控平台

3. 引入更丰富特征
   - 宏观变量
   - 行业特征
   - 事件特征
   - 市场结构特征

4. 增强解释性输出
   - 风险触发原因
   - 贡献来源解释
   - 阈值敏感性分析

5. 强化平台交互
   - 更丰富的动态分析配置
   - 多视角报告输出
   - 更完整的图表与导出能力

6. 扩展为更完整的风险预警与决策辅助平台
   - 从“风险状态识别”进一步延展到“风险管理工作台”

---

## 结语

本项目当前已经不是一个单纯的股票预测脚本集合，而是一套围绕“风险状态识别 + 组合风险诊断 + 平台展示”的完整系统雏形。

它的价值在于：
- 有明确的金融问题定义
- 有稳定的端到端技术流水线
- 有可解释的评估体系
- 有单资产和组合双层分析能力
- 有前端可展示的结构化输出
- 有适合比赛和项目展示的产品化表达

因此，这份文档既可以作为技术交接文档，也可以作为比赛中商业分析、产品包装、答辩展示同学理解项目的主材料。
