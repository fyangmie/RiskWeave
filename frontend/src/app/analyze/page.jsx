import { AppShell } from '@/components/app-shell';
import { AnalyzeWorkbench } from '@/components/analyze-workbench';

export default function AnalyzePage() {
  return (
    <AppShell currentPath="/analyze">
      <AnalyzeWorkbench />
    </AppShell>
  );
}
