import Link from 'next/link';

import { Card, MetricCard, ProgressBar, RiskBadge, SectionHeader } from '@/components/ui';
import { formatFuturePercent, formatFutureSignedPercent, formatPercent, formatScore, riskLevelLabel } from '@/lib/format';
import { metricLabels } from '@/lib/mappers';

export function DashboardOverview({ marketOverview, dailyReport, latestSelectedReport, latestSelectedSummary }) {
  const summary = marketOverview.model_summary;
  const groups = marketOverview.risk_group_summary || [];
  const topk = marketOverview.topk_risk_hits || [];
  const selectedSnapshot = latestSelectedReport?.market_snapshot?.rows || [];
  const snapshot = selectedSnapshot.length ? selectedSnapshot : (dailyReport.market_snapshot || []);
  const topAssets = selectedSnapshot.length
    ? [...selectedSnapshot].sort((a, b) => (b.Risk_Score || 0) - (a.Risk_Score || 0)).slice(0, 3)
    : (dailyReport.top_risk_assets || []);

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="/dashboard"
        title="全局风险概览"
        subtitle="集中呈现模型识别质量、风险分层、重点风险命中情况与最新观察池快照。"
        action={<div className="theme-chip rounded-full px-4 py-2 text-sm">数据日期 {marketOverview.as_of_date}</div>}
      />

      <Card className="p-6">
        <p className="section-title">平台摘要</p>
        <h3 className="mt-2 text-xl font-semibold theme-text-primary">日度风险摘要</h3>
        <p className="mt-4 text-sm leading-7 theme-text-secondary">{marketOverview.platform_summary_text || '当前暂无平台摘要。'}</p>
        {latestSelectedSummary ? (
          <div className="theme-inline-note mt-5 rounded-2xl p-4 text-sm">
            <div className="font-medium theme-text-primary">最近一次分析摘要</div>
            <div className="mt-2 leading-7">{latestSelectedSummary.summary_text}</div>
          </div>
        ) : null}
      </Card>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
        <MetricCard label={metricLabels.AUC} value={formatScore(summary.AUC)} helper="风险识别排序能力" tone="good" />
        <MetricCard label={metricLabels.F1} value={formatScore(summary.F1)} helper="识别精度与覆盖平衡" />
        <MetricCard label={metricLabels.Precision} value={formatPercent(summary.Precision)} helper="高风险命中精度" tone="warn" />
        <MetricCard label={metricLabels.Recall} value={formatPercent(summary.Recall)} helper="高风险覆盖能力" />
        <MetricCard label={metricLabels.Decision_Threshold} value={formatScore(summary.Decision_Threshold, 2)} helper="当前识别阈值" />
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.4fr_0.9fr]">
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="section-title">风险分层</p>
              <h3 className="mt-2 text-xl font-semibold theme-text-primary">风险分层表现</h3>
            </div>
            <div className="text-right text-sm theme-text-muted">
              <div>观察池资产数</div>
              <div className="mt-1 text-lg font-semibold theme-text-primary">{marketOverview.tracked_assets.length}</div>
            </div>
          </div>
          {groups.length ? (
            <div className="mt-6 grid gap-4 md:grid-cols-3">
              {groups.map((group) => (
                <div key={group.Risk_Group} className="theme-surface-muted theme-border rounded-2xl border p-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium theme-text-primary">{riskLevelLabel(group.Risk_Group)}</span>
                    <RiskBadge level={group.Risk_Group} />
                  </div>
                  <div className="mt-4 text-3xl font-semibold theme-text-primary">{group.Count}</div>
                  <div className="mt-2 text-sm theme-text-muted">样本数</div>
                  <ProgressBar value={group.Risk_Hit_Rate} color={group.Risk_Group === 'High' ? 'bg-red-400' : group.Risk_Group === 'Medium' ? 'bg-amber-400' : 'bg-emerald-400'} />
                  <div className="mt-3 grid gap-2 text-sm theme-text-secondary">
                    <div className="flex justify-between"><span>风险命中率</span><span>{formatPercent(group.Risk_Hit_Rate)}</span></div>
                    <div className="flex justify-between"><span>均值波动</span><span>{formatPercent(group.Mean_Future_5D_Volatility)}</span></div>
                    <div className="flex justify-between"><span>均值回撤</span><span>{formatFutureSignedPercent(group.Mean_Future_5D_MDD)}</span></div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-6 rounded-2xl border border-dashed theme-border p-5 text-sm theme-text-muted">当前暂无可展示的风险分层结果。</div>
          )}
        </Card>

        <Card className="p-6">
          <p className="section-title">重点命中</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">Top-K 风险命中</h3>
          {topk.length ? (
            <div className="mt-6 space-y-4">
              {topk.map((item) => (
                <div key={item.TopK_Fraction} className="theme-surface-muted theme-border rounded-2xl border p-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium theme-text-primary">Top {Math.round(item.TopK_Fraction * 100)}%</span>
                    <span className="text-sm theme-text-muted">{item.TopK_Count} 条</span>
                  </div>
                  <div className="mt-3 text-2xl font-semibold theme-text-primary">{formatPercent(item.Risk_Hit_Rate)}</div>
                  <div className="mt-2 text-sm theme-text-muted">高风险命中率</div>
                  <ProgressBar value={item.Risk_Hit_Rate} color="bg-cyan-400" />
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-6 rounded-2xl border border-dashed theme-border p-5 text-sm theme-text-muted">当前暂无可展示的重点命中结果。</div>
          )}
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="section-title">重点资产</p>
              <h3 className="mt-2 text-xl font-semibold theme-text-primary">最新高风险资产</h3>
            </div>
            <Link href="/report" className="text-sm text-cyan-400 hover:text-cyan-300">查看日报</Link>
          </div>
          {topAssets.length ? (
            <div className="mt-6 space-y-3">
              {topAssets.map((asset, index) => (
                <div key={asset.Stock} className="theme-surface-muted theme-border flex items-center justify-between rounded-2xl border px-4 py-4">
                  <div className="flex items-center gap-4">
                    <div className="flex h-10 w-10 items-center justify-center rounded-full bg-cyan-400/15 text-sm font-semibold text-cyan-300">#{index + 1}</div>
                    <div>
                      <div className="text-base font-semibold theme-text-primary">{asset.Stock}</div>
                      <div className="text-sm theme-text-muted">风险评分 {formatScore(asset.Risk_Score)}</div>
                    </div>
                  </div>
                  <RiskBadge level={asset.Risk_Group || (asset.Pred_Label === 1 ? 'High' : 'Low')} />
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-6 rounded-2xl border border-dashed theme-border p-5 text-sm theme-text-muted">当前暂无重点风险资产。</div>
          )}
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="section-title">观察池快照</p>
              <h3 className="mt-2 text-xl font-semibold theme-text-primary">观察池最新快照</h3>
            </div>
            <div className="text-sm theme-text-muted">共 {snapshot.length} 支</div>
          </div>
          {snapshot.length ? (
            <div className="mt-5 space-y-2">
              {snapshot.map((row) => (
                <Link key={row.Stock} href={'/asset/' + row.Stock} className="theme-surface-muted theme-border block rounded-2xl border px-4 py-4 transition hover:theme-surface-strong">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-base font-semibold theme-text-primary">{row.Stock}</div>
                      <div className="mt-1 text-sm theme-text-muted">风险评分 {formatScore(row.Risk_Score)} · 未来波动 {formatFuturePercent(row.Future_5D_Volatility)}</div>
                    </div>
                    <RiskBadge level={row.Risk_Group || (row.Pred_Label === 1 ? 'High' : 'Low')} />
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <div className="mt-5 rounded-2xl border border-dashed theme-border p-5 text-sm theme-text-muted">当前暂无可浏览的观察池快照。</div>
          )}
        </Card>
      </div>
    </div>
  );
}
