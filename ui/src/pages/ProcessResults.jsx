import React, { useState } from "react";
import PageContainer from "../components/PageContainer.jsx";
import {
  PlayCircle, Loader2, CheckCircle2, AlertCircle,
  Download, ImageIcon, BarChart2, Layers
} from "lucide-react";

const BASE = "http://127.0.0.1:8000";

/* ── helpers ── */
function imgSrc(url) {
  return `${BASE}${url}`;
}

function fmt(v, digits = 6) {
  return typeof v === "number" ? v.toFixed(digits) : "—";
}

/* ── sub-components ── */
function ResultImage({ label, url, badge }) {
  const [err, setErr] = useState(false);
  return (
    <div className="surface-card overflow-hidden shadow-card flex flex-col">
      <div className="bg-paper border-b border-line px-3 py-2 flex items-center justify-between">
        <span className="text-[0.75rem] font-semibold text-ink-700">{label}</span>
        {badge && (
          <span className={`rounded px-1.5 py-0.5 text-[0.58rem] font-semibold ${badge === "BEST" ? "chip-success" : badge === "BASELINE" ? "chip-neutral" : "chip-accent2"}`}>
            {badge}
          </span>
        )}
      </div>
      <div className="flex-1 bg-paper flex items-center justify-center" style={{ minHeight: 160 }}>
        {err ? (
          <div className="flex flex-col items-center gap-1 text-ink-400 p-4">
            <ImageIcon className="h-6 w-6" />
            <span className="text-[0.7rem]">Image unavailable</span>
          </div>
        ) : (
          <img
            src={url}
            alt={label}
            className="w-full h-full object-contain"
            style={{ maxHeight: 220 }}
            onError={() => setErr(true)}
          />
        )}
      </div>
    </div>
  );
}

