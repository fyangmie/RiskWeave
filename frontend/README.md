# Frontend Prototype

基于 Next.js + Tailwind 构建的高保真前端演示原型。

## Pages
- `/dashboard`
- `/portfolio`
- `/asset/[symbol]`
- `/report`

## Data Source
直接读取：
- `../代码-initial/risk_phase3_outputs/demo_json/market_overview.json`
- `../代码-initial/risk_phase3_outputs/demo_json/portfolio_analysis.json`
- `../代码-initial/risk_phase3_outputs/demo_json/daily_report.json`
- `../代码-initial/risk_phase3_outputs/demo_json/asset_detail_<SYMBOL>.json`

## Start
```bash
cd frontend
npm install
npm run dev
```

打开：`http://localhost:3000/dashboard`
