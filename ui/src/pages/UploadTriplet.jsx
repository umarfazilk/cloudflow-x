import React, { useState, useRef, useCallback } from "react";
import PageContainer from "../components/PageContainer.jsx";
import { Upload, CheckCircle2, AlertCircle, Loader2, RefreshCw, CloudUpload, PlayCircle, ArrowRight } from "lucide-react";
import { useProcessing } from "../context/ProcessingContext.jsx";
import { useNavigate } from "react-router-dom";

const BASE = "http://127.0.0.1:8000";

const SLOTS = [
  { key: "frame_t0",   label: "Previous Frame",     sub: "t0 — earlier timestamp",  dot: "bg-brand-500" },
  { key: "frame_tmid", label: "Ground-Truth Middle", sub: "tmid — reference frame",  dot: "bg-warning-500" },
  { key: "frame_t1",   label: "Next Frame",          sub: "t1 — later timestamp",    dot: "bg-accent2-500" },
];

function DropZone({ slot, file, onFile }) {
  const [drag, setDrag] = useState(false);
  const inputRef = useRef();

  const handleDrop = useCallback((e) => {
    e.preventDefault(); setDrag(false);
    const f = e.dataTransfer.files[0];
    if (f) onFile(slot.key, f);
  }, [slot.key, onFile]);

  const handleChange = (e) => { if (e.target.files[0]) onFile(slot.key, e.target.files[0]); };

  return (
    <div
      className={`upload-zone flex flex-col items-center justify-center gap-3 p-6 cursor-pointer${drag ? " active" : ""}${file ? " has-file" : ""}`}
      style={{ minHeight: 160 }}
      onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={handleDrop}
      onClick={() => inputRef.current.click()}
    >
      <input ref={inputRef} type="file" accept=".nc,.h5,.hdf5" className="hidden" onChange={handleChange} />
      {file ? (
        <>
          <CheckCircle2 className="h-7 w-7 text-success-500" />
          <div className="text-center">
            <p className="text-[0.82rem] font-semibold text-ink-900">{file.name}</p>
            <p className="data-mono text-[0.68rem] mt-0.5 text-ink-500">
              {(file.size / (1024 * 1024)).toFixed(2)} MB
            </p>
          </div>
        </>
      ) : (
        <>
          <CloudUpload className="h-7 w-7 text-ink-400" />
          <div className="text-center">
            <p className="text-[0.8rem] font-semibold text-ink-700">{slot.label}</p>
            <p className="text-[0.72rem] mt-0.5 text-ink-500">{slot.sub}</p>
            <p className="text-[0.66rem] mt-1 text-ink-400">Drag &amp; drop or click · .nc .h5 .hdf5</p>
          </div>
        </>
      )}
    </div>
  );
}

function FileResult({ f }) {
  const hasCMI = f.variables?.includes("CMI");
  const hasDQF = f.variables?.includes("DQF");
  return (
    <div className="surface-card px-4 py-3 shadow-card">
      <div className="flex items-center justify-between mb-2">
        <p className="data-mono text-[0.78rem] font-semibold text-ink-900">{f.filename}</p>
        {f.valid ? (
          <span className="chip-success rounded px-2 py-0.5 text-[0.6rem] font-semibold tracking-wide">VALID</span>
        ) : (
          <span className="chip-warning rounded px-2 py-0.5 text-[0.6rem] font-semibold tracking-wide">INVALID</span>
        )}
      </div>
      <div className="grid grid-cols-2 gap-2 text-[0.72rem]">
        <div><span className="text-ink-500">CMI Shape: </span><span className="data-mono text-ink-900">{f.cmi_shape?.join(" × ") ?? "—"}</span></div>
        <div><span className="text-ink-500">dtype: </span><span className="data-mono text-ink-900">{f.cmi_dtype ?? "—"}</span></div>
        <div><span className="text-ink-500">Size: </span><span className="data-mono text-ink-900">{f.size_mb ? `${f.size_mb} MB` : "—"}</span></div>
        <div className="flex gap-2">
          <span className={`rounded px-1.5 py-0.5 text-[0.58rem] font-semibold ${hasCMI ? "chip-success" : "chip-warning"}`}>CMI</span>
          <span className={`rounded px-1.5 py-0.5 text-[0.58rem] font-semibold ${hasDQF ? "chip-success" : "chip-warning"}`}>DQF</span>
        </div>
      </div>
    </div>
  );
}

