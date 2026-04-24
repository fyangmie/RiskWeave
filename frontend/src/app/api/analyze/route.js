import { promises as fs } from 'fs';
import path from 'path';
import { execFile } from 'child_process';
import { NextResponse } from 'next/server';

const PROJECT_ROOT = path.resolve(process.cwd(), '..');
const CODE_DIR = path.join(PROJECT_ROOT, '代码-initial');
const RESULT_DIR = path.join(CODE_DIR, 'risk_universe_v1_outputs', 'evaluation_results');
const OUTPUT_DIR = path.join(CODE_DIR, 'risk_universe_v1_outputs', 'interactive_analysis');
const LATEST_RUNTIME_DIR = path.join(CODE_DIR, 'risk_universe_v1_outputs', 'latest_runtime');
const SCRIPT_PATH = path.join(CODE_DIR, 'run_selected_portfolio_analysis.py');
const CONDA_BIN = '/nvme1/anaconda3/bin/conda';

function cleanValue(value) {
  if (value === null || value === undefined) return null;
  if (typeof value === 'number') return Number.isFinite(value) ? value : null;
  if (Array.isArray(value)) return value.map(cleanValue);
  if (typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, cleanValue(item)]));
  }
  return value;
}

async function readJson(filePath) {
  const text = await fs.readFile(filePath, 'utf8');
  const sanitized = text
    .replace(/\bNaN\b/g, 'null')
    .replace(/\bInfinity\b/g, 'null')
    .replace(/\b-Infinity\b/g, 'null');
  return cleanValue(JSON.parse(sanitized));
}

async function writeJson(filePath, payload) {
  await fs.mkdir(path.dirname(filePath), { recursive: true });
  await fs.writeFile(filePath, JSON.stringify(cleanValue(payload), null, 2), 'utf8');
}

async function loadUniverseMeta() {
  const csvPath = path.join(RESULT_DIR, 'predictions_with_meta.csv');
  const content = await fs.readFile(csvPath, 'utf8');
  const lines = content.trim().split(/\r?\n/);
  if (lines.length <= 1) {
    return { symbols: [], latestDate: null };
  }
  const headers = lines[0].split(',');
  const stockIdx = headers.indexOf('Stock');
  const dateIdx = headers.indexOf('Prediction_Date');
  const symbols = new Set();
  let latestDate = null;
  for (const line of lines.slice(1)) {
    const cols = line.split(',');
    if (stockIdx >= 0 && cols[stockIdx]) symbols.add(cols[stockIdx]);
    if (dateIdx >= 0 && cols[dateIdx]) {
      if (!latestDate || cols[dateIdx] > latestDate) latestDate = cols[dateIdx];
    }
  }
  return { symbols: Array.from(symbols).sort(), latestDate };
}

function validatePayload(payload, universeSymbols) {
  const symbols = Array.isArray(payload?.symbols)
    ? payload.symbols.map((item) => String(item).trim().toUpperCase()).filter(Boolean)
    : [];
  if (symbols.length < 1 || symbols.length > 5) {
    return { error: '请选择 1 到 5 支股票。' };
  }
  if (new Set(symbols).size !== symbols.length) {
    return { error: '股票列表中存在重复代码。' };
  }
  const invalid = symbols.filter((symbol) => !universeSymbols.includes(symbol));
  if (invalid.length) {
    return { error: `以下股票不在 Universe v1 中：${invalid.join('、')}` };
  }

  let weights = null;
  if (Array.isArray(payload?.weights) && payload.weights.length > 0) {
    weights = payload.weights.map((item) => Number(item));
    if (weights.length !== symbols.length) {
      return { error: '权重数量必须与股票数量一致。' };
    }
    if (weights.some((item) => !Number.isFinite(item) || item < 0)) {
      return { error: '权重必须是非负数。' };
    }
    const total = weights.reduce((sum, item) => sum + item, 0);
    if (total <= 0) {
      return { error: '权重总和必须大于 0。' };
    }
  }

  const analysisDate = payload?.analysis_date ? String(payload.analysis_date) : null;
  if (analysisDate && !/^\d{4}-\d{2}-\d{2}$/.test(analysisDate)) {
    return { error: '分析日期格式必须为 YYYY-MM-DD。' };
  }

  return { symbols, weights, analysisDate };
}

