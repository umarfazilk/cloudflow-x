import React, { useState } from "react";
import PageContainer from "../components/PageContainer.jsx";
import { ImageIcon } from "lucide-react";
import { useProcessing } from "../context/ProcessingContext.jsx";

const BASE = "http://127.0.0.1:8000";

function ResultImage({ label, url, badge, badgeStyle }) {
  const [err, setErr] = useState(false);
  const badgeClass =
    badgeStyle === "best" ? "chip-success" :
    badgeStyle === "second" ? "chip-accent2" :
    badgeStyle === "baseline" ? "chip-neutral" :
    badgeStyle === "gt" ? "chip-info" :
    badgeStyle === "input" ? "chip-warning" : "chip-neutral";

  return (
    <div className="surface-card overflow-hidden shadow-card flex flex-col">
      <div className="bg-paper border-b border-line px-3 py-2 flex items-center justify-between">
        <span className="text-[0.76rem] font-semibold text-ink-700">{label}</span>
        {badge && (
          <span className={`rounded px-1.5 py-0.5 text-[0.58rem] font-semibold ${badgeClass}`}>{badge}</span>
        )}
      </div>
      <div className="flex items-center justify-center bg-paper" style={{ minHeight: 180 }}>
        {err ? (
          <div className="flex flex-col items-center gap-1 text-ink-300 p-4">
            <ImageIcon className="h-6 w-6" />
            <span className="text-[0.7rem]">Image unavailable</span>
          </div>
        ) : (
          <img
            src={`${BASE}${url}`}
            alt={label}
            className="w-full object-contain"
            style={{ maxHeight: 220 }}
            onError={() => setErr(true)}
          />
        )}
      </div>
    </div>
  );
}

function SectionLabel({ children }) {
  return (
    <p className="label-eyebrow mb-3 text-ink-400">{children}</p>
  );
}

function EmptyState() {
  return (
    <div className="surface-card flex flex-col items-center justify-center gap-3 px-6 py-16 text-center border-dashed">
      <ImageIcon className="h-10 w-10 text-ink-300" />
      <p className="text-[0.9rem] font-semibold text-ink-500">No processed triplet yet</p>
      <p className="text-[0.78rem] text-ink-400 max-w-sm">
        Upload and process a satellite triplet on the{" "}
        <a href="/upload" className="font-semibold text-brand-600 hover:underline">Upload Triplet</a>{" "}
        page to view data products here.
      </p>
    </div>
  );
}

export default function DataProducts() {
  const { processingResult } = useProcessing();
  const urls = processingResult?.dashboard_urls ?? null;

  return (
    <PageContainer
      eyebrow="Data Products · Uploaded Triplet"
      title="Satellite Frame Products"
      description="Input frames, ground-truth reference, generated interpolations, error heatmaps, and uncertainty maps from the processed satellite triplet."
    >
      {!urls ? (
        <EmptyState />
      ) : (
        <>
          {/* Row 1: Inputs + Ground Truth */}
          <section>
            <SectionLabel>Input Frames &amp; Ground Truth</SectionLabel>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <ResultImage label="Input Frame t0" url={urls.input_t0} badge="INPUT" badgeStyle="input" />
              <ResultImage label="Ground Truth tmid" url={urls.ground_truth_tmid} badge="REFERENCE" badgeStyle="gt" />
              <ResultImage label="Input Frame t1" url={urls.input_t1} badge="INPUT" badgeStyle="input" />
            </div>
          </section>

          {/* Row 2: Generated outputs */}
          <section>
            <SectionLabel>Generated Interpolated Outputs</SectionLabel>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <ResultImage label="Linear Interpolation" url={urls.linear_output} badge="BASELINE" badgeStyle="baseline" />
              <ResultImage label="Optical Flow Interpolation" url={urls.optical_flow_output} badge="BEST" badgeStyle="best" />
              <ResultImage label="RIFE Deep Interpolation" url={urls.rife_output} badge="2ND" badgeStyle="second" />
            </div>
          </section>

          {/* Error heatmaps */}
          <section>
            <SectionLabel>Error Heatmaps</SectionLabel>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <ResultImage
                label="Linear Error Heatmap"
                url="/results/uploaded_triplet_latest/linear_error_heatmap.png"
                badge="BASELINE"
                badgeStyle="baseline"
              />
              <ResultImage
                label="Optical Flow Error Heatmap"
                url="/results/uploaded_triplet_latest/optical_flow_error_heatmap.png"
                badge="BEST"
                badgeStyle="best"
              />
              <ResultImage
                label="RIFE Error Heatmap"
                url="/results/uploaded_triplet_latest/rife_error_heatmap.png"
                badge="2ND"
                badgeStyle="second"
              />
            </div>
          </section>

          {/* Reliability / Heatmaps */}
          <section>
            <SectionLabel>Reliability &amp; Uncertainty Maps</SectionLabel>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <ResultImage label="Uncertainty Heatmap" url={urls.uncertainty_heatmap} />
              <ResultImage label="Confidence Map" url={urls.confidence_map} />
              <ResultImage label="Adaptive ROI Mask" url={urls.adaptive_roi_mask} />
            </div>

            {/* Uncertainty summary pills */}
            {processingResult?.uncertainty_summary && (
              <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
                {[
                  { label: "Mean Uncertainty", value: processingResult.uncertainty_summary.mean_uncertainty?.toFixed(4) },
                  { label: "Mean Confidence",  value: processingResult.uncertainty_summary.mean_confidence?.toFixed(4) },
                  { label: "ROI Area %",        value: processingResult.uncertainty_summary.roi_area_percentage?.toFixed(4) },
                ].map(({ label, value }) => (
                  <div key={label} className="rounded-md border border-line2 bg-paper px-4 py-3">
                    <p className="data-mono text-[0.68rem] text-ink-400 mb-0.5">{label}</p>
                    <p className="data-mono text-[1rem] font-semibold text-ink-900">{value ?? "—"}</p>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </PageContainer>
  );
}