export default function UploadTriplet() {
  const [files, setFiles] = useState({});
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [uploadError, setUploadError] = useState(null);
  const [latestStatus, setLatestStatus] = useState(null);
  const [checkingLatest, setCheckingLatest] = useState(false);

  const [processing, setProcessing] = useState(false);
  const [processError, setProcessError] = useState(null);
  const [processSuccess, setProcessSuccess] = useState(false);
  const [processStage, setProcessStage] = useState("");

  const { saveResult } = useProcessing();
  const navigate = useNavigate();

  const onFile = useCallback((key, f) => setFiles((prev) => ({ ...prev, [key]: f })), []);
  const allSelected = SLOTS.every((s) => files[s.key]);

  const handleUpload = async () => {
    setUploading(true); setUploadResult(null); setUploadError(null);
    setProcessSuccess(false); setProcessError(null);
    try {
      const fd = new FormData();
      SLOTS.forEach((s) => fd.append(s.key, files[s.key]));
      const res = await fetch(`${BASE}/api/upload-triplet`, { method: "POST", body: fd });
      const data = await res.json();
      if (res.ok && data.status === "success") setUploadResult(data);
      else setUploadError(data.message ?? "Upload failed.");
    } catch {
      setUploadError("Cannot reach backend at http://127.0.0.1:8000. Ensure FastAPI server is running.");
    } finally {
      setUploading(false);
    }
  };

  const handleCheckLatest = async () => {
    setCheckingLatest(true); setLatestStatus(null);
    try {
      const res = await fetch(`${BASE}/api/latest-upload`);
      const data = await res.json();
      setLatestStatus(data);
    } catch {
      setLatestStatus({ error: "Cannot reach backend. Ensure FastAPI server is running." });
    } finally {
      setCheckingLatest(false);
    }
  };

  const handleProcess = async () => {
    setProcessing(true);
    setProcessError(null);
    setProcessSuccess(false);
    setProcessStage("Running 512?512 benchmark: Linear + Optical Flow + RIFE");

    try {
      const cropRes = await fetch(`${BASE}/api/process-uploaded-triplet`, { method: "POST" });
      const cropData = await cropRes.json();

      if (cropRes.status === 409) {
        setProcessError("512?512 benchmark processing is already running. Please wait.");
        return;
      }

      if (!cropRes.ok || cropData.status !== "success") {
        setProcessError(cropData.detail?.message ?? cropData.detail ?? cropData.message ?? "512?512 benchmark processing failed. Check backend logs.");
        return;
      }

      setProcessStage("Running full-frame tiled processing: 5424?5424 Linear + Optical Flow");

      const fullRes = await fetch(`${BASE}/api/process-full-frame-tiled`, { method: "POST" });
      const fullData = await fullRes.json();

      if (fullRes.status === 409) {
        setProcessError("Full-frame tiled processing is already running. Please wait.");
        return;
      }

      if (!fullRes.ok || fullData.status !== "success") {
        setProcessError(fullData.detail?.message ?? fullData.detail ?? fullData.message ?? "Full-frame tiled processing failed. Check backend logs.");
        return;
      }

      saveResult({
        ...cropData,
        full_frame_result: fullData,
        cloudflowx_analysis_mode: "benchmark_crop_plus_full_frame",
      });

      setProcessSuccess(true);
      setProcessStage("");
    } catch {
      setProcessError("Cannot reach backend at http://127.0.0.1:8000. Ensure FastAPI server is running.");
    } finally {
      setProcessing(false);
    }
  };

  return (
    <PageContainer
      eyebrow="CloudFlow-X · Data Ingestion Console"
      title="Upload Satellite Triplet"
      description="Ingest a GOES ABI CMI triplet (t0, tmid, t1) for temporal interpolation. Accepts NetCDF (.nc), HDF5 (.h5 / .hdf5) files."
    >
      {/* Slot grid */}
      <section>
        <p className="label-eyebrow mb-3 text-ink-400">Frame Triplet Selection</p>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          {SLOTS.map((s) => (
            <div key={s.key}>
              <div className="flex items-center gap-2 mb-2">
                <div className={`h-1.5 w-1.5 rounded-full ${s.dot}`}></div>
                <span className="data-mono text-[0.68rem] font-medium text-ink-500">{s.key}</span>
              </div>
              <DropZone slot={s} file={files[s.key]} onFile={onFile} />
            </div>
          ))}
        </div>
      </section>

      {/* Upload actions */}
      <section className="flex flex-wrap items-center gap-3">
        <button
          onClick={handleUpload}
          disabled={!allSelected || uploading}
          className="flex items-center gap-2 rounded-lg border border-brand-200 bg-brand-50 px-5 py-2.5 text-[0.82rem] font-semibold text-brand-700 transition-colors disabled:opacity-40 disabled:cursor-not-allowed hover:bg-brand-100"
        >
          {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
          {uploading ? "Uploading…" : "Upload Triplet"}
        </button>

        <button
          onClick={handleCheckLatest}
          disabled={checkingLatest}
          className="flex items-center gap-2 rounded-lg border border-line bg-surface px-5 py-2.5 text-[0.82rem] font-semibold text-ink-500 transition-colors disabled:opacity-40 hover:bg-paper"
        >
          {checkingLatest ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
          Check Latest Upload
        </button>

        {!allSelected && (
          <p className="text-[0.75rem] text-ink-500">Select all 3 frames to enable upload.</p>
        )}
      </section>

      {/* Upload result */}
      {uploadResult && (
        <section className="surface-card px-5 py-4 shadow-card border-success-100 bg-success-50">
          <div className="flex items-center gap-2 mb-3">
            <CheckCircle2 className="h-4 w-4 text-success-500" />
            <p className="text-[0.85rem] font-semibold text-success-600">Upload Successful</p>
          </div>
          <p className="text-[0.78rem] mb-1 text-ink-500">{uploadResult.message}</p>
          <p className="data-mono text-[0.7rem] mb-3 text-ink-500">Saved to: {uploadResult.saved_folder}</p>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
            {uploadResult.files?.map((f) => <FileResult key={f.filename} f={f} />)}
          </div>
          <div className="mt-3 rounded-md border border-success-100 bg-surface px-3 py-2">
            <p className="text-[0.72rem] text-ink-500">
              <span className="text-success-600 font-medium">Next step:</span> {uploadResult.next_step}
            </p>
          </div>
        </section>
      )}

      {uploadError && (
        <section className="surface-card flex items-start gap-3 px-5 py-4 shadow-card border-danger-100 bg-red-50">
          <AlertCircle className="h-4 w-4 mt-0.5 flex-none text-red-500" />
          <div>
            <p className="text-[0.83rem] font-semibold mb-1 text-red-600">Upload Failed</p>
            <p className="text-[0.78rem] text-ink-500">{uploadError}</p>
          </div>
        </section>
      )}

      {/* Latest upload status */}
      {latestStatus && (
        <section className="surface-card px-5 py-4 shadow-card">
          <p className="label-eyebrow mb-3 text-ink-400">Latest Upload Status</p>
          {latestStatus.error ? (
            <p className="text-[0.8rem] text-red-600">{latestStatus.error}</p>
          ) : (
            <>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                {latestStatus.files?.map((f) => <FileResult key={f.filename} f={f} />)}
              </div>
              {latestStatus.saved_folder && (
                <p className="data-mono text-[0.7rem] mt-2 text-ink-500">Folder: {latestStatus.saved_folder}</p>
              )}
            </>
          )}
        </section>
      )}

      {/* ── PROCESS UPLOADED TRIPLET ── */}
      <section className="surface-card px-5 py-5 shadow-card">
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <p className="label-eyebrow mb-1 text-ink-400">Processing Pipeline</p>
            <p className="text-[0.88rem] font-semibold text-ink-900 mb-0.5">Run CloudFlow-X Analysis</p>
            <p className="text-[0.76rem] text-ink-500 max-w-lg">
              Runs the complete hackathon pipeline: 512?512 AI benchmark with RIFE, followed by full-frame 5424?5424 tiled processing.
              Results (images, metrics, downloads) will appear in{" "}
              <span className="font-medium text-ink-700">Data Products</span>,{" "}
              <span className="font-medium text-ink-700">Scientific Evaluation</span>, and{" "}
              <span className="font-medium text-ink-700">Scientific Outputs</span> sections.
            </p>
          </div>
          <button
            onClick={handleProcess}
            disabled={processing}
            className="flex-none flex items-center gap-2 rounded-lg px-6 py-2.5 text-[0.84rem] font-semibold text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            style={{ backgroundColor: "#2c4768" }}
          >
            {processing
              ? <><Loader2 className="h-4 w-4 animate-spin" /> Processing…</>
              : <><PlayCircle className="h-4 w-4" /> Run Processing</>
            }
          </button>
        </div>

        {/* Loading */}
        {processing && (
          <div className="mt-4 flex items-center gap-3 rounded-md border border-brand-100 bg-blue-50 px-4 py-3">
            <Loader2 className="h-4 w-4 animate-spin text-brand-600" />
            <p className="text-[0.8rem] text-brand-700">
              Running interpolation pipeline — this may take 30–120 seconds…
            </p>
          </div>
        )}

        {/* Process error */}
        {processError && (
          <div className="mt-4 flex items-start gap-3 rounded-md border border-red-100 bg-red-50 px-4 py-3">
            <AlertCircle className="h-4 w-4 mt-0.5 flex-none text-red-500" />
            <div>
              <p className="text-[0.82rem] font-semibold text-red-600 mb-0.5">Processing Failed</p>
              <p className="text-[0.78rem] text-ink-500">{processError}</p>
            </div>
          </div>
        )}

        {/* Process success */}
        {processSuccess && (
          <div className="mt-4 rounded-md border border-success-100 bg-success-50 px-4 py-3">
            <div className="flex items-center gap-2 mb-3">
              <CheckCircle2 className="h-4 w-4 text-success-500" />
              <p className="text-[0.83rem] font-semibold text-success-600">Processing complete — results are ready!</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => navigate("/data-products")}
                className="flex items-center gap-1.5 rounded-md border border-success-200 bg-white px-3 py-1.5 text-[0.76rem] font-semibold text-success-700 hover:bg-success-50 transition-colors"
              >
                View Data Products <ArrowRight className="h-3.5 w-3.5" />
              </button>
              <button
                onClick={() => navigate("/scientific-evaluation")}
                className="flex items-center gap-1.5 rounded-md border border-brand-100 bg-white px-3 py-1.5 text-[0.76rem] font-semibold text-brand-700 hover:bg-brand-50 transition-colors"
              >
                View Metrics <ArrowRight className="h-3.5 w-3.5" />
              </button>
              <button
                onClick={() => navigate("/scientific-outputs")}
                className="flex items-center gap-1.5 rounded-md border border-line bg-white px-3 py-1.5 text-[0.76rem] font-semibold text-ink-600 hover:bg-paper transition-colors"
              >
                Downloads <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}

        {/* Workflow steps */}
        {!processSuccess && !processing && (
          <div className="mt-4 flex flex-wrap gap-2">
            {["Upload Triplet", "512 Benchmark", "RIFE Validation", "Full-Frame Tiling", "Evaluate", "Export Products"].map((step, i) => (
              <React.Fragment key={step}>
                <span className={`rounded-md border border-line2 bg-paper px-3 py-1 text-[0.72rem] font-medium ${i === 0 ? "text-brand-600" : "text-ink-500"}`}>
                  {step}
                </span>
                {i < 5 && <span className="text-ink-400 self-center">›</span>}
              </React.Fragment>
            ))}
          </div>
        )}
      </section>
    </PageContainer>
  );
}
