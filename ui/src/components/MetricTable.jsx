import React from "react";
import { metricMeta, methods } from "../data/metrics.js";

export default function MetricTable() {
  return (
    <div className="overflow-hidden rounded-card border border-line">
      <table className="w-full border-collapse text-left">
        <thead>
          <tr className="bg-paper border-b border-line">
            <th className="px-4 py-3 text-[0.68rem] font-semibold uppercase tracking-wide text-ink-500">Method</th>
            {metricMeta.map((m) => (
              <th key={m.key} className="px-4 py-3 text-[0.68rem] font-semibold uppercase tracking-wide text-ink-500">
                {m.label}{m.unit ? ` (${m.unit})` : ""}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {methods.map((method) => (
            <tr key={method.id} className={`border-t border-line2 ${method.isBest ? "bg-success-50" : "bg-surface"}`}>
              <td className="px-4 py-2.5 text-[0.8rem] font-medium text-ink-900">
                <div className="flex items-center gap-2">
                  {method.name}
                  {method.isBest && (
                    <span className="chip-success rounded px-1.5 py-0.5 text-[0.58rem] font-semibold tracking-wide">BEST</span>
                  )}
                </div>
              </td>
              {metricMeta.map((m) => (
                <td key={m.key} className={`px-4 py-2.5 data-mono text-[0.78rem] ${method.isBest ? "text-success-600 font-medium" : "text-ink-500"}`}>
                  {method.metrics[m.key]?.toFixed(6)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
