import React from "react";

export default function PageContainer({ eyebrow, title, description, actions, children }) {
  return (
    <div className="mx-auto w-full max-w-[1180px] px-8 py-9">
      <div className="mb-8 flex flex-wrap items-start justify-between gap-4 border-b border-line pb-6">
        <div>
          {eyebrow && <p className="label-eyebrow mb-2 text-brand-600">{eyebrow}</p>}
          <h1 className="text-[1.5rem] font-semibold tracking-tight text-ink-900">{title}</h1>
          {description && (
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-ink-500">{description}</p>
          )}
        </div>
        {actions && <div className="flex items-center gap-2">{actions}</div>}
      </div>
      <div className="flex flex-col gap-7">{children}</div>
    </div>
  );
}
