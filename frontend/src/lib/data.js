import { promises as fs } from 'fs';
import path from 'path';

function normalizeValue(value) {
  if (value === null || value === undefined) return null;
  if (typeof value === 'number') {
    return Number.isFinite(value) ? value : null;
  }
  if (Array.isArray(value)) return value.map(normalizeValue);
  if (typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, normalizeValue(item)]));
  }
  return value;
}

function latestRuntimeDir() {
  return path.join(process.cwd(), '..', '代码-initial', 'risk_universe_v1_outputs', 'latest_runtime');
}

function legacyDemoDir() {
  return path.join(process.cwd(), '..', '代码-initial', 'risk_phase3_outputs', 'demo_json');
}

async function readJsonFrom(dirPath, fileName) {
  const filePath = path.join(dirPath, fileName);
  const content = await fs.readFile(filePath, 'utf8');
  const sanitized = content
    .replace(/\bNaN\b/g, 'null')
    .replace(/\bInfinity\b/g, 'null')
    .replace(/\b-Infinity\b/g, 'null');
  return normalizeValue(JSON.parse(sanitized));
}

async function readPreferredJson(fileName) {
  try {
    return await readJsonFrom(latestRuntimeDir(), fileName);
  } catch {
    return readJsonFrom(legacyDemoDir(), fileName);
  }
}

export async function getMarketOverview() {
  return readPreferredJson('market_overview.json');
}

export async function getPortfolioAnalysis() {
  return readPreferredJson('portfolio_analysis.json');
}

export async function getDailyReport() {
  return readPreferredJson('daily_report.json');
}

export async function getAssetDetail(symbol) {
  try {
    return await readPreferredJson('asset_detail_' + symbol + '.json');
  } catch {
    return null;
  }
}

export async function getLatestSelectedReport() {
  try {
    return await readJsonFrom(latestRuntimeDir(), 'latest_selected_report.json');
  } catch {
    return null;
  }
}

export async function getLatestSelectedAssetAnalysis() {
  try {
    return await readJsonFrom(latestRuntimeDir(), 'latest_selected_asset_analysis.json');
  } catch {
    return null;
  }
}

export async function getLatestSelectedPortfolioAnalysis() {
  try {
    return await readJsonFrom(latestRuntimeDir(), 'latest_selected_portfolio_analysis.json');
  } catch {
    return null;
  }
}

export async function getLatestSelectedSummary() {
  try {
    return await readJsonFrom(latestRuntimeDir(), 'latest_selected_summary.json');
  } catch {
    return null;
  }
}

export async function getLatestSelectedSymbols() {
  const [latestReport, latestAsset] = await Promise.all([
    getLatestSelectedReport(),
    getLatestSelectedAssetAnalysis(),
  ]);

  const fromReport = latestReport && latestReport.selected_symbols;
  if (Array.isArray(fromReport) && fromReport.length) {
    return Array.from(new Set(fromReport.map((symbol) => String(symbol).toUpperCase())));
  }

  const fromAsset = latestAsset && latestAsset.symbol;
  if (fromAsset) {
    return [String(fromAsset).toUpperCase()];
  }

  return [];
}

export async function listAssetSymbols() {
  try {
    const files = await fs.readdir(latestRuntimeDir());
    const symbols = files
      .filter((name) => name.startsWith('asset_detail_') && name.endsWith('.json'))
      .map((name) => name.replace('asset_detail_', '').replace('.json', ''))
      .sort();
    if (symbols.length) return symbols;
  } catch {}

  const files = await fs.readdir(legacyDemoDir());
  return files
    .filter((name) => name.startsWith('asset_detail_') && name.endsWith('.json'))
    .map((name) => name.replace('asset_detail_', '').replace('.json', ''))
    .sort();
}
