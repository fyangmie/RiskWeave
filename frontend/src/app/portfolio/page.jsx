import { AppShell } from '@/components/app-shell';
import { PortfolioView } from '@/components/portfolio-view';
import { getLatestSelectedPortfolioAnalysis, getPortfolioAnalysis } from '@/lib/data';

export default async function PortfolioPage() {
  const [portfolio, latestSelectedPortfolio] = await Promise.all([
    getPortfolioAnalysis(),
    getLatestSelectedPortfolioAnalysis(),
  ]);

  return (
    <AppShell currentPath="/portfolio">
      <PortfolioView portfolio={portfolio} latestSelectedPortfolio={latestSelectedPortfolio} />
    </AppShell>
  );
}
