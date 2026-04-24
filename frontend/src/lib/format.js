export function formatPercent(value, digits = 1, fallback = '暂无') {
  if (value === null || value === undefined) return fallback;
  return `${(value * 100).toFixed(digits)}%`;
}

export function formatScore(value, digits = 3, fallback = '暂无') {
  if (value === null || value === undefined) return fallback;
  return Number(value).toFixed(digits);
}

export function formatSignedPercent(value, digits = 2, fallback = '暂无') {
  if (value === null || value === undefined) return fallback;
  const sign = value > 0 ? '+' : '';
  return `${sign}${(value * 100).toFixed(digits)}%`;
}

export function formatFuturePercent(value, digits = 2) {
  return formatPercent(value, digits, '未来窗口未闭合');
}

export function formatFutureSignedPercent(value, digits = 2) {
  return formatSignedPercent(value, digits, '未来窗口未闭合');
}

export function formatDate(value) {
  if (!value) return '暂无';
  return value;
}

export function safeText(value, fallback = '暂无') {
  return value === null || value === undefined || value === '' ? fallback : String(value);
}

export function riskLevelLabel(level) {
  if (!level) return '未知';
  const map = { High: '高风险', Medium: '中风险', Low: '低风险' };
  return map[level] || level;
}

export function riskLevelClass(level) {
  if (level === 'High' || level === '高风险') return 'bg-red-500/15 text-red-300 ring-red-400/30';
  if (level === 'Medium' || level === '中风险') return 'bg-amber-500/15 text-amber-300 ring-amber-400/30';
  return 'bg-emerald-500/15 text-emerald-300 ring-emerald-400/30';
}
