import React from "react";
import PageContainer from "../components/PageContainer.jsx";
import {
  FileBox,
  FileJson,
  FileSpreadsheet,
  Download,
  Package,
} from "lucide-react";
import { useProcessing } from "../context/ProcessingContext.jsx";

const BASE = "http://127.0.0.1:8000";

const FORMAT_ICON = {
  nc: FileBox,
  h5: FileBox,
  csv: FileSpreadsheet,
  json: FileJson,
};

const FORMAT_META = {
  nc: {
    label: "NetCDF",
    bg: "bg-brand-50",
    border: "border-brand-100",
    text: "text-brand-600",
  },
  h5: {
    label: "HDF5",
    bg: "bg-accent2-50",
    border: "border-accent2-100",
    text: "text-accent2-600",
  },
  csv: {
    label: "CSV",
    bg: "bg-success-50",
    border: "border-success-100",
    text: "text-success-600",
  },
  json: {
    label: "JSON",
    bg: "bg-warning-50",
    border: "border-warning-100",
    text: "text-warning-600",
  },
};

const VALIDATION_EXPORTS = [
  {
    key: "csv",
    ext: "csv",
    title: "512 Metrics",
    filename: "512_metrics.csv",
    desc: "Metric comparison for Linear, Optical Flow, and RIFE.",
  },
  {
    key: "json",
    ext: "json",
    title: "512 Summary",
    filename: "512_summary.json",
    desc: "Machine-readable run summary and dashboard paths.",
  },
  {
    key: "netcdf",
    ext: "nc",
    title: "512 NetCDF Export",
    filename: "512_export.nc",
    desc: "Scientific NetCDF export with inputs, outputs, errors, and reliability maps.",
  },
  {
    key: "hdf5",
    ext: "h5",
    title: "512 HDF5 Export",
    filename: "512_export.h5",
    desc: "Hierarchical export for array inspection and downstream processing.",
  },
];

const FULLFRAME_EXPORTS = [
  {
    key: "metrics_csv",
    ext: "csv",
    title: "FF Metrics",
    filename: "ff_metrics.csv",
    desc: "Operational full-frame Linear vs Optical Flow metrics.",
  },
  {
    key: "summary_json",
    ext: "json",
    title: "FF Summary",
    filename: "ff_summary.json",
    desc: "Full-frame processing summary, timing, tiles, confidence, and output paths.",
  },
  {
    key: "netcdf",
    ext: "nc",
    title: "Full-Frame NetCDF",
    filename: "ff.nc",
    desc: "Full 5424 x 5424 scientific NetCDF export.",
  },
  {
    key: "hdf5",
    ext: "h5",
    title: "Full-Frame HDF5",
    filename: "ff.h5",
    desc: "Full-frame array export for operational validation.",
  },
];




function getDownloadUrl(url) {
  if (!url) return "#";

  const parts = url.split("/").filter(Boolean);
  const filename = parts[parts.length - 1];
  const folder = parts[parts.length - 2];

  return `${BASE}/download/${folder}/${filename}`;
}

function fileNameFromUrl(url, fallback) {
  if (!url) return fallback;
  return url.split("/").pop() || fallback;
}

function ExportCard({ title, desc, url, ext, filename }) {
  const meta = FORMAT_META[ext] ?? FORMAT_META.json;
  const Icon = FORMAT_ICON[ext] ?? FileBox;

  if (!url) return null;

  return (
    <div className="surface-card flex h-full flex-col gap-3 px-4 py-4 shadow-card">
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
        <p className="data-mono mt-0.5 text-[0.68rem] text-ink-500">
          {fileNameFromUrl(url, filename)}
        </p>
        <p className="mt-1 text-[0.7rem] text-ink-400 leading-relaxed">{desc}</p>
      </div>

      <a
        href={getDownloadUrl(url)}
        download
        className={`mt-auto flex items-center gap-1.5 self-start rounded-md border px-3 py-1.5 text-[0.72rem] font-medium no-underline ${meta.bg} ${meta.border} ${meta.text}`}
      >
        <Download className="h-3 w-3" />
        Download
      </a>
    </div>
  );
}