function runAnalysis({ symbols, weights, analysisDate }) {
  const args = ['run', '-n', 'finance', 'python', SCRIPT_PATH, '--symbols', ...symbols, '--result-dir', RESULT_DIR, '--output-dir', OUTPUT_DIR];
  if (weights && weights.length) {
    args.push('--weights', ...weights.map((item) => String(item)));
  }
  if (analysisDate) {
    args.push('--analysis-date', analysisDate);
  }

  return new Promise((resolve, reject) => {
    execFile(CONDA_BIN, args, { cwd: PROJECT_ROOT, maxBuffer: 10 * 1024 * 1024 }, (error, stdout, stderr) => {
      if (error) {
        reject(new Error((stderr || stdout || error.message).trim()));
        return;
      }
      resolve({ stdout, stderr });
    });
  });
}

async function loadAnalysisOutputs(mode) {
  const base = {
    request_payload: await readJson(path.join(OUTPUT_DIR, 'request_payload.json')),
    selected_market_snapshot: await readJson(path.join(OUTPUT_DIR, 'selected_market_snapshot.json')),
    selected_report: await readJson(path.join(OUTPUT_DIR, 'selected_report.json')),
  };
  if (mode === 'single_asset') {
    base.selected_asset_analysis = await readJson(path.join(OUTPUT_DIR, 'selected_asset_analysis.json'));
  } else {
    base.selected_portfolio_analysis = await readJson(path.join(OUTPUT_DIR, 'selected_portfolio_analysis.json'));
  }
  return cleanValue(base);
}

async function syncLatestRuntimeSelection(mode, data) {
  await fs.mkdir(LATEST_RUNTIME_DIR, { recursive: true });
  await writeJson(path.join(LATEST_RUNTIME_DIR, 'latest_selected_request_payload.json'), data.request_payload);
  await writeJson(path.join(LATEST_RUNTIME_DIR, 'latest_selected_market_snapshot.json'), data.selected_market_snapshot);
  await writeJson(path.join(LATEST_RUNTIME_DIR, 'latest_selected_report.json'), data.selected_report);

  const summary = {
    updated_at: new Date().toISOString(),
    mode,
    selected_symbols: data.selected_report?.selected_symbols || [],
    summary_text: data.selected_report?.summary_text || '暂无最新交互分析结果。',
  };
  await writeJson(path.join(LATEST_RUNTIME_DIR, 'latest_selected_summary.json'), summary);

  if (mode === 'single_asset') {
    await writeJson(path.join(LATEST_RUNTIME_DIR, 'latest_selected_asset_analysis.json'), data.selected_asset_analysis);
    try {
      await fs.unlink(path.join(LATEST_RUNTIME_DIR, 'latest_selected_portfolio_analysis.json'));
    } catch {}
  } else {
    await writeJson(path.join(LATEST_RUNTIME_DIR, 'latest_selected_portfolio_analysis.json'), data.selected_portfolio_analysis);
    try {
      await fs.unlink(path.join(LATEST_RUNTIME_DIR, 'latest_selected_asset_analysis.json'));
    } catch {}
  }
}

export async function GET() {
  try {
    const meta = await loadUniverseMeta();
    return NextResponse.json({ ok: true, ...meta });
  } catch (error) {
    return NextResponse.json({ ok: false, error: error.message || '加载股票池失败。' }, { status: 500 });
  }
}

export async function POST(request) {
  try {
    const payload = await request.json();
    const meta = await loadUniverseMeta();
    const validated = validatePayload(payload, meta.symbols);
    if (validated.error) {
      return NextResponse.json({ ok: false, error: validated.error }, { status: 400 });
    }

    const mode = validated.symbols.length === 1 ? 'single_asset' : 'portfolio';
    await runAnalysis(validated);
    const data = await loadAnalysisOutputs(mode);
    await syncLatestRuntimeSelection(mode, data);

    return NextResponse.json({
      ok: true,
      mode,
      available_symbols: meta.symbols,
      latest_date: meta.latestDate,
      ...data,
    });
  } catch (error) {
    return NextResponse.json({ ok: false, error: error.message || '分析执行失败。' }, { status: 500 });
  }
}
