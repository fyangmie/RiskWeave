import { notFound } from "next/navigation";

import { AppShell } from "@/components/app-shell";
import { AssetView } from "@/components/asset-view";
import {
  getAssetDetail,
  getLatestSelectedAssetAnalysis,
  getLatestSelectedReport,
  getLatestSelectedSymbols,
  listAssetSymbols,
} from "@/lib/data";

export async function generateStaticParams() {
  const symbols = await listAssetSymbols();
  return symbols.map((symbol) => ({ symbol }));
}

function mergeDynamicAsset(baseAsset, selectedAsset, symbol) {
  const isSameAsset = selectedAsset && selectedAsset.symbol === symbol;
  if (isSameAsset === true) {
    return {
      ...baseAsset,
      symbol,
      risk_level: selectedAsset.current_risk_level,
      latest_prediction: selectedAsset.latest_prediction,
      per_stock_metrics: selectedAsset.per_stock_metrics,
      recent_history: selectedAsset.recent_risk_history,
      summary_text: selectedAsset.summary_text,
      dynamic_mode: true,
    };
  }
  return baseAsset;
}

export default async function AssetPage({ params }) {
  const { symbol } = await params;
  const upper = symbol.toUpperCase();
  const [asset, latestSelectedAsset, latestSelectedReport, latestSelectedSymbols] = await Promise.all([
    getAssetDetail(upper),
    getLatestSelectedAssetAnalysis(),
    getLatestSelectedReport(),
    getLatestSelectedSymbols(),
  ]);

  if (asset === null) {
    notFound();
  }

  const merged = mergeDynamicAsset(asset, latestSelectedAsset, upper);
  const quickSwitchSymbols = (latestSelectedSymbols || [])
    .filter((item) => (item === upper ? false : true))
    .slice(0, 5);
  const quickSwitchTitle = latestSelectedReport && latestSelectedReport.mode === "portfolio"
    ? "最近分析资产"
    : "资产快捷切换";

  return (
    <AppShell currentPath="/asset">
      <AssetView
        asset={merged}
        symbol={upper}
        quickSwitchSymbols={quickSwitchSymbols}
        quickSwitchTitle={quickSwitchTitle}
      />
    </AppShell>
  );
}
