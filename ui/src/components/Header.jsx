import React from "react";
import { useLocation } from "react-router-dom";

const PAGE_LABELS = {
  "/":                      { label: "Mission Overview",        chip: "Overview" },
  "/upload":                { label: "Upload Triplet",          chip: "Data Ingestion" },
  "/data-products":         { label: "Data Products",           chip: "Real GOES ABI" },
  "/interpolation-results": { label: "Interpolation Results",   chip: "Temporal Interpolation" },
  "/scientific-evaluation": { label: "Scientific Evaluation",   chip: "512×512 Validation" },
  "/reliability-analysis":  { label: "Reliability Analysis",    chip: "Uncertainty Mapping" },
  "/adaptive-roi":          { label: "Adaptive ROI",            chip: "Priority Detection" },
  "/scientific-outputs":    { label: "Scientific Outputs",      chip: "Export Ready" },
  "/validation-roadmap":    { label: "Validation Roadmap",      chip: "Mission Planning" },
};

export default function Header() {
  const { pathname } = useLocation();
  const page = PAGE_LABELS[pathname] ?? { label: "CloudFlow-X", chip: "Overview" };

  return (
    <header className="flex items-center justify-between border-b border-line bg-surface px-6 py-3 flex-none">
      <div className="flex items-center gap-3">
        <p className="text-[0.88rem] font-semibold text-ink-900">{page.label}</p>
        <span className="chip-info rounded px-2 py-0.5 text-[0.62rem] font-medium tracking-wide">
          {page.chip}
        </span>
      </div>

      <div className="flex items-center gap-4 text-ink-500">
        <span className="text-[0.7rem]">ISRO BAH 2026 · PS-12</span>
        <span className="data-mono text-[0.7rem] text-success-600">Best: Optical Flow</span>
      </div>
    </header>
  );
}
