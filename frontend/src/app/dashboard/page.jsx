import { AppShell } from '@/components/app-shell';
import { DashboardOverview } from '@/components/dashboard-overview';
import { getDailyReport, getLatestSelectedReport, getLatestSelectedSummary, getMarketOverview } from '@/lib/data';

export default async function DashboardPage() {
  const [marketOverview, dailyReport, latestSelectedReport, latestSelectedSummary] = await Promise.all([
    getMarketOverview(),
    getDailyReport(),
    getLatestSelectedReport(),
    getLatestSelectedSummary(),
  ]);

  return (
    <AppShell currentPath="/dashboard">
      <DashboardOverview
        marketOverview={marketOverview}
        dailyReport={dailyReport}
        latestSelectedReport={latestSelectedReport}
        latestSelectedSummary={latestSelectedSummary}
      />
    </AppShell>
  );
}