function MetricsTable({ metrics, bestMethod }) {
  const methodLabels = {
    linear_interpolation: { name: "Linear Interpolation", badge: "BASELINE" },
    optical_flow_interpolation: { name: "Optical Flow", badge: "BEST" },
    rife_deep_interpolation: { name: "RIFE Deep Learning", badge: "2ND" },
  };

  const rows = Object.entries(metrics).map(([key, vals]) => ({
    key,
    ...methodLabels[key],
    ...vals,
    isBest: key === bestMethod,
  }));

  // sort: best first, then rife, then linear
  const order = ["optical_flow_interpolation", "rife_deep_interpolation", "linear_interpolation"];
  rows.sort((a, b) => order.indexOf(a.key) - order.indexOf(b.key));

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
          {rows.map((r) => (
            <tr key={r.key} className={`border-t border-line2 ${r.isBest ? "bg-success-50" : ""}`}>
              <td className="px-4 py-2.5 text-[0.8rem] font-medium text-ink-900">
                {r.name}
              </td>
              <td className="px-4 py-2.5 data-mono text-[0.76rem] text-ink-700">{fmt(r.mse)}</td>
              <td className="px-4 py-2.5 data-mono text-[0.76rem] text-ink-700">{fmt(r.rmse)}</td>
              <td className="px-4 py-2.5 data-mono text-[0.76rem] text-ink-700">{fmt(r.mae)}</td>
              <td className={`px-4 py-2.5 data-mono text-[0.76rem] font-semibold ${r.isBest ? "text-success-600" : "text-ink-700"}`}>
                {fmt(r.psnr_db, 3)}
              </td>
              <td className="px-4 py-2.5">
                <span className={`rounded px-2 py-0.5 text-[0.6rem] font-semibold ${
                  r.badge === "BEST" ? "chip-success" :
                  r.badge === "2ND" ? "chip-accent2" :
                  "chip-neutral"
                }`}>
                  {r.badge}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function DownloadCard({ label, url, ext }) {
  const extColors = {
    nc: "chip-info",
    h5: "chip-accent2",
    csv: "chip-success",
    json: "chip-warning",
  };
  return (
    <a
      href={`${BASE}${url}`}
      download
      className="surface-card flex items-center gap-3 px-4 py-3 shadow-card hover:bg-paper transition-colors no-underline"
    >
      <Download className="h-4 w-4 flex-none text-ink-400" />
      <div className="flex-1 min-w-0">
        <p className="text-[0.8rem] font-semibold text-ink-900 truncate">{label}</p>
        <p className="data-mono text-[0.68rem] text-ink-500 truncate">{url.split("/").pop()}</p>
      </div>
      <span className={`rounded px-1.5 py-0.5 text-[0.6rem] font-semibold uppercase ${extColors[ext] ?? "chip-neutral"}`}>
        {ext}
      </span>
    </a>
  );
}

/* ── main page ── */
export default function ProcessResults() {
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [statusMsg, setStatusMsg] = useState(null);

  const handleProcess = async () => {
    setProcessing(true);
    setResult(null);
    setError(null);
    setStatusMsg(null);

    try {
      const res = await fetch(`${BASE}/api/process-uploaded-triplet`, { method: "POST" });
      const data = await res.json();

      if (res.status === 409) {
        setError("Processing is already running. Please wait.");
        return;
      }
      if (!res.ok || data.status !== "success") {
        setError(data.detail ?? data.message ?? "Processing failed. Check backend logs.");
        return;
      }
      setResult(data);
      setStatusMsg("Processing complete — results loaded below.");
    } catch {
      setError("Cannot reach backend at http://127.0.0.1:8000. Ensure FastAPI server is running.");
    } finally {
      setProcessing(false);
    }
  };

  const urls = result?.dashboard_urls ?? {};
  const metrics = result?.metrics ?? null;
  const uncertainty = result?.uncertainty_summary ?? null;
  const bestMethod = result?.best_method ?? "";

  return (
    <PageContainer
      eyebrow="CloudFlow-X · Processing Pipeline"
      title="Run Processing & View Results"
      description="Trigger the interpolation pipeline on the uploaded triplet, then inspect outputs, metrics, and download scientific data products."
    >
      {/* ── Run Processing button ── */}
      <section className="surface-card px-5 py-5 shadow-card">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex-1 min-w-0">
            <p className="text-[0.85rem] font-semibold text-ink-900 mb-0.5">Run Interpolation Pipeline</p>
            <p className="text-[0.76rem] text-ink-500">
              Calls <span className="data-mono">POST /api/process-uploaded-triplet</span> on the latest uploaded triplet.
              Ensure files are uploaded first via <span className="font-medium">Upload Triplet</span>.
            </p>
          </div>
          <button
            onClick={handleProcess}
            disabled={processing}
            className="flex items-center gap-2 rounded-lg bg-brand-700 px-6 py-2.5 text-[0.84rem] font-semibold text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed hover:bg-brand-800"
            style={{ backgroundColor: processing ? undefined : "#2c4768" }}
          >
            {processing
              ? <><Loader2 className="h-4 w-4 animate-spin" /> Processing…</>
              : <><PlayCircle className="h-4 w-4" /> Run Processing</>
            }
          </button>
        </div>

        {/* Loading indicator */}
        {processing && (
          <div className="mt-4 flex items-center gap-3 rounded-md border border-brand-100 bg-blue-50 px-4 py-3">
            <Loader2 className="h-4 w-4 animate-spin text-brand-600" />
            <p className="text-[0.8rem] text-brand-700">
              Running interpolation pipeline — this may take 30–120 seconds…
            </p>
          </div>
        )}
      </section>

      {/* ── Success banner ── */}
      {statusMsg && !error && (
        <div className="surface-card flex items-center gap-3 px-5 py-3.5 border-success-100 bg-success-50">
          <CheckCircle2 className="h-4 w-4 text-success-500 flex-none" />
          <p className="text-[0.82rem] font-semibold text-success-600">{statusMsg}</p>
          {result?.best_method && (
            <span className="ml-auto chip-success rounded px-2 py-0.5 text-[0.6rem] font-semibold">
              BEST: {result.best_method.replace(/_/g, " ").toUpperCase()}
            </span>
          )}
        </div>
      )}

      {/* ── Error banner ── */}
      {error && (
        <div className="surface-card flex items-start gap-3 px-5 py-4 border-danger-100 bg-red-50">
          <AlertCircle className="h-4.5 w-4.5 mt-0.5 flex-none text-red-500" />
          <div>
            <p className="text-[0.83rem] font-semibold mb-0.5 text-red-600">Processing Failed</p>
            <p className="text-[0.78rem] text-ink-500">{error}</p>
          </div>
        </div>
      )}

      {/* ── Results ── */}
      {result && (
        <>
          {/* Top row: inputs + ground truth */}
          <section>
            <p className="label-eyebrow mb-3 text-ink-400 flex items-center gap-2">
              <ImageIcon className="h-3.5 w-3.5" /> Input Frames &amp; Ground Truth
            </p>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <ResultImage label="Input t0 (Earlier Frame)" url={urls.input_t0} />
              <ResultImage label="Ground Truth tmid (Reference)" url={urls.ground_truth_tmid} badge="GT" />
              <ResultImage label="Input t1 (Later Frame)" url={urls.input_t1} />
            </div>
          </section>

          {/* Second row: interpolated outputs */}
          <section>
            <p className="label-eyebrow mb-3 text-ink-400 flex items-center gap-2">
              <Layers className="h-3.5 w-3.5" /> Interpolated Outputs
            </p>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <ResultImage label="Linear Interpolation" url={urls.linear_output} badge="BASELINE" />
              <ResultImage label="Optical Flow Interpolation" url={urls.optical_flow_output} badge="BEST" />
              <ResultImage label="RIFE Deep Interpolation" url={urls.rife_output} badge="2ND" />
            </div>
          </section>

          {/* Error heatmaps */}
          <section>
            <p className="label-eyebrow mb-3 text-ink-400">Error Heatmaps</p>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <ResultImage
                label="Linear Error Heatmap"
                url="/results/uploaded_triplet_latest/linear_error_heatmap.png"
                badge="BASELINE"
              />
              <ResultImage
                label="Optical Flow Error Heatmap"
                url="/results/uploaded_triplet_latest/optical_flow_error_heatmap.png"
                badge="BEST"
              />
              <ResultImage
                label="RIFE Error Heatmap"
                url="/results/uploaded_triplet_latest/rife_error_heatmap.png"
                badge="2ND"
              />
            </div>
          </section>

          {/* Reliability/heatmap section */}
          <section>
            <p className="label-eyebrow mb-3 text-ink-400">Reliability &amp; Uncertainty Maps</p>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <ResultImage label="Uncertainty Heatmap" url={urls.uncertainty_heatmap} />
              <ResultImage label="Confidence Map" url={urls.confidence_map} />
              <ResultImage label="Adaptive ROI Mask" url={urls.adaptive_roi_mask} />
            </div>

            {/* Uncertainty summary */}
            {uncertainty && (
              <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
                {[
                  { label: "Mean Uncertainty", value: uncertainty.mean_uncertainty?.toFixed(4) },
                  { label: "Mean Confidence", value: uncertainty.mean_confidence?.toFixed(4) },
                  { label: "ROI Area %", value: uncertainty.roi_area_percentage?.toFixed(4) },
                ].map(({ label, value }) => (
                  <div key={label} className="rounded-md border border-line2 bg-paper px-4 py-3">
                    <p className="data-mono text-[0.68rem] text-ink-400 mb-0.5">{label}</p>
                    <p className="data-mono text-[1.05rem] font-semibold text-ink-900">{value ?? "—"}</p>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Metrics table */}
          {metrics && (
            <section>
              <p className="label-eyebrow mb-3 text-ink-400 flex items-center gap-2">
                <BarChart2 className="h-3.5 w-3.5" /> Method Comparison — Metrics
              </p>
              <MetricsTable metrics={metrics} bestMethod={bestMethod} />
            </section>
          )}

          {/* Downloads */}
          <section>
            <p className="label-eyebrow mb-3 text-ink-400 flex items-center gap-2">
              <Download className="h-3.5 w-3.5" /> Export / Download Data Products
            </p>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {urls.netcdf && <DownloadCard label="NetCDF Validation" url={urls.netcdf} ext="nc" />}
              {urls.hdf5 && <DownloadCard label="HDF5 Validation" url={urls.hdf5} ext="h5" />}
              {urls.csv && <DownloadCard label="CSV Metrics" url={urls.csv} ext="csv" />}
              {urls.json && <DownloadCard label="JSON Summary" url={urls.json} ext="json" />}
            </div>
          </section>
        </>
      )}

      {/* Placeholder when not yet processed */}
      {!result && !processing && !error && (
        <div className="surface-card flex flex-col items-center justify-center gap-3 px-6 py-12 text-center border-dashed">
          <PlayCircle className="h-10 w-10 text-ink-300" />
          <p className="text-[0.9rem] font-semibold text-ink-500">No results yet</p>
          <p className="text-[0.78rem] text-ink-400 max-w-sm">
            Upload a satellite triplet first, then click <span className="font-semibold text-ink-600">Run Processing</span> above to generate interpolated outputs and metrics.
          </p>
        </div>
      )}
    </PageContainer>
  );
}