function OutputSection({ eyebrow, title, desc, urls, exportConfig }) {
  const exportItems = exportConfig.filter((item) => urls?.[item.key]);

  if (!urls || !exportItems.length) {
    return null;
  }

  return (
    <section className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label-eyebrow text-ink-400">{eyebrow}</p>
          <h2 className="mt-1 text-[1rem] font-semibold text-ink-900">{title}</h2>
          <p className="mt-1 max-w-2xl text-[0.78rem] leading-relaxed text-ink-500">
            {desc}
          </p>
        </div>

        <span className="chip-success rounded px-2 py-0.5 text-[0.6rem] font-semibold tracking-wide">
          Export Ready
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {exportItems.map((item) => (
          <ExportCard
            key={item.key}
            title={item.title}
            desc={item.desc}
            url={urls[item.key]}
            ext={item.ext}
            filename={item.filename}
          />
        ))}
      </div>
    </section>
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

function getFullFrameUrls(result) {
  const rawUrls =
    result?.full_frame_dashboard_urls ??
    result?.fullframe_dashboard_urls ??
    result?.full_frame_urls ??
    result?.fullframe_urls ??
    result?.full_frame?.dashboard_urls ??
    result?.fullframe?.dashboard_urls ??
    result?.full_frame_result?.dashboard_urls ??
    result?.fullFrameResult?.dashboard_urls ??
    result?.full_frame_tiled?.dashboard_urls ??
    null;

  if (!rawUrls) return null;

  return {
    ...rawUrls,
    metrics_csv: "/results/full_frame_tiled_latest/ff_metrics.csv",
    summary_json: "/results/full_frame_tiled_latest/ff_summary.json",
    netcdf: "/results/full_frame_tiled_latest/ff.nc",
    hdf5: "/results/full_frame_tiled_latest/ff.h5",
  };
}

export default function ScientificOutputs() {
  const { processingResult } = useProcessing();

  const validationUrls = processingResult?.dashboard_urls ?? null;
  const fullFrameUrls = getFullFrameUrls(processingResult);

  const hasAnyOutput = validationUrls || fullFrameUrls;

  return (
    <PageContainer
      eyebrow="Scientific Outputs - Export Products"
      title="Pipeline Artifacts"
      description="Download clean scientific products generated by the CloudFlow-X processing run."
    >
      {!hasAnyOutput ? (
        <EmptyState />
      ) : (
        <>
          <OutputSection
            eyebrow="512 x 512 Validation Products"
            title="Uploaded Triplet Benchmark Outputs"
            desc="Compact validation outputs comparing Linear interpolation, Optical Flow interpolation, and RIFE against the actual tmid reference frame."
            urls={validationUrls}
            exportConfig={VALIDATION_EXPORTS}
          />

          <OutputSection
            eyebrow="5424 x 5424 Full-Frame Products"
            title="Operational Full-Frame Outputs"
            desc="Full-frame tiled processing outputs for operational satellite interpolation using Linear and Optical Flow methods."
            urls={fullFrameUrls}
            exportConfig={FULLFRAME_EXPORTS}
          />

          <section className="surface-card px-5 py-4 shadow-card">
            <p className="label-eyebrow mb-2 text-ink-400">Format Notes</p>
            <ul className="flex flex-col gap-2 text-[0.78rem] leading-relaxed text-ink-500">
              <li>
                <span className="font-medium text-ink-900">CSV</span> - small metric table for quick method comparison.
              </li>
              <li>
                <span className="font-medium text-ink-900">JSON</span> - machine-readable processing summary and dashboard paths.
              </li>
              <li>
                <span className="font-medium text-ink-900">NetCDF</span> - satellite science export format for gridded data.
              </li>
              <li>
                <span className="font-medium text-ink-900">HDF5</span> - hierarchical array export for inspection and future model pipelines.
              </li>
            </ul>
          </section>
        </>
      )}
    </PageContainer>
  );
}
