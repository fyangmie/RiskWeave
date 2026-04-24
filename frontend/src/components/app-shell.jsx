import Link from 'next/link';

const navItems = [
  { href: '/dashboard', label: '仪表盘' },
  { href: '/analyze', label: '动态分析' },
  { href: '/portfolio', label: '组合诊断' },
  { href: '/report', label: '日报' },
];

function NavLink({ href, label, active }) {
  const stateClass = active ? 'active' : 'inactive';
  return (
    <Link href={href} className={'theme-nav-link ' + stateClass}>
      {label}
    </Link>
  );
}

export async function AppShell({ currentPath, children }) {
  return (
    <div className="min-h-screen bg-grid bg-[size:28px_28px] px-4 py-4 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <header className="glass-card mb-6 flex flex-col gap-4 p-5 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="section-title">RiskWeave</p>
            <h1 className="mt-2 text-2xl font-semibold theme-text-primary">多资产风险识别与组合洞察平台</h1>
            <p className="mt-2 text-sm theme-text-muted">
              面向投研与财富管理场景，提供风险监测、资产诊断与组合洞察能力。
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {navItems.map((item) => (
              <NavLink key={item.href} {...item} active={currentPath === item.href} />
            ))}
          </div>
        </header>
        {children}
      </div>
    </div>
  );
}
