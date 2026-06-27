import React from "react";
import PageContainer from "../components/PageContainer.jsx";
import ImageCard from "../components/ImageCard.jsx";
import { roiMaps, roiRegionTable, roiSummary } from "../data/metrics.js";

export default function AdaptiveROI() {
  return (
    <PageContainer
      eyebrow="Adaptive ROI · Priority Detection"
      title="Adaptive Region of Interest"
      description="High-priority regions flagged by co-occurrence of high uncertainty and high motion magnitude."
    >
      <div className="grid grid-cols-2 gap-3">
        <div className="surface-card px-4 py-3 shadow-card">
          <p className="label-eyebrow mb-1 text-ink-400">ROI Area</p>
          <p className="data-mono text-[1.1rem] font-semibold text-ink-900">{roiSummary.roiAreaPercentage.toFixed(3)}%</p>
        </div>
        <div className="surface-card px-4 py-3 shadow-card">
          <p className="label-eyebrow mb-1 text-ink-400">High-Priority Regions</p>
          <p className="data-mono text-[1.1rem] font-semibold text-warning-600">{roiSummary.highPriorityRegionCount}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {roiMaps.map((m) => (
          <div key={m.id} className="surface-card p-4 shadow-card">
            <ImageCard title={m.title} image={m.image} aspect="aspect-[4/3]" />
            <p className="mt-2 text-[0.74rem] text-ink-500">{m.note}</p>
          </div>
        ))}
      </div>

      <div className="overflow-hidden rounded-card border border-line">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-paper border-b border-line">
              {["Region ID","Area","Priority","Driver","Status"].map((h) => (
                <th key={h} className="px-4 py-2.5 text-[0.66rem] uppercase tracking-wide font-semibold text-ink-500">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {roiRegionTable.map((row) => (
              <tr key={row.id} className="border-t border-line2">
                <td className="px-4 py-2.5 data-mono text-[0.75rem] text-brand-600">{row.id}</td>
                <td className="px-4 py-2.5 text-[0.78rem] text-ink-900">{row.area}</td>
                <td className="px-4 py-2.5"><span className="chip-warning rounded px-2 py-0.5 text-[0.6rem] font-semibold">{row.priority}</span></td>
                <td className="px-4 py-2.5 text-[0.78rem] text-ink-500">{row.driver}</td>
                <td className="px-4 py-2.5 text-[0.78rem] text-ink-500">{row.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </PageContainer>
  );
}
