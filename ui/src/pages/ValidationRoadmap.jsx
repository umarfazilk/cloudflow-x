import React from "react";
import PageContainer from "../components/PageContainer.jsx";
import { completedMilestones, upcomingMilestones } from "../data/roadmap.js";
import { CheckCircle2, Clock } from "lucide-react";

export default function ValidationRoadmap() {
  return (
    <PageContainer
      eyebrow="Validation Roadmap · Mission Planning"
      title="Validation Roadmap"
      description="CloudFlow-X milestone progression from initial scaffolding through real satellite validation and submission."
    >
      <section>
        <div className="flex items-center gap-2 mb-3">
          <p className="label-eyebrow text-ink-400">Completed Milestones</p>
          <span className="chip-success rounded px-2 py-0.5 text-[0.6rem] font-semibold tracking-wide">{completedMilestones.length} Done</span>
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {completedMilestones.map((m) => (
            <div key={m.id} className="surface-card flex gap-3 px-4 py-3 shadow-card">
              <CheckCircle2 className="h-4 w-4 flex-none mt-0.5 text-success-500" strokeWidth={1.75} />
              <div>
                <p className="text-[0.8rem] font-semibold text-ink-900">
                  <span className="data-mono text-[0.68rem] mr-1.5 text-success-600">{m.id}</span>
                  {m.title}
                </p>
                <p className="text-[0.72rem] mt-0.5 text-ink-500">{m.detail}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section>
        <div className="flex items-center gap-2 mb-3">
          <p className="label-eyebrow text-ink-400">Upcoming</p>
          <span className="chip-warning rounded px-2 py-0.5 text-[0.6rem] font-semibold tracking-wide">{upcomingMilestones.length} Planned</span>
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {upcomingMilestones.map((m) => (
            <div key={m.id} className="surface-card flex gap-3 px-4 py-3 shadow-card">
              <Clock className="h-4 w-4 flex-none mt-0.5 text-warning-500" strokeWidth={1.75} />
              <div>
                <p className="text-[0.8rem] font-semibold text-ink-900">
                  <span className="data-mono text-[0.68rem] mr-1.5 text-warning-600">{m.id}</span>
                  {m.title}
                </p>
                <p className="text-[0.72rem] mt-0.5 text-ink-500">{m.detail}</p>
              </div>
            </div>
          ))}
        </div>
      </section>
    </PageContainer>
  );
}
