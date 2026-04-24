
'use client';

import { useEffect, useMemo, useState } from 'react';

import { Card, MetricCard, RiskBadge, SectionHeader, Sparkline, StatRow } from '@/components/ui';
import { formatPercent, formatScore, formatSignedPercent } from '@/lib/format';

function emptyWeights(symbols) {
  if (symbols.length <= 1) return symbols.map(() => '1');
  const weight = (1 / symbols.length).toFixed(2);
  return symbols.map(() => weight);
}

function levelTone(level) {
  if (level === 'High') return 'bad';
  if (level === 'Medium') return 'warn';
  return 'good';
}

function AnalysisSummary({ result }) {
  if (!result) return null;

  if (result.mode === 'single_asset') {
    const asset = result.selected_asset_analysis;
    const latest = asset?.latest_prediction || {};
    const history = asset?.recent_risk_history || [];
    const tags = asset?.explanation_tags?.length ? asset.explanation_tags : ['暂无补充标签'];

    return (
      <div className="space-y-6">
        <Card className="p-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <p className="section-title">单资产分析</p>
              <h3 className="mt-2 text-2xl font-semibold theme-text-primary">{asset?.symbol} 单资产风险分析</h3>
              <p className="mt-3 max-w-3xl text-sm leading-7 theme-text-secondary">{asset?.summary_text || '当前暂无可用分析摘要。'}</p>
            </div>
            <RiskBadge level={asset?.current_risk_level} />
          </div>
        </Card>

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <MetricCard label="当前风险评分" value={formatScore(asset?.current_risk_score)} tone={levelTone(asset?.current_risk_level)} />
          <MetricCard label="风险等级" value={asset?.current_risk_level_cn || '暂无'} helper={`分析日期 ${asset?.analysis_date || '暂无'}`} />
          <MetricCard label="模型标签" value={asset?.current_pred_label === 1 ? '高风险' : '低风险'} />
          <MetricCard label="未来 5 日波动率" value={formatPercent(latest?.Future_5D_Volatility)} />
        </div>

        <div className="grid gap-6 lg:grid-cols-[1.05fr_1fr]">
          <Card className="p-6">
            <p className="section-title">最新快照</p>
            <h3 className="mt-2 text-xl font-semibold theme-text-primary">最新风险快照</h3>
            <div className="mt-6 space-y-1">
              <StatRow label="预测日期" value={latest?.Prediction_Date || '暂无'} />
              <StatRow label="开始日期" value={latest?.Start_Date || '暂无'} />
              <StatRow label="结束日期" value={latest?.End_Date || '暂无'} />
              <StatRow label="真实风险标签" value={latest?.Risk_Label === 1 ? '高风险' : '低风险'} />
              <StatRow label="未来 5 日收益" value={formatSignedPercent(latest?.Future_5D_Return)} />
              <StatRow label="未来 5 日最大回撤" value={formatSignedPercent(latest?.Future_5D_MDD)} />
            </div>
          </Card>

          <Card className="p-6">
            <p className="section-title">风险标签</p>
            <h3 className="mt-2 text-xl font-semibold theme-text-primary">风险标签</h3>
            <div className="mt-6 flex flex-wrap gap-3">
              {tags.map((tag) => (
                <span key={tag} className="rounded-full border border-cyan-400/20 bg-cyan-400/10 px-3 py-2 text-sm text-cyan-200">
                  {tag}
                </span>
              ))}
            </div>
          </Card>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="p-6">
            <p className="section-title">近期走势</p>
            <h3 className="mt-2 text-xl font-semibold theme-text-primary">近期风险评分走势</h3>
            <div className="mt-6">
              <Sparkline values={history.map((row) => row.Risk_Score ?? null)} color="#22d3ee" />
            </div>
          </Card>
          <Card className="p-6">
            <p className="section-title">波动轨迹</p>
            <h3 className="mt-2 text-xl font-semibold theme-text-primary">近期未来波动率</h3>
            <div className="mt-6">
              <Sparkline values={history.map((row) => row.Future_5D_Volatility ?? null)} color="#f59e0b" />
            </div>
          </Card>
        </div>
      </div>
    );
  }

  const portfolio = result.selected_portfolio_analysis;
  const snapshot = result.selected_market_snapshot?.rows || [];
  const contributions = portfolio?.risk_contribution_by_asset || [];
  const relationRows = portfolio?.relation_matrix || [];
  const actions = portfolio?.suggested_actions?.length ? portfolio.suggested_actions : ['当前暂无额外管理建议。'];

  return (
    <div className="space-y-6">
      <Card className="p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <p className="section-title">组合分析</p>
            <h3 className="mt-2 text-2xl font-semibold theme-text-primary">组合分析结果</h3>
            <p className="mt-3 max-w-3xl text-sm leading-7 theme-text-secondary">{portfolio?.summary_text || '当前暂无可用分析摘要。'}</p>
          </div>
          <RiskBadge level={portfolio?.portfolio_risk_level} />
        </div>
      </Card>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="组合风险评分" value={formatScore(portfolio?.portfolio_risk_score)} tone={levelTone(portfolio?.portfolio_risk_level)} />
        <MetricCard label="风险等级" value={portfolio?.portfolio_risk_level_cn || '暂无'} helper={`分析日期 ${portfolio?.analysis_date || '暂无'}`} />
        <MetricCard label="加权平均风险" value={formatScore(portfolio?.weighted_average_risk_score)} />
        <MetricCard label="分散化惩罚" value={formatScore(portfolio?.diversification_penalty)} helper={`集中度 ${formatScore(portfolio?.concentration_score)}`} />
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <Card className="p-6">
          <p className="section-title">贡献拆解</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">资产风险贡献拆解</h3>
          {contributions.length ? (
            <div className="mt-6 space-y-4">
              {contributions.map((item) => (
                <div key={item.stock} className="rounded-2xl border border-white/10 bg-white/[0.03] p-4">
                  <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                    <div>
                      <div className="text-lg font-semibold theme-text-primary">{item.stock}</div>
                      <div className="mt-1 text-sm theme-text-muted">权重 {formatPercent(item.weight)} · 风险评分 {formatScore(item.risk_score)} · 平均相关度 {formatScore(item.avg_abs_corr)}</div>
                    </div>
                    <div className="text-right">
                      <div className="text-2xl font-semibold theme-text-primary">{formatPercent(item.risk_contribution)}</div>
                      <div className="text-sm theme-text-muted">风险贡献占比</div>
                    </div>
                  </div>
                  <div className="mt-4 h-3 rounded-full bg-white/10">
                    <div className="h-3 rounded-full bg-gradient-to-r from-cyan-400 to-blue-500" style={{ width: `${Math.max(6, (item.risk_contribution || 0) * 100)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-6 rounded-2xl border border-dashed border-white/10 p-5 text-sm theme-text-muted">当前暂无可展示的资产风险贡献结果。</div>
          )}
        </Card>

        <Card className="p-6">
          <p className="section-title">管理建议</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">管理建议</h3>
          <div className="mt-6 space-y-3">
            {actions.map((action, index) => (
              <div key={action} className="rounded-2xl border border-white/10 bg-white/[0.03] p-4 text-sm leading-7 theme-text-secondary">
                <span className="mr-3 inline-flex h-7 w-7 items-center justify-center rounded-full bg-cyan-400/15 text-cyan-300">{index + 1}</span>
                {action}
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_1.05fr]">
        <Card className="p-6">
          <p className="section-title">关系矩阵</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">资产关系矩阵</h3>
          {relationRows.length ? (
            <div className="mt-6 overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="text-left theme-text-muted">
                  <tr>
                    {Object.keys(relationRows[0]).map((key) => <th key={key} className="pb-3 pr-4">{key}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {relationRows.map((row, idx) => (
                    <tr key={idx} className="border-t border-white/5 theme-text-secondary">
                      {Object.entries(row).map(([key, value]) => (
                        <td key={key} className="py-3 pr-4">{key === 'Stock' ? value : formatScore(value)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="mt-6 rounded-2xl border border-dashed border-white/10 p-5 text-sm theme-text-muted">当前暂无可展示的资产关系矩阵。</div>
          )}
        </Card>

        <Card className="p-6">
          <p className="section-title">资产快照</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">所选资产快照</h3>
          {snapshot.length ? (
            <div className="mt-6 space-y-3">
              {snapshot.map((row) => (
                <div key={row.Stock} className="rounded-2xl border border-white/10 bg-white/[0.03] px-4 py-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-base font-semibold theme-text-primary">{row.Stock}</div>
                      <div className="mt-1 text-sm theme-text-muted">风险评分 {formatScore(row.Risk_Score)} · 未来波动 {formatPercent(row.Future_5D_Volatility)}</div>
                    </div>
                    <RiskBadge level={row.Risk_Group || (row.Pred_Label === 1 ? 'High' : 'Low')} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-6 rounded-2xl border border-dashed border-white/10 p-5 text-sm theme-text-muted">当前暂无可展示的资产快照。</div>
          )}
        </Card>
      </div>
    </div>
  );
}

export function AnalyzeWorkbench() {
  const [availableSymbols, setAvailableSymbols] = useState([]);
  const [latestDate, setLatestDate] = useState(null);
  const [selected, setSelected] = useState([]);
  const [weights, setWeights] = useState([]);
  const [analysisDate, setAnalysisDate] = useState('');
  const [equalWeight, setEqualWeight] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  useEffect(() => {
    async function loadUniverse() {
      const response = await fetch('/api/analyze');
      const payload = await response.json();
      if (!payload.ok) {
        setError(payload.error || '加载资产池失败。');
        return;
      }
      setAvailableSymbols(payload.symbols || []);
      setLatestDate(payload.latestDate || null);
    }
    loadUniverse();
  }, []);

  useEffect(() => {
    if (equalWeight) {
      setWeights(emptyWeights(selected));
    } else if (weights.length !== selected.length) {
      setWeights(selected.map((_, idx) => weights[idx] ?? ''));
    }
  }, [selected, equalWeight]);

  const validationMessage = useMemo(() => {
    if (selected.length < 1) return '请至少选择 1 支资产。';
    if (selected.length > 5) return '最多只能选择 5 支资产。';
    const numericWeights = weights.map((item) => Number(item));
    if (selected.length > 1 && !equalWeight) {
      if (numericWeights.some((item) => !Number.isFinite(item) || item < 0)) return '权重必须是非负数。';
      const total = numericWeights.reduce((sum, item) => sum + item, 0);
      if (total <= 0) return '权重总和必须大于 0。';
    }
    return '';
  }, [selected, weights, equalWeight]);

  function toggleSymbol(symbol) {
    setError('');
    setResult(null);
    setSelected((prev) => {
      if (prev.includes(symbol)) return prev.filter((item) => item !== symbol);
      if (prev.length >= 5) return prev;
      return [...prev, symbol];
    });
  }

  function applyEqualWeight() {
    setEqualWeight(true);
    setWeights(emptyWeights(selected));
  }

  function onWeightChange(index, value) {
    setEqualWeight(false);
    setWeights((prev) => prev.map((item, idx) => (idx === index ? value : item)));
  }

  function resetAll() {
    setSelected([]);
    setWeights([]);
    setAnalysisDate('');
    setEqualWeight(true);
    setError('');
    setResult(null);
  }

  async function submit() {
    if (validationMessage) {
      setError(validationMessage);
      return;
    }
    setLoading(true);
    setError('');
    setResult(null);

    const payload = { symbols: selected };
    if (selected.length > 1 && !equalWeight) {
      payload.weights = weights.map((item) => Number(item));
    }
    if (analysisDate) payload.analysis_date = analysisDate;

    try {
      const response = await fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok || !data.ok) {
        throw new Error(data.error || '分析请求未成功，请稍后重试。');
      }
      setResult(data);
    } catch (err) {
      setError(err.message || '分析请求未成功，请稍后重试。');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        eyebrow="/analyze"
        title="自选资产分析"
        subtitle="从可选资产池中选择 1 到 5 支资产，可生成单资产分析或组合风险诊断结果。"
        action={<div className="rounded-full bg-white/[0.04] px-4 py-2 text-sm theme-text-secondary">默认日期 {latestDate || '加载中'}</div>}
      />

      <div className="grid gap-6 xl:grid-cols-[420px_1fr]">
        <Card className="p-6">
          <p className="section-title">分析配置</p>
          <h3 className="mt-2 text-xl font-semibold theme-text-primary">分析配置</h3>

          <div className="mt-6">
            <div className="mb-3 text-sm theme-text-muted">选择资产（1-5 支）</div>
            <div className="flex flex-wrap gap-2">
              {availableSymbols.map((symbol) => {
                const active = selected.includes(symbol);
                const disabled = !active && selected.length >= 5;
                return (
                  <button
                    key={symbol}
                    type="button"
                    onClick={() => toggleSymbol(symbol)}
                    disabled={disabled}
                    className={`rounded-full px-4 py-2 text-sm font-medium transition ${
                      active
                        ? 'bg-cyan-400 text-slate-950'
                        : disabled
                          ? 'cursor-not-allowed bg-white/[0.03] text-slate-600'
                          : 'bg-white/[0.04] theme-text-secondary hover:bg-white/[0.08]'
                    }`}
                  >
                    {symbol}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="mt-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="text-sm theme-text-muted">权重设置</div>
              <button type="button" onClick={applyEqualWeight} className="rounded-full bg-white/[0.04] px-3 py-1 text-xs text-cyan-300 hover:bg-white/[0.08]">一键等权</button>
            </div>
            {selected.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-white/10 p-4 text-sm theme-text-muted">请选择资产后设置权重。</div>
            ) : (
              <div className="space-y-3">
                {selected.map((symbol, index) => (
                  <div key={symbol} className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.03] px-4 py-3">
                    <div className="w-20 text-sm font-semibold theme-text-primary">{symbol}</div>
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      value={weights[index] ?? ''}
                      onChange={(event) => onWeightChange(index, event.target.value)}
                      disabled={selected.length === 1}
                      className="w-full rounded-xl border border-white/10 bg-ink px-3 py-2 text-sm theme-text-primary outline-none ring-0 placeholder:text-slate-500"
                    />
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="mt-6">
            <div className="mb-3 text-sm theme-text-muted">分析日期（留空则使用最新可用日期）</div>
            <input
              type="date"
              value={analysisDate}
              onChange={(event) => setAnalysisDate(event.target.value)}
              className="w-full rounded-2xl border border-white/10 bg-ink px-4 py-3 text-sm theme-text-primary outline-none"
            />
          </div>

          {error ? <div className="mt-6 rounded-2xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-200">{error}</div> : null}

          <div className="mt-6 flex gap-3">
            <button type="button" onClick={submit} disabled={loading} className="flex-1 rounded-2xl bg-cyan-400 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-60">
              {loading ? '分析处理中...' : '开始分析'}
            </button>
            <button type="button" onClick={resetAll} className="rounded-2xl border border-white/10 bg-white/[0.03] px-4 py-3 text-sm font-medium theme-text-secondary hover:bg-white/[0.06]">
              重置
            </button>
          </div>
        </Card>

        <div className="space-y-6">
          {result ? (
            <AnalysisSummary result={result} />
          ) : (
            <Card className="flex min-h-[540px] items-center justify-center p-10">
              <div className="max-w-xl text-center">
                <p className="section-title">分析工作台</p>
                <h3 className="mt-3 text-2xl font-semibold theme-text-primary">等待分析结果</h3>
                <p className="mt-4 text-sm leading-7 theme-text-secondary">请选择 1 至 5 支资产并提交分析，系统将返回对应的资产诊断或组合风险结果。</p>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
