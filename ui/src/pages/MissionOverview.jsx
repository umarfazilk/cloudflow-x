import React from "react";
import PageContainer from "../components/PageContainer.jsx";
import StatusCard from "../components/StatusCard.jsx";
import KpiCard from "../components/KpiCard.jsx";
import PipelineFlow from "../components/PipelineFlow.jsx";
import { statusCards, kpiCards } from "../data/metrics.js";

export default function MissionOverview() {
  return (
    <PageContainer
      eyebrow="CloudFlow-X · Mission Overview"
      title="CloudFlow-X"
      description="Uncertainty-guided satellite frame interpolation · PS-12 · Designed for INSAT/geostationary satellite enhancement; currently validated using a real GOES ABI CMI NetCDF triplet."
    >
      {/* Mission badges */}
      <div className="flex flex-wrap gap-2">
        {["Real GOES ABI Validation", "512×512 CMI Crop", "AI Temporal Interpolation", "3-Method Comparison"].map((b) => (
          <span key={b} className="chip-info rounded px-2.5 py-1 text-[0.66rem] font-medium tracking-wide">{b}</span>
        ))}
      </div>

      <section>
        <p className="label-eyebrow mb-3 text-ink-400">Pipeline Status</p>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {statusCards.map((card) => <StatusCard key={card.id} {...card} />)}
        </div>
      </section>

      <section>
        <p className="label-eyebrow mb-3 text-ink-400">Key Indicators</p>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
          {kpiCards.map((kpi) => <KpiCard key={kpi.id} {...kpi} />)}
        </div>
      </section>

      <section>
        <PipelineFlow />
      </section>

      <section className="surface-card px-5 py-4 shadow-card">
        <p className="label-eyebrow mb-2 text-ink-400">Mission Note</p>
        <p className="text-[0.85rem] leading-relaxed text-ink-500">
          CloudFlow-X compares three interpolation strategies — Linear, Optical Flow, and RIFE deep learning
          — on a real 512×512 GOES ABI CMI NetCDF validation crop. Each generated frame is paired with a
          per-pixel reliability score and an adaptive region-of-interest flag, enabling analysts to focus
          review where the model is least confident. Final validation confirms Optical Flow as the top
          performer (PSNR 32.032 dB), with RIFE as a strong second (PSNR 31.931 dB). Scientific export
          products are available in NetCDF, HDF5, CSV, and JSON formats.
        </p>
      </section>
    </PageContainer>
  );
}
