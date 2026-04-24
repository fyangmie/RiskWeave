import { formatPercent, riskLevelClass, riskLevelLabel } from '@/lib/format';

export function Card({ className = '', children }) {
  return <div className={'glass-card ' + className}>{children}</div>;
}

export function RiskBadge({ level }) {
  return (
    <span className={'inline-flex rounded-full px-3 py-1 text-xs font-semibold ring-1 ' + riskLevelClass(level)}>
      {riskLevelLabel(level)}
    </span>
  );
}

export function SectionHeader({ eyebrow, title, subtitle, action }) {
  return (
    <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
      <div>
        {eyebrow ? <p className="section-title">{eyebrow}</p> : null}
        <h2 className="section-subtitle">{title}</h2>
        {subtitle ? <p className="mt-2 max-w-3xl text-sm leading-7 theme-text-muted">{subtitle}</p> : null}
      </div>
      {action}
    </div>
  );
}

export function MetricCard({ label, value, helper, tone = 'default' }) {
  const toneClass = tone === 'good' ? 'text-emerald-400' : tone === 'warn' ? 'text-amber-400' : tone === 'bad' ? 'text-rose-400' : 'theme-text-primary';
  return (
    <Card className="p-5">
      <p className="text-xs uppercase tracking-[0.2em] theme-text-subtle">{label}</p>
      <div className={'mt-3 text-3xl font-semibold ' + toneClass}>{value}</div>
      {helper ? <p className="mt-2 text-sm theme-text-muted">{helper}</p> : null}
    </Card>
  );
}

export function ProgressBar({ value, color = 'bg-cyan-400' }) {
  const width = Math.max(0, Math.min(100, value * 100)) + '%';
  return (
    <div className="mt-3 h-2 rounded-full theme-track">
      <div className={'h-2 rounded-full ' + color} style={{ width }} />
    </div>
  );
}

export function DonutScore({ score, label }) {
  const pct = Math.max(0, Math.min(100, (score ?? 0) * 100));
  const background = 'conic-gradient(#22d3ee 0 ' + pct + '%, var(--track-bg) ' + pct + '% 100%)';
  const style = { background };
  return (
    <div className="flex items-center gap-5">
      <div className="relative h-28 w-28 rounded-full p-2" style={style}>
        <div className="theme-surface-strong flex h-full w-full items-center justify-center rounded-full text-center">
          <div>
            <div className="text-3xl font-semibold theme-text-primary">{formatPercent(score, 0)}</div>
            <div className="mt-1 text-[11px] uppercase tracking-[0.2em] theme-text-subtle">{label}</div>
          </div>
        </div>
      </div>
    </div>
  );
}

export function Sparkline({ values = [], color = '#22d3ee' }) {
  const clean = values.filter((value) => (value === null || value === undefined) ? false : true);
  if (clean.length === 0) {
    return <div className="flex h-20 items-center justify-center text-sm theme-text-subtle">暂无序列数据</div>;
  }
  const min = Math.min(...clean);
  const max = Math.max(...clean);
  const span = max - min || 1;
  const points = values
    .map((value, index) => {
      const previous = clean[Math.max(0, index - 1)] ?? clean[0];
      const safe = value ?? previous;
      const x = (index / Math.max(values.length - 1, 1)) * 100;
      const y = 100 - ((safe - min) / span) * 100;
      return x + String.fromCharCode(44) + y;
    })
    .join(' ');

  return (
    <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="h-24 w-full overflow-visible">
      <polyline fill="none" stroke={color} strokeWidth="3" points={points} />
    </svg>
  );
}

export function StatRow({ label, value }) {
  return (
    <div className="theme-border-subtle flex items-center justify-between border-b py-3 text-sm last:border-b-0">
      <span className="theme-text-muted">{label}</span>
      <span className="font-medium theme-text-primary">{value}</span>
    </div>
  );
}
