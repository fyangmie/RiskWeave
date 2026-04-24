import Link from 'next/link';

export default function NotFound() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-ink px-6 text-white">
      <div className="glass-card max-w-lg p-10 text-center">
        <p className="section-title">RiskWeave</p>
        <h1 className="section-subtitle">未找到对应资产页面</h1>
        <p className="mt-4 text-sm leading-7 text-slate-300">
          未找到对应资产信息，请确认资产代码是否有效。
        </p>
        <Link href="/dashboard" className="mt-6 inline-flex rounded-full bg-cyan-400 px-5 py-2 text-sm font-semibold text-slate-950">
          返回首页
        </Link>
      </div>
    </div>
  );
}
