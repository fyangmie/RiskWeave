"use client";

import { useEffect, useState } from "react";

const STORAGE_KEY = "risk-platform-theme";

function applyTheme(theme) {
  if (typeof document === "undefined") return;
  document.documentElement.setAttribute("data-theme", theme);
}

export function ThemeController() {
  const [theme, setTheme] = useState("dark");
  const [open, setOpen] = useState(false);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const hasWindow = typeof window === "undefined" ? false : true;
    const saved = hasWindow ? window.localStorage.getItem(STORAGE_KEY) : null;
    const initial = saved === "light" ? "light" : "dark";
    setTheme(initial);
    applyTheme(initial);
    setReady(true);
  }, []);

  useEffect(() => {
    if (ready === false) return;
    applyTheme(theme);
    window.localStorage.setItem(STORAGE_KEY, theme);
  }, [theme, ready]);

  return (
    <div className="settings-dock">
      {open ? (
        <div id="platform-settings-panel" className="settings-panel">
          <div className="settings-panel-header">
            <div>
              <div className="settings-panel-eyebrow">Platform Settings</div>
              <h3 className="settings-panel-title">界面设置</h3>
            </div>
            <button
              type="button"
              className="settings-icon-button"
              onClick={() => setOpen(false)}
              aria-label="关闭设置面板"
            >
              ×
            </button>
          </div>

          <div className="settings-section">
            <div className="settings-label">主题模式</div>
            <div className="settings-segmented">
              <button
                type="button"
                className={theme === "dark" ? "settings-segment active" : "settings-segment"}
                onClick={() => setTheme("dark")}
              >
                深色模式
              </button>
              <button
                type="button"
                className={theme === "light" ? "settings-segment active" : "settings-segment"}
                onClick={() => setTheme("light")}
              >
                浅色模式
              </button>
            </div>
          </div>

          <div className="settings-hint">
            当前切换会作用于整个平台，包括背景、卡片、文字、按钮、输入框和图形区域。
          </div>
        </div>
      ) : null}

      <button
        type="button"
        className={open ? "settings-trigger active" : "settings-trigger"}
        onClick={() => setOpen((value) => (value ? false : true))}
        aria-expanded={open}
        aria-controls="platform-settings-panel"
      >
        <span className="settings-trigger-icon">⚙</span>
        <span>设置</span>
      </button>
    </div>
  );
}
