import React from "react";
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard, ImageIcon, GitCompareArrows, LineChart,
  ShieldAlert, Target, Database, ListChecks, SatelliteDish, Upload,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/",                      label: "Overview",               icon: LayoutDashboard },
  { to: "/upload",                label: "Upload Triplet",         icon: Upload },
  { to: "/data-products",         label: "Data Products",          icon: ImageIcon },
  { to: "/interpolation-results", label: "Interpolation Results",  icon: GitCompareArrows },
  { to: "/scientific-evaluation", label: "Scientific Evaluation",  icon: LineChart },
  { to: "/reliability-analysis",  label: "Reliability Analysis",   icon: ShieldAlert },
  { to: "/adaptive-roi",          label: "Adaptive ROI",           icon: Target },
  { to: "/scientific-outputs",    label: "Scientific Outputs",     icon: Database },
  { to: "/validation-roadmap",    label: "Validation Roadmap",     icon: ListChecks },
];

export default function Sidebar() {
  return (
    <aside className="flex h-screen w-[232px] flex-none flex-col border-r border-line bg-surface">
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-line">
        <div className="flex h-8 w-8 flex-none items-center justify-center rounded-md bg-brand-50">
          <SatelliteDish className="h-4 w-4" strokeWidth={1.75} style={{ color: "#2c4768" }} />
        </div>
        <div>
          <p className="text-[0.88rem] font-semibold leading-tight text-ink-900">CloudFlow-X</p>
          <p className="text-[0.66rem] leading-tight text-ink-400">Satellite Interpolation</p>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto px-3 py-4">
        <p className="label-eyebrow px-2.5 pb-2.5 text-ink-400">Navigation</p>
        <ul className="flex flex-col gap-0.5">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <li key={to}>
              <NavLink
                to={to}
                end={to === "/"}
                className={({ isActive }) =>
                  "focus-ring flex items-center gap-2.5 rounded-md px-2.5 py-2 text-[0.82rem] font-medium transition-colors " +
                  (isActive ? "nav-active" : "nav-inactive")
                }
              >
                <Icon className="h-[15px] w-[15px] flex-none" strokeWidth={1.75} />
                <span>{label}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>

      {/* Footer */}
      <div className="border-t border-line px-4 py-4">
        <div className="rounded-md border border-line2 bg-paper px-3 py-2.5">
          <div className="flex items-center gap-2 mb-1">
            <div className="h-1.5 w-1.5 rounded-full bg-success-500"></div>
            <p className="text-[0.62rem] font-semibold uppercase tracking-wide text-ink-500">Status</p>
          </div>
          <p className="data-mono text-[0.68rem] text-ink-500">v2.1.0 · GOES-512 validated</p>
        </div>
      </div>
    </aside>
  );
}
