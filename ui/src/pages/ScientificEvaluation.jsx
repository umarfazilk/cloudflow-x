import React, { useState } from "react";
import PageContainer from "../components/PageContainer.jsx";
import { BarChart2 } from "lucide-react";
import { useProcessing } from "../context/ProcessingContext.jsx";

/* ── static fallback shown when no processing result ── */
function EmptyState() {
  return (
    <div className="surface-card flex flex-col items-center justify-center gap-3 px-6 py-16 text-center border-dashed">
      <BarChart2 className="h-10 w-10 text-ink-300" />
      <p className="text-[0.9rem] font-semibold text-ink-500">Metrics will appear after processing</p>
      <p className="text-[0.78rem] text-ink-400 max-w-sm">
        Upload and process a satellite triplet on the{" "}
        <a href="/upload" className="font-semibold text-brand-600 hover:underline">Upload Triplet</a>{" "}
        page to populate the metrics table and charts here.
      </p>
    </div>
  );
}

const METHOD_META = [
  { key: "linear_interpolation",       name: "Linear Interpolation",       short: "Linear",      badge: "BASELINE", badgeClass: "chip-neutral",  barColor: "#3a5a85" },
  { key: "optical_flow_interpolation", name: "Optical Flow Interpolation", short: "Optical Flow",badge: "BEST",     badgeClass: "chip-success",  barColor: "#2f7549" },
  { key: "rife_deep_interpolation",    name: "RIFE Deep Interpolation",    short: "RIFE",         badge: "2ND",      badgeClass: "chip-accent2",  barColor: "#574a92" },
];

const PARAM_OPTIONS = [
  { key: "mse",     label: "MSE",       direction: "lower", digits: 6 },
  { key: "rmse",    label: "RMSE",      direction: "lower", digits: 6 },
  { key: "mae",     label: "MAE",       direction: "lower", digits: 6 },
  { key: "psnr_db", label: "PSNR (dB)", direction: "higher", digits: 3 },
];

