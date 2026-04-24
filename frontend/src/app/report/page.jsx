import { AppShell } from '@/components/app-shell';
import { ReportView } from '@/components/report-view';
import { getDailyReport, getLatestSelectedReport, getMarketOverview } from '@/lib/data';

export default async function ReportPage() {
  const [report, marketOverview, latestSelectedReport] = await Promise.all([
    getDailyReport(),
    getMarketOverview(),
    getLatestSelectedReport(),
  ]);

  return (
    <AppShell currentPath="/report">
      <ReportView report={report} marketOverview={marketOverview} latestSelectedReport={latestSelectedReport} />
    </AppShell>
  );
}
