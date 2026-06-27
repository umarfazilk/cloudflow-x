import React from "react";
import PageContainer from "../components/PageContainer.jsx";
import { FileBox, FileJson, FileSpreadsheet, Download, Package } from "lucide-react";
import { useProcessing } from "../context/ProcessingContext.jsx";

const BASE = "http://127.0.0.1:8000";

const FORMAT_ICON = { nc: FileBox, h5: FileBox, csv: FileSpreadsheet, json: FileJson };
const FORMAT_META = {
  nc:   { label: "NetCDF", chipClass: "chip-info",    bg: "bg-brand-50",   border: "border-brand-100",   text: "text-brand-600"   },
  h5:   { label: "HDF5",   chipClass: "chip-accent2", bg: "bg-accent2-50", border: "border-accent2-100", text: "text-accent2-600" },
  csv:  { label: "CSV",    chipClass: "chip-success",  bg: "bg-success-50", border: "border-success-100", text: "text-success-600" },
  json: { label: "JSON",   chipClass: "chip-warning",  bg: "bg-warning-50", border: "border-warning-100", text: "text-warning-600" },
};

const EXPORT_CONFIG = [
  { key: "netcdf", ext: "nc",   title: "NetCDF Validation",  desc: "Satellite science standard. Preserves georeferencing, CF conventions, units, and CMI metadata." },
  { key: "hdf5",   ext: "h5",   title: "HDF5 Validation",    desc: "Hierarchical scientific array format. All interpolation outputs and uncertainty maps in one file." },
  { key: "csv",    ext: "csv",  title: "CSV Metrics",         desc: "Flat metric table for quick method comparison and downstream statistical analysis." },
  { key: "json",   ext: "json", title: "JSON Summary",        desc: "Run summary with PSNR/RMSE/MAE per method. Machine-readable for CI and reporting pipelines." },
];

function ExportCard({ title, desc, url, ext }) {
  const meta = FORMAT_META[ext] ?? FORMAT_META.json;
  const Icon = FORMAT_ICON[ext] ?? FileBox;
  return (
    <div className="surface-card flex flex-col gap-3 px-4 py-4 shadow-card">
      <div className="flex items-start justify-between">
        <div className={`flex h-9 w-9 items-center justify-center rounded-lg border ${meta.bg} ${meta.border}`}>
          <Icon className={`h-4 w-4 ${meta.text}`} strokeWidth={1.75} />
        </div>
        <span className={`rounded px-2 py-0.5 text-[0.58rem] font-semibold tracking-wide border ${meta.bg} ${meta.border} ${meta.text}`}>
          {meta.label}
        </span>
      </div>
      <div>
        <p className="text-[0.83rem] font-semibold text-ink-900">{title}</p>
        <p className="data-mono mt-0.5 text-[0.68rem] text-ink-500">{url.split("/").pop()}</p>
        <p className="mt-1 text-[0.7rem] text-ink-400 leading-relaxed">{desc}</p>
      </div>
      <a
        href={`${BASE}${url}`}
        download
        className={`flex items-center gap-1.5 self-start rounded-md border px-3 py-1.5 text-[0.72rem] font-medium no-underline ${meta.bg} ${meta.border} ${meta.text}`}
      >
        <Download className="h-3 w-3" />
        Download
      </a>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="surface-card flex flex-col items-center justify-center gap-3 px-6 py-16 text-center border-dashed">
      <Package className="h-10 w-10 text-ink-300" />
      <p className="text-[0.9rem] font-semibold text-ink-500">No export products yet</p>
      <p className="text-[0.78rem] text-ink-400 max-w-sm">
        Upload and process a satellite triplet on the{" "}
        <a href="/upload" className="font-semibold text-brand-600 hover:underline">Upload Triplet</a>{" "}
        page to generate downloadable scientific data products.
      </p>
    </div>
  );
}

export default function ScientificOutputs() {
  const { processingResult } = useProcessing();
  const urls = processingResult?.dashboard_urls ?? null;

  return (
    <PageContainer
      eyebrow="Scientific Outputs · Export Products"
      title="Pipeline Artifacts"
      description="Final scientific export products from the CloudFlow-X processing run."
    >
      {!urls ? (
        <EmptyState />
      ) : (
        <>
          <section>
            <div className="flex items-center gap-2 mb-3">
              <p className="label-eyebrow text-ink-400">Final Scientific Exports</p>
              <span className="chip-success rounded px-2 py-0.5 text-[0.6rem] font-semibold tracking-wide">Export Ready</span>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {EXPORT_CONFIG.map((cfg) => (
                urls[cfg.key] ? (
                  <ExportCard
                    key={cfg.key}
                    title={cfg.title}
                    desc={cfg.desc}
                    url={urls[cfg.key]}
                    ext={cfg.ext}
                  />
                ) : null
              ))}
            </div>
          </section>

          <section className="surface-card px-5 py-4 shadow-card">
            <p className="label-eyebrow mb-2 text-ink-400">Format Notes</p>
            <ul className="flex flex-col gap-2 text-[0.78rem] leading-relaxed text-ink-500">
              <li><span className="font-medium text-ink-900">NetCDF (.nc)</span> — Satellite science standard; preserves georeferencing, CF conventions, units, and CMI metadata.</li>
              <li><span className="font-medium text-ink-900">HDF5 (.h5)</span> — Hierarchical scientific array format; all interpolation outputs and uncertainty maps in one file.</li>
              <li><span className="font-medium text-ink-900">CSV (.csv)</span> — Flat metric table for quick method comparison and downstream statistical analysis.</li>
              <li><span className="font-medium text-ink-900">JSON (.json)</span> — Run summary with PSNR/RMSE/MAE per method; machine-readable for CI and reporting pipelines.</li>
            </ul>
          </section>
        </>
      )}
    </PageContainer>
  );
}
