import { Card, DonutScore, RiskBadge, SectionHeader, StatRow } from '@/components/ui';
import { formatPercent, formatScore, riskLevelLabel } from '@/lib/format';

export function PortfolioView({ portfolio, latestSelectedPortfolio }) {
  const analysis = latestSelectedPortfolio || portfolio.analysis;
  const contributions = analysis.risk_contribution_by_asset || [];
  const actions = analysis.suggested_actions || [];
  const isDynamic = Boolean(latestSelectedPortfolio);

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="/portfolio"
        title="组合风险诊断"
        subtitle="聚合呈现组合风险评分、分散化约束、集中度与资产级风险贡献。"
        action={<div className="theme-chip rounded-full px-4 py-2 text-sm">分析日期 {analysis.analysis_date || portfolio.as_of_date}</div>}
      />

      {isDynamic ? (
        <Card className="p-6">
          <p className="section-title">最近分析</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">最近一次分析结果</h3>
          <p className="mt-4 text-sm leading-7 theme-text-secondary">{analysis.summary_text || '当前页面展示最近一次分析生成的组合诊断结果。'}</p>
        </Card>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="section-title">组合风险</p>
              <h3 className="mt-2 text-xl font-semibold theme-text-primary">组合风险总览</h3>
            </div>
            <RiskBadge level={analysis.portfolio_risk_level} />
          </div>
          <div className="mt-8 grid gap-8 md:grid-cols-[220px_1fr] md:items-center">
            <DonutScore score={analysis.portfolio_risk_score} label="Risk Score" />
            <div className="space-y-1">
              <StatRow label="组合风险等级" value={riskLevelLabel(analysis.portfolio_risk_level)} />
              <StatRow label="加权平均风险分" value={formatScore(analysis.weighted_average_risk_score)} />
              <StatRow label="分散化惩罚" value={formatScore(analysis.diversification_penalty)} />
              <StatRow label="集中度" value={formatScore(analysis.concentration_score)} />
              <StatRow label="资产数量" value={String(analysis.asset_count || analysis.selected_symbols?.length || 0)} />
            </div>
          </div>
        </Card>

        <Card className="p-6">
          <p className="section-title">管理建议</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">管理建议</h3>
          {actions.length ? (
            <div className="mt-6 space-y-3">
              {actions.map((action, index) => (
                <div key={action} className="theme-surface-muted theme-border rounded-2xl border p-4 text-sm leading-7 theme-text-secondary">
                  <span className="mr-3 inline-flex h-7 w-7 items-center justify-center rounded-full bg-cyan-400/15 text-cyan-300">{index + 1}</span>
                  {action}
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-6 rounded-2xl border border-dashed theme-border p-5 text-sm theme-text-muted">当前暂无额外管理建议。</div>
          )}
        </Card>
      </div>

      <Card className="p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="section-title">贡献拆解</p>
            <h3 className="mt-2 text-xl font-semibold theme-text-primary">资产风险贡献</h3>
          </div>
          <div className="text-sm theme-text-muted">最新组合截面</div>
        </div>
        {contributions.length ? (
          <div className="mt-6 space-y-4">
            {contributions.map((item) => (
              <div key={item.stock} className="theme-surface-muted theme-border rounded-2xl border p-4">
                <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                  <div>
                    <div className="text-lg font-semibold theme-text-primary">{item.stock}</div>
                    <div className="mt-1 text-sm theme-text-muted">
                      权重 {formatPercent(item.weight)} · 风险评分 {formatScore(item.risk_score)} · 平均相关度 {formatScore(item.avg_abs_corr)}
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-2xl font-semibold theme-text-primary">{formatPercent(item.risk_contribution)}</div>
                    <div className="text-sm theme-text-muted">风险贡献占比</div>
                  </div>
                </div>
                <div className="mt-4 h-3 rounded-full theme-track">
                  <div className="h-3 rounded-full bg-gradient-to-r from-cyan-400 to-blue-500" style={{ width: Math.max(6, item.risk_contribution * 100) + '%' }} />
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="mt-6 rounded-2xl border border-dashed theme-border p-5 text-sm theme-text-muted">当前暂无可展示的资产风险贡献结果。</div>
        )}
      </Card>
    </div>
  );
}
