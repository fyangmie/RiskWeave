import { Card, RiskBadge, SectionHeader } from '@/components/ui';
import { formatFuturePercent, formatFutureSignedPercent, formatPercent, formatScore } from '@/lib/format';

export function ReportView({ report, marketOverview, latestSelectedReport }) {
  const activeReport = latestSelectedReport || report;
  const summary = marketOverview.model_summary;
  const snapshot = activeReport.market_snapshot?.rows || activeReport.market_snapshot || [];
  const topAssets = activeReport.top_risk_assets || [...snapshot].sort((a, b) => (b.Risk_Score || 0) - (a.Risk_Score || 0)).slice(0, 3);
  const portfolioSummary = activeReport.portfolio_summary || report.portfolio_summary;

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="/report"
        title="日度风险报告"
        subtitle="汇总全局模型表现、组合诊断与最新市场快照，形成日度风险报告。"
        action={<div className="theme-chip rounded-full px-4 py-2 text-sm">报告日期 {activeReport.report_date}</div>}
      />

      <Card className="p-6">
        <p className="section-title">报告摘要</p>
        <h3 className="mt-2 text-xl font-semibold theme-text-primary">报告摘要</h3>
        <p className="mt-4 text-sm leading-7 theme-text-secondary">{activeReport.summary_text || report.summary_text || marketOverview.platform_summary_text || '当前暂无可用报告摘要。'}</p>
      </Card>

      <div className="grid gap-6 lg:grid-cols-[1fr_1.1fr]">
        <Card className="p-6">
          <p className="section-title">核心结论</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">核心结论</h3>
          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <div className="theme-surface-muted theme-border rounded-2xl border p-4">
              <div className="text-sm theme-text-muted">模型 AUC</div>
              <div className="mt-2 text-3xl font-semibold theme-text-primary">{formatScore(summary.AUC)}</div>
            </div>
            <div className="theme-surface-muted theme-border rounded-2xl border p-4">
              <div className="text-sm theme-text-muted">组合风险等级</div>
              <div className="mt-2"><RiskBadge level={portfolioSummary.portfolio_risk_level} /></div>
            </div>
            <div className="theme-surface-muted theme-border rounded-2xl border p-4">
              <div className="text-sm theme-text-muted">组合风险分</div>
              <div className="mt-2 text-3xl font-semibold theme-text-primary">{formatScore(portfolioSummary.portfolio_risk_score)}</div>
            </div>
            <div className="theme-surface-muted theme-border rounded-2xl border p-4">
              <div className="text-sm theme-text-muted">模型高风险占比</div>
              <div className="mt-2 text-3xl font-semibold theme-text-primary">{formatPercent(summary.Predicted_Positive_Rate)}</div>
            </div>
          </div>
        </Card>

        <Card className="p-6">
          <p className="section-title">重点资产</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">重点风险资产</h3>
          {topAssets.length ? (
            <div className="mt-6 space-y-3">
              {topAssets.map((asset, index) => (
                <div key={asset.Stock} className="theme-surface-muted theme-border rounded-2xl border px-4 py-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="flex h-10 w-10 items-center justify-center rounded-full bg-red-500/15 text-sm font-semibold text-red-300">#{index + 1}</div>
                      <div>
                        <div className="text-base font-semibold theme-text-primary">{asset.Stock}</div>
                        <div className="text-sm theme-text-muted">风险评分 {formatScore(asset.Risk_Score)}</div>
                      </div>
                    </div>
                    <RiskBadge level={asset.Risk_Group || (asset.Pred_Label === 1 ? 'High' : 'Low')} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-6 rounded-2xl border border-dashed theme-border p-5 text-sm theme-text-muted">当前暂无重点风险资产。</div>
          )}
        </Card>
      </div>

      <Card className="p-6">
        <p className="section-title">观察池快照</p>
        <h3 className="mt-2 text-xl font-semibold theme-text-primary">观察池逐资产快照</h3>
        {snapshot.length ? (
          <div className="mt-6 overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="theme-table-head text-left">
                <tr>
                  <th className="pb-3 pr-6">资产</th>
                  <th className="pb-3 pr-6">风险评分</th>
                  <th className="pb-3 pr-6">风险标签</th>
                  <th className="pb-3 pr-6">未来 5 日收益</th>
                  <th className="pb-3 pr-6">未来 5 日波动率</th>
                  <th className="pb-3 pr-6">未来 5 日回撤</th>
                </tr>
              </thead>
              <tbody>
                {snapshot.map((row) => (
                  <tr key={row.Stock} className="theme-table-row theme-border-subtle border-t">
                    <td className="py-3 pr-6 font-medium theme-text-primary">{row.Stock}</td>
                    <td className="py-3 pr-6">{formatScore(row.Risk_Score)}</td>
                    <td className="py-3 pr-6">{row.Risk_Group || (row.Pred_Label === 1 ? '高风险' : '低风险')}</td>
                    <td className="py-3 pr-6">{formatFutureSignedPercent(row.Future_5D_Return)}</td>
                    <td className="py-3 pr-6">{formatFuturePercent(row.Future_5D_Volatility)}</td>
                    <td className="py-3 pr-6">{formatFutureSignedPercent(row.Future_5D_MDD)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="mt-6 rounded-2xl border border-dashed theme-border p-5 text-sm theme-text-muted">当前暂无可展示的观察池快照。</div>
        )}
      </Card>
    </div>
  );
}
