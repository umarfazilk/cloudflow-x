import React, { useMemo, useState } from "react";
import PageContainer from "../components/PageContainer.jsx";
import { BarChart2 } from "lucide-react";
import { useProcessing } from "../context/ProcessingContext.jsx";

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
  {
    key: "linear_interpolation",
    name: "Linear Interpolation",
    short: "Linear",
    badge: "BASELINE",
    badgeClass: "chip-neutral",
    barColor: "#3a5a85",
  },
  {
    key: "optical_flow_interpolation",
    name: "Optical Flow Interpolation",
    short: "Optical Flow",
    badge: "BEST",
    badgeClass: "chip-success",
    barColor: "#2f7549",
  },
  {
    key: "rife_deep_interpolation",
    name: "RIFE Deep Interpolation",
    short: "RIFE",
    badge: "DEEP MODEL",
    badgeClass: "chip-accent2",
    barColor: "#574a92",
  },
];

const PARAM_OPTIONS = [
  {
    key: "mse",
    label: "MSE",
    fullLabel: "Mean Squared Error",
    direction: "lower",
    digits: 6,
  },
  {
    key: "rmse",
    label: "RMSE",
    fullLabel: "Root Mean Squared Error",
    direction: "lower",
    digits: 6,
  },
  {
    key: "mae",
    label: "MAE",
    fullLabel: "Mean Absolute Error",
    direction: "lower",
    digits: 6,
  },
  {
    key: "psnr_db",
    label: "PSNR",
    fullLabel: "Peak Signal-to-Noise Ratio",
    direction: "higher",
    digits: 3,
    suffix: " dB",
  },
];

