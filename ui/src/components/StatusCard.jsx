import React from "react";

const TONE = {
  green:  { dot: "bg-success-500", label: "Nominal", text: "text-success-600" },
  amber:  { dot: "bg-warning-500", label: "Advisory", text: "text-warning-600" },
  blue:   { dot: "bg-brand-500",   label: "Active",   text: "text-brand-600" },
  violet: { dot: "bg-accent2-500", label: "Staged",   text: "text-accent2-600" },
};

export default function StatusCard({ title, value, detail, tone = "blue" }) {
  const t = TONE[tone] ?? TONE.blue;
  return (
    <div className="surface-card flex flex-col gap-2 px-4 py-3.5 shadow-card">
      <div className="flex items-center gap-2">
        <span className={`h-1.5 w-1.5 rounded-full ${t.dot}`}></span>
        <p className={`label-eyebrow ${t.text}`}>{t.label}</p>
      </div>
      <p className="text-[0.68rem] font-medium uppercase tracking-wide text-ink-400">{title}</p>
      <p className="text-[0.85rem] font-semibold leading-tight text-ink-900">{value}</p>
      {detail && <p className="text-[0.74rem] leading-snug text-ink-500">{detail}</p>}
    </div>
  );
}
