import Link from "next/link";

import { Card, RiskBadge, SectionHeader, Sparkline, StatRow } from "@/components/ui";
import {
  formatDate,
  formatFuturePercent,
  formatFutureSignedPercent,
  formatScore,
  formatSignedPercent,
} from "@/lib/format";

export function AssetView({ asset, symbol, quickSwitchSymbols = [], quickSwitchTitle = "资产快捷切换" }) {
  const latest = asset.latest_prediction || {};
  const metrics = asset.per_stock_metrics || {};
  const history = asset.recent_history || [];
  const riskSeries = history.map((row) => row.Risk_Score ?? null);
  const volSeries = history.map((row) => row.Future_5D_Volatility ?? null);
  const hasQuickSwitch = Array.isArray(quickSwitchSymbols) && quickSwitchSymbols.length > 0;

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow={"/asset/" + symbol}
        title={symbol + " 资产风险画像"}
        subtitle={asset.summary_text || "结合最新风险评分、识别指标与近期风险轨迹，呈现单资产风险状态与关键特征。"}
        action={<RiskBadge level={asset.risk_level} />}
      />

      {hasQuickSwitch ? (
        <Card className="p-5">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <p className="section-title">资产切换</p>
              <h3 className="mt-2 text-lg font-semibold theme-text-primary">{quickSwitchTitle}</h3>
              <p className="mt-1 text-sm theme-text-muted">基于最近一次分析结果，快速切换到相关资产页面。</p>
            </div>
            <div className="flex flex-wrap gap-2">
              {quickSwitchSymbols.map((item) => (
                <Link key={item} href={"/asset/" + item} className="theme-chip rounded-full px-4 py-2 text-sm font-medium transition hover:theme-surface-strong">
                  {item}
                </Link>
              ))}
            </div>
          </div>
        </Card>
      ) : null}

      {asset.dynamic_mode ? (
        <Card className="p-6">
          <p className="section-title">最近分析</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">最近一次分析结果</h3>
          <p className="mt-4 text-sm leading-7 theme-text-secondary">当前页面展示最近一次针对该资产生成的风险结论。</p>
        </Card>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <Card className="p-6">
          <p className="section-title">最新状态</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">最新风险状态</h3>
          <div className="mt-6 grid gap-4 md:grid-cols-2">
            <StatRow label="预测日期" value={formatDate(latest.Prediction_Date)} />
            <StatRow label="风险评分" value={formatScore(latest.Risk_Score)} />
            <StatRow label="模型标签" value={latest.Pred_Label === 1 ? "高风险" : "低风险"} />
            <StatRow label="真实标签" value={latest.Risk_Label === 1 ? "高风险" : "低风险"} />
            <StatRow label="未来 5 日收益" value={formatFutureSignedPercent(latest.Future_5D_Return)} />
            <StatRow label="未来 5 日波动率" value={formatFuturePercent(latest.Future_5D_Volatility)} />
            <StatRow label="未来 5 日最大回撤" value={formatFutureSignedPercent(latest.Future_5D_MDD)} />
            <StatRow label="次日收益" value={formatSignedPercent(latest.Next_Return)} />
          </div>
        </Card>

        <Card className="p-6">
          <p className="section-title">识别质量</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">资产识别质量</h3>
          <div className="mt-6 space-y-1">
            <StatRow label="AUC" value={formatScore(metrics.AUC)} />
            <StatRow label="F1" value={formatScore(metrics.F1)} />
            <StatRow label="精确率" value={formatScore(metrics.Precision, 3)} />
            <StatRow label="召回率" value={formatScore(metrics.Recall, 3)} />
            <StatRow label="高风险命中率" value={formatScore(metrics.HighRisk_Hit_Rate, 3)} />
            <StatRow label="均值波动率" value={formatSignedPercent(metrics.Mean_Future_5D_Volatility)} />
            <StatRow label="均值回撤" value={formatSignedPercent(metrics.Mean_Future_5D_MDD)} />
          </div>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6">
          <p className="section-title">近期走势</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">近期风险评分走势</h3>
          <div className="mt-6">
            <Sparkline values={riskSeries} color="#22d3ee" />
          </div>
        </Card>

        <Card className="p-6">
          <p className="section-title">波动轨迹</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">近期未来波动率</h3>
          <div className="mt-6">
            <Sparkline values={volSeries} color="#f59e0b" />
          </div>
        </Card>
      </div>

      <Card className="p-6">
        <p className="section-title">历史明细</p>
        <h3 className="mt-2 text-xl font-semibold theme-text-primary">近期风险明细</h3>
        {history.length ? (
          <div className="mt-6 overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="theme-table-head text-left">
                <tr>
                  <th className="pb-3 pr-6">日期</th>
                  <th className="pb-3 pr-6">风险分</th>
                  <th className="pb-3 pr-6">模型标签</th>
                  <th className="pb-3 pr-6">未来波动率</th>
                  <th className="pb-3 pr-6">未来回撤</th>
                </tr>
              </thead>
              <tbody>
                {history.map((row) => (
                  <tr key={row.Prediction_Date + '-' + row.Stock} className="theme-table-row theme-border-subtle border-t">
                    <td className="py-3 pr-6">{row.Prediction_Date}</td>
                    <td className="py-3 pr-6">{formatScore(row.Risk_Score)}</td>
                    <td className="py-3 pr-6">{row.Pred_Label === 1 ? "高风险" : "低风险"}</td>
                    <td className="py-3 pr-6">{formatFuturePercent(row.Future_5D_Volatility)}</td>
                    <td className="py-3 pr-6">{formatFutureSignedPercent(row.Future_5D_MDD)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="mt-6 rounded-2xl border border-dashed theme-border p-5 text-sm theme-text-muted">当前暂无可展示的历史风险记录。</div>
        )}
      </Card>
    </div>
  );
}