function methodTitle(key) {
  return key
    .replace(/_/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

function formatNumber(value, digits = 6, suffix = "") {
  const num = Number(value);
  if (!Number.isFinite(num)) return "-";
  return `${num.toFixed(digits)}${suffix}`;
}

function MetricsTable({ metrics, bestMethod }) {
  return (
    <div className="surface-card overflow-hidden shadow-card">
      <div className="border-b border-line bg-paper px-5 py-3">
        <p className="label-eyebrow text-ink-400">Metrics Table - All Methods</p>
        <p className="mt-1 text-[0.76rem] text-ink-500">
          All methods are compared against the actual tmid ground-truth frame.
        </p>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[760px] border-collapse text-left">
          <thead>
            <tr className="bg-paper border-b border-line">
              {["Method", "MSE", "RMSE", "MAE", "PSNR (dB)", "Status"].map((h) => (
                <th
                  key={h}
                  className="px-4 py-3 text-[0.68rem] font-semibold uppercase tracking-wide text-ink-500"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {METHOD_META.map((m) => {
              const vals = metrics[m.key] ?? {};
              const isBest = m.key === bestMethod;

              return (
                <tr
                  key={m.key}
                  className={`border-t border-line2 ${isBest ? "bg-success-50" : "bg-surface"}`}
                >
                  <td className="px-4 py-2.5">
                    <div className="flex items-center gap-2">
                      <span className="text-[0.8rem] font-medium text-ink-900">{m.name}</span>
                      <span className={`rounded px-1.5 py-0.5 text-[0.58rem] font-semibold ${m.badgeClass}`}>
                        {m.badge}
                      </span>
                    </div>
                  </td>

                  <td className="px-4 py-2.5 data-mono text-[0.76rem] text-ink-700">
                    {formatNumber(vals.mse, 6)}
                  </td>
                  <td className="px-4 py-2.5 data-mono text-[0.76rem] text-ink-700">
                    {formatNumber(vals.rmse, 6)}
                  </td>
                  <td className="px-4 py-2.5 data-mono text-[0.76rem] text-ink-700">
                    {formatNumber(vals.mae, 6)}
                  </td>
                  <td className={`px-4 py-2.5 data-mono text-[0.76rem] font-semibold ${isBest ? "text-success-600" : "text-ink-700"}`}>
                    {formatNumber(vals.psnr_db, 3)}
                  </td>
                  <td className="px-4 py-2.5">
                    <span className={`rounded px-2 py-0.5 text-[0.6rem] font-semibold ${isBest ? "chip-success" : m.badgeClass}`}>
                      {isBest ? "BEST" : m.badge}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function VerticalMetricChart({ metrics }) {
  const [selectedParam, setSelectedParam] = useState("psnr_db");

  const paramMeta =
    PARAM_OPTIONS.find((option) => option.key === selectedParam) ?? PARAM_OPTIONS[3];

  const values = METHOD_META.map((method) => ({
    ...method,
    value: Number(metrics[method.key]?.[selectedParam] ?? 0),
  }));

  const finiteValues = values
    .map((item) => item.value)
    .filter((value) => Number.isFinite(value));

  const rawMax = Math.max(...finiteValues, 0.000001);

  let axisMin = 0;
  let axisMax = rawMax * 1.12;

  if (selectedParam === "psnr_db") {
    axisMax = Math.ceil(axisMax / 5) * 5;
  }

  if (selectedParam !== "psnr_db" && axisMax < 0.001) {
    axisMax = 0.001;
  }

  const axisRange = axisMax - axisMin;

  const yTicks = useMemo(() => {
    return [1, 0.75, 0.5, 0.25, 0].map((ratio) => axisMin + axisRange * ratio);
  }, [axisMin, axisRange]);

  const bestKey = useMemo(() => {
    if (paramMeta.direction === "lower") {
      return values.reduce((best, item) => (item.value < best.value ? item : best), values[0]).key;
    }
    return values.reduce((best, item) => (item.value > best.value ? item : best), values[0]).key;
  }, [values, paramMeta.direction]);

  const valueToHeight = (value) => {
    const normalized = (value - axisMin) / axisRange;
    return Math.max(2, Math.min(100, normalized * 100));
  };

  return (
    <div className="surface-card px-5 py-4 shadow-card">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="label-eyebrow text-ink-400">Metric Bar Chart</p>
          <p className="mt-1 text-[0.76rem] text-ink-500">
            Select a metric to compare Linear, Optical Flow, and RIFE using a vertical X-Y bar graph.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {PARAM_OPTIONS.map((option) => (
            <button
              key={option.key}
              onClick={() => setSelectedParam(option.key)}
              className={`rounded-md border px-3 py-1.5 text-[0.72rem] font-semibold transition-colors ${
                selectedParam === option.key
                  ? "border-brand-300 bg-brand-50 text-brand-700"
                  : "border-line bg-paper text-ink-500 hover:bg-surface"
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-lg border border-line bg-paper px-4 py-4">
        <div className="mb-3 flex items-center justify-between gap-3">
          <div>
            <p className="text-[0.86rem] font-semibold text-ink-900">{paramMeta.fullLabel}</p>
            <p className="text-[0.72rem] text-ink-500">
              {paramMeta.direction === "lower"
                ? "Lower value means closer to actual tmid."
                : "Higher value means better reconstruction quality."}
            </p>
          </div>

          <span className="rounded px-2 py-1 text-[0.62rem] font-semibold chip-info">
            Y-axis: {paramMeta.label}
          </span>
        </div>

        <div className="grid grid-cols-[64px_1fr] gap-3">
          <div className="relative h-72 border-r border-line pr-2">
            {yTicks.map((tick, index) => (
              <div
                key={index}
                className="absolute right-2 flex items-center gap-1"
                style={{ top: `${index * 25}%`, transform: "translateY(-50%)" }}
              >
                <span className="data-mono text-[0.62rem] text-ink-400">
                  {formatNumber(tick, selectedParam === "psnr_db" ? 1 : 5)}
                </span>
              </div>
            ))}
          </div>

          <div>
            <div className="relative h-72 border-b border-line">
              <div className="absolute inset-0 flex flex-col justify-between">
                {[0, 1, 2, 3, 4].map((line) => (
                  <div key={line} className="border-t border-line2" />
                ))}
              </div>

              <div className="relative z-10 flex h-full items-end justify-around gap-6 px-4">
                {values.map((item) => {
                  const heightPct = valueToHeight(item.value);
                  const isBest = item.key === bestKey;

                  return (
                    <div key={item.key} className="flex h-full flex-1 items-end justify-center">
                      <div className="flex h-full w-full max-w-[120px] flex-col justify-end">
                        <span className="mb-2 text-center data-mono text-[0.72rem] font-semibold text-ink-800">
                          {formatNumber(item.value, paramMeta.digits, paramMeta.suffix ?? "")}
                        </span>

                        <div
                          className="mx-auto w-full max-w-[92px] rounded-t-lg transition-all duration-500"
                          style={{
                            height: `${heightPct}%`,
                            backgroundColor: item.barColor,
                            opacity: isBest ? 1 : 0.72,
                          }}
                          title={`${item.name}: ${formatNumber(item.value, paramMeta.digits, paramMeta.suffix ?? "")}`}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="grid grid-cols-3 gap-6 px-4 pt-2">
              {values.map((item) => {
                const isBest = item.key === bestKey;

                return (
                  <div key={item.key} className="text-center">
                    <p className="h-5 text-[0.72rem] font-semibold text-ink-700">{item.short}</p>
                    <div className="mt-1 h-5">
                      {isBest ? (
                        <span className="inline-flex rounded px-1.5 py-0.5 text-[0.55rem] font-semibold chip-success">
                          BEST
                        </span>
                      ) : (
                        <span className="inline-flex opacity-0 rounded px-1.5 py-0.5 text-[0.55rem] font-semibold">
                          BEST
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        <p className="mt-3 text-center text-[0.72rem] text-ink-500">
          X-axis: Interpolation method. Y-axis starts from zero for natural comparison.
        </p>
      </div>
    </div>
  );
}

export default function ScientificEvaluation() {
  const { processingResult } = useProcessing();

  const metrics = processingResult?.metrics ?? null;
  const bestMethod = processingResult?.best_method ?? "";

  return (
    <PageContainer
      eyebrow="Scientific Evaluation - Uploaded Triplet"
      title="Quantitative Evaluation"
      description="Validation metrics from the processed 512 x 512 satellite triplet. All methods are compared against the actual tmid ground truth."
    >
      {!metrics ? (
        <EmptyState />
      ) : (
        <>
          {bestMethod && (
            <div className="surface-card flex flex-wrap items-center gap-4 px-5 py-3.5 border-success-100 bg-success-50">
              <div className="flex items-center gap-2">
                <div className="h-2 w-2 rounded-full bg-success-500" />
                <span className="text-[0.8rem] font-semibold text-success-600">
                  Best Method: {methodTitle(bestMethod)}
                </span>
              </div>

              {metrics[bestMethod] && (
                <>
                  <div className="flex items-center gap-2">
                    <span className="text-[0.7rem] text-ink-500">PSNR:</span>
                    <span className="data-mono text-[0.78rem] font-semibold text-ink-900">
                      {formatNumber(metrics[bestMethod].psnr_db, 3, " dB")}
                    </span>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="text-[0.7rem] text-ink-500">RMSE:</span>
                    <span className="data-mono text-[0.78rem] font-semibold text-ink-900">
                      {formatNumber(metrics[bestMethod].rmse, 6)}
                    </span>
                  </div>
                </>
              )}
            </div>
          )}

          <MetricsTable metrics={metrics} bestMethod={bestMethod} />

          <VerticalMetricChart metrics={metrics} />

          <section className="surface-card px-5 py-4 shadow-card">
            <p className="label-eyebrow mb-2 text-ink-400">Evaluation Notes</p>
            <ul className="flex flex-col gap-1.5 text-[0.8rem] leading-relaxed text-ink-500 list-disc pl-4">
              <li>All methods are evaluated against the actual tmid ground-truth frame.</li>
              <li>Lower MSE, RMSE, and MAE indicate a closer generated frame.</li>
              <li>Higher PSNR indicates better reconstruction quality.</li>
              <li>Optical Flow is currently selected as the best practical method for this satellite triplet.</li>
              <li>RIFE remains part of the 512 x 512 deep-learning benchmark, while full-frame RIFE is kept experimental.</li>
            </ul>
          </section>
        </>
      )}
    </PageContainer>
  );
}