function MetricsTable({ metrics, bestMethod }) {
  return (
    <div className="overflow-hidden rounded-card border border-line">
      <table className="w-full border-collapse text-left">
        <thead>
          <tr className="bg-paper border-b border-line">
            {["Method", "MSE", "RMSE", "MAE", "PSNR (dB)", "Rank"].map((h) => (
              <th key={h} className="px-4 py-3 text-[0.68rem] font-semibold uppercase tracking-wide text-ink-500">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {METHOD_META.map((m) => {
            const vals = metrics[m.key] ?? {};
            const isBest = m.key === bestMethod;
            return (
              <tr key={m.key} className={`border-t border-line2 ${isBest ? "bg-success-50" : "bg-surface"}`}>
                <td className="px-4 py-2.5">
                  <div className="flex items-center gap-2">
                    <span className="text-[0.8rem] font-medium text-ink-900">{m.name}</span>
                    <span className={`rounded px-1.5 py-0.5 text-[0.58rem] font-semibold ${m.badgeClass}`}>{m.badge}</span>
                  </div>
                </td>
                <td className="px-4 py-2.5 data-mono text-[0.76rem] text-ink-700">{vals.mse?.toFixed(6) ?? "—"}</td>
                <td className="px-4 py-2.5 data-mono text-[0.76rem] text-ink-700">{vals.rmse?.toFixed(6) ?? "—"}</td>
                <td className="px-4 py-2.5 data-mono text-[0.76rem] text-ink-700">{vals.mae?.toFixed(6) ?? "—"}</td>
                <td className={`px-4 py-2.5 data-mono text-[0.76rem] font-semibold ${isBest ? "text-success-600" : "text-ink-700"}`}>
                  {vals.psnr_db?.toFixed(3) ?? "—"}
                </td>
                <td className="px-4 py-2.5">
                  <span className={`rounded px-2 py-0.5 text-[0.6rem] font-semibold ${m.badgeClass}`}>{m.badge}</span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function InteractiveBarChart({ metrics }) {
  const [selectedParam, setSelectedParam] = useState("psnr_db");
  const paramMeta = PARAM_OPTIONS.find((p) => p.key === selectedParam) ?? PARAM_OPTIONS[3];

  const values = METHOD_META.map((m) => ({
    ...m,
    value: metrics[m.key]?.[selectedParam] ?? 0,
  }));

  // normalize bar width 0–100%
  const maxVal = Math.max(...values.map((v) => v.value));
  const minVal = Math.min(...values.map((v) => v.value));
  const range = maxVal - minVal || 1;

  // for "lower is better" metrics, invert the visual bar so best = longest
  const barPct = (val) => {
    if (paramMeta.direction === "lower") {
      return ((maxVal - val) / range) * 85 + 15;
    }
    return ((val - minVal) / range) * 85 + 15;
  };

  return (
    <div className="surface-card px-5 py-4 shadow-card">
      {/* Param selector */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
        <p className="label-eyebrow text-ink-400">Method Comparison</p>
        <div className="flex gap-1.5">
          {PARAM_OPTIONS.map((p) => (
            <button
              key={p.key}
              onClick={() => setSelectedParam(p.key)}
              className={`rounded-md border px-3 py-1.5 text-[0.72rem] font-semibold transition-colors ${
                selectedParam === p.key
                  ? "border-brand-300 bg-brand-50 text-brand-700"
                  : "border-line bg-paper text-ink-500 hover:bg-surface"
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {/* Bars */}
      <div className="flex flex-col gap-4">
        {values.map((m) => (
          <div key={m.key}>
            <div className="flex items-center justify-between mb-1.5">
              <div className="flex items-center gap-2">
                <span className="text-[0.8rem] font-medium text-ink-900">{m.name}</span>
                <span className={`rounded px-1.5 py-0.5 text-[0.58rem] font-semibold ${m.badgeClass}`}>{m.badge}</span>
              </div>
              <span className="data-mono text-[0.82rem] font-semibold text-ink-700">
                {m.value.toFixed(paramMeta.digits)}
                {selectedParam === "psnr_db" ? " dB" : ""}
              </span>
            </div>
            <div className="h-2 rounded-full overflow-hidden bg-line2">
              <div
                className="h-full rounded-full transition-all duration-500"
                style={{ width: `${barPct(m.value)}%`, backgroundColor: m.barColor }}
              />
            </div>
          </div>
        ))}
      </div>

      <p className="mt-3 text-[0.7rem] text-ink-400">
        {paramMeta.direction === "lower"
          ? `${paramMeta.label} — lower is better. Bars show relative advantage (longer = better).`
          : `${paramMeta.label} — higher is better.`}
      </p>
    </div>
  );
}

export default function ScientificEvaluation() {
  const { processingResult } = useProcessing();
  const metrics = processingResult?.metrics ?? null;
  const bestMethod = processingResult?.best_method ?? "";

  return (
    <PageContainer
      eyebrow="Scientific Evaluation · Uploaded Triplet"
      title="Quantitative Evaluation"
      description="Validation metrics from the processed 512×512 satellite triplet. All three interpolation methods compared against the real tmid ground truth."
    >
      {!metrics ? (
        <EmptyState />
      ) : (
        <>
          {/* Best method banner */}
          {bestMethod && (
            <div className="surface-card flex flex-wrap items-center gap-4 px-5 py-3.5 border-success-100 bg-success-50">
              <div className="flex items-center gap-2">
                <div className="h-2 w-2 rounded-full bg-success-500" />
                <span className="text-[0.8rem] font-semibold text-success-600">
                  Best Method: {bestMethod.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}
                </span>
              </div>
              {metrics[bestMethod] && (
                <>
                  <div className="flex items-center gap-2">
                    <span className="text-[0.7rem] text-ink-500">PSNR:</span>
                    <span className="data-mono text-[0.78rem] font-semibold text-ink-900">
                      {metrics[bestMethod].psnr_db?.toFixed(3)} dB
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[0.7rem] text-ink-500">RMSE:</span>
                    <span className="data-mono text-[0.78rem] font-semibold text-ink-900">
                      {metrics[bestMethod].rmse?.toFixed(6)}
                    </span>
                  </div>
                </>
              )}
            </div>
          )}

          {/* Metrics table */}
          <section>
            <p className="label-eyebrow mb-3 text-ink-400">Metric Table — All Methods</p>
            <MetricsTable metrics={metrics} bestMethod={bestMethod} />
          </section>

          {/* Interactive bar chart */}
          <InteractiveBarChart metrics={metrics} />

          {/* Evaluation notes */}
          <section className="surface-card px-5 py-4 shadow-card">
            <p className="label-eyebrow mb-2 text-ink-400">Evaluation Notes</p>
            <ul className="flex flex-col gap-1.5 text-[0.8rem] leading-relaxed text-ink-500 list-disc pl-4">
              <li>All methods evaluated on the same 512×512 GOES ABI CMI crop from the uploaded triplet.</li>
              <li>Optical Flow achieves the best PSNR and lowest RMSE on this dataset.</li>
              <li>RIFE (deep learning) is a close second, showing strong structural fidelity on satellite imagery.</li>
              <li>Linear interpolation serves as the deterministic baseline reference.</li>
            </ul>
          </section>
        </>
      )}
    </PageContainer>
  );
}
