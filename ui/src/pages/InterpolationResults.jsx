import React from "react";
import PageContainer from "../components/PageContainer.jsx";
import ImageCard from "../components/ImageCard.jsx";
import MetricTable from "../components/MetricTable.jsx";
import { methods, bestMethodSummary } from "../data/metrics.js";

export default function InterpolationResults() {
  return (
    <PageContainer
      eyebrow="Interpolation Results · 512×512 GOES ABI CMI"
      title="Method Comparison"
      description="All three interpolation strategies evaluated on the same real 512×512 GOES ABI CMI validation triplet."
    >
      {/* Best method banner */}
      <div className="surface-card flex flex-wrap items-center gap-4 px-5 py-3.5 border-success-100 bg-success-50">
        <div className="flex items-center gap-2">
          <div className="h-2 w-2 rounded-full bg-success-500"></div>
          <span className="text-[0.8rem] font-semibold text-success-600">Best Method: Optical Flow Interpolation</span>
        </div>
        {bestMethodSummary.map((s) => (
          <div key={s.metric} className="flex items-center gap-2">
            <span className="text-[0.7rem] text-ink-500">{s.metric}:</span>
            <span className="data-mono text-[0.78rem] font-semibold text-ink-900">{s.value}</span>
          </div>
        ))}
      </div>

      {/* Method cards */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {methods.map((m) => (
          <div key={m.id} className={`surface-card flex flex-col gap-3 p-4 shadow-card ${m.isBest ? "border-success-200" : ""}`}>
            <div className="flex items-center justify-between">
              <p className="text-[0.85rem] font-semibold text-ink-900">{m.name}</p>
              {m.isBest && <span className="chip-success rounded px-2 py-0.5 text-[0.6rem] font-semibold">BEST</span>}
            </div>
            <ImageCard title="" image={m.image} aspect="aspect-[4/3]" />
            <div className="flex gap-3">
              <div className="flex-1 rounded-md border border-line2 bg-paper px-3 py-2">
                <p className="data-mono text-[0.68rem] text-ink-400">PSNR</p>
                <p className={`data-mono text-[1rem] font-semibold mt-0.5 ${m.isBest ? "text-success-600" : "text-ink-900"}`}>
                  {m.metrics.psnr.toFixed(3)} dB
                </p>
              </div>
              <div className="flex-1 rounded-md border border-line2 bg-paper px-3 py-2">
                <p className="data-mono text-[0.68rem] text-ink-400">RMSE</p>
                <p className="data-mono text-[1rem] font-semibold mt-0.5 text-ink-900">
                  {m.metrics.rmse.toFixed(6)}
                </p>
              </div>
            </div>
            <p className="text-[0.76rem] leading-relaxed text-ink-500">{m.description}</p>
          </div>
        ))}
      </div>

      {/* Full metric table */}
      <section>
        <p className="label-eyebrow mb-3 text-ink-400">Full Metrics · 512×512 Real GOES ABI CMI</p>
        <MetricTable />
      </section>

      {/* Strengths/Limitations */}
      <div className="overflow-hidden rounded-card border border-line">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="bg-paper border-b border-line">
              {["Method", "Strengths", "Limitations"].map((h) => (
                <th key={h} className="px-4 py-3 text-[0.68rem] font-semibold uppercase tracking-wide text-ink-500">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {methods.map((m) => (
              <tr key={m.id} className="border-t border-line2">
                <td className="px-4 py-2.5 text-[0.8rem] font-medium text-ink-900">
                  {m.name} {m.isBest && <span className="chip-success ml-1 rounded px-1.5 py-0.5 text-[0.58rem]">BEST</span>}
                </td>
                <td className="px-4 py-2.5 text-[0.78rem] text-ink-500">{m.strengths}</td>
                <td className="px-4 py-2.5 text-[0.78rem] text-ink-500">{m.limitations}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </PageContainer>
  );
}
