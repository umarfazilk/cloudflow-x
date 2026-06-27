import React from "react";

const ACCENT_DOT = {
  green: "bg-success-500",
  amber: "bg-warning-500",
  blue: "bg-brand-500",
  teal: "bg-accent2-500",
  violet: "bg-accent2-500",
};

export default function KpiCard({ label, value, suffix = "", accent = "blue" }) {
  const dot = ACCENT_DOT[accent] ?? ACCENT_DOT.blue;
  return (
    <div className="surface-card flex flex-col gap-2 px-4 py-3.5 shadow-card">
      <div className="flex items-center gap-1.5">
        <span className={`h-1.5 w-1.5 rounded-full ${dot}`}></span>
        <p className="label-eyebrow text-ink-400">{label}</p>
      </div>
      <p className="data-mono text-[1.4rem] font-semibold leading-none text-ink-900">
        {value}
        {suffix && <span className="ml-0.5 text-[0.8rem] font-medium text-ink-400">{suffix}</span>}
      </p>
    </div>
  );
}
