import React from "react";
import PageContainer from "../components/PageContainer.jsx";
import ImageCard from "../components/ImageCard.jsx";
import { reliabilityMaps, uncertaintySummary } from "../data/metrics.js";

export default function ReliabilityAnalysis() {
  const kpis = [
    { label: "Mean Uncertainty", value: uncertaintySummary.meanUncertainty.toFixed(4), dot: "bg-warning-500" },
    { label: "Mean Confidence",  value: uncertaintySummary.meanConfidence.toFixed(4),  dot: "bg-success-500" },
    { label: "High-Uncertainty Area", value: `${uncertaintySummary.highUncertaintyArea.toFixed(3)}%`, dot: "bg-danger-500" },
    { label: "Low-Uncertainty Area",  value: `${uncertaintySummary.lowUncertaintyArea.toFixed(2)}%`, dot: "bg-brand-500" },
  ];
  return (
    <PageContainer
      eyebrow="Reliability Analysis · Uncertainty Mapping"
      title="Reliability & Uncertainty"
      description="Per-pixel reliability scores derived from motion magnitude, model disagreement, and confidence estimation."
    >
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {kpis.map((k) => (
          <div key={k.label} className="surface-card px-4 py-3 shadow-card">
            <div className="flex items-center gap-1.5 mb-1.5">
              <span className={`h-1.5 w-1.5 rounded-full ${k.dot}`}></span>
              <p className="label-eyebrow text-ink-400">{k.label}</p>
            </div>
            <p className="data-mono text-[1.1rem] font-semibold text-ink-900">{k.value}</p>
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {reliabilityMaps.map((m) => (
          <div key={m.id} className="surface-card p-4 shadow-card">
            <ImageCard title={m.title} image={m.image} aspect="aspect-[4/3]" />
            <p className="mt-2 text-[0.76rem] text-ink-500">{m.note}</p>
          </div>
        ))}
      </div>
    </PageContainer>
  );
}
