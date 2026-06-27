import React from "react";
import { ChevronRight } from "lucide-react";
import { pipelineStages } from "../data/metrics.js";

export default function PipelineFlow() {
  return (
    <div className="surface-card p-5 shadow-card">
      <p className="label-eyebrow mb-4 text-ink-400">Processing Pipeline</p>
      <div className="flex flex-wrap items-center gap-1.5">
        {pipelineStages.map((stage, i) => (
          <React.Fragment key={stage}>
            <div className={`flex items-center gap-2 rounded-md px-3 py-2 border ${i < 6 ? "bg-brand-50 border-brand-100" : "bg-paper border-line2"}`}>
              <span className={`data-mono text-[0.6rem] font-medium ${i < 6 ? "text-brand-600" : "text-ink-400"}`}>
                {String(i + 1).padStart(2, "0")}
              </span>
              <span className={`text-[0.76rem] font-medium ${i < 6 ? "text-ink-900" : "text-ink-400"}`}>{stage}</span>
            </div>
            {i < pipelineStages.length - 1 && (
              <ChevronRight className="h-3.5 w-3.5 flex-none text-ink-400" />
            )}
          </React.Fragment>
        ))}
      </div>
    </div>
  );
}
