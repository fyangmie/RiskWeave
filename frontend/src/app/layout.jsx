import "./globals.css";

import { ThemeController } from "@/components/theme-controller";

export const metadata = {
  title: "RiskWeave | 风险识别与组合洞察平台",
  description: "RiskWeave 面向投研与财富管理场景，提供资产风险识别与组合洞察能力。",
};

const themeInitScript = `
(function () {
  try {
    var saved = window.localStorage.getItem("risk-platform-theme");
    var theme = saved === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", theme);
  } catch (error) {
    document.documentElement.setAttribute("data-theme", "dark");
  }
})();
`;

export default function RootLayout({ children }) {
  return (
    <html lang="zh-CN" suppressHydrationWarning>
      <body>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
        {children}
        <ThemeController />
      </body>
    </html>
  );
}
