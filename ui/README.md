# CloudFlow-X Dashboard UI — v2.2.0

Satellite temporal interpolation dashboard for ISRO Hackathon PS12.

## How to Run

### Frontend
```bash
cd ui
npm install
npm run dev
```
Open http://localhost:5173

### Backend (FastAPI — must be running separately)
```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

## User Flow

1. **Upload Triplet** — Drop `.nc`/`.h5` files for frame_t0, frame_tmid, frame_t1 and click *Upload Triplet*.
2. **Run Processing** — Click the **Run Processing** button that appears directly below the upload section on the same page. Calls `POST /api/process-uploaded-triplet`.
3. **View results** — After processing success, click the shortcut buttons or navigate manually:
   - **Data Products** — Input frames, ground truth, interpolated outputs, error heatmaps, uncertainty maps
   - **Scientific Evaluation** — Dynamic metrics table + interactive bar chart (select MSE/RMSE/MAE/PSNR)
   - **Scientific Outputs** — NetCDF, HDF5, CSV, JSON download cards

Before processing, all three pages show a clean empty state (no fake/static data).

## Files Changed (v2.2.0)

| File | Change |
|------|--------|
| `src/context/ProcessingContext.jsx` | **NEW** — shared state (sessionStorage) for processing results |
| `src/main.jsx` | Wrapped app in `<ProcessingProvider>` |
| `src/App.jsx` | Removed /process route (reverted to original routes) |
| `src/components/Sidebar.jsx` | Removed "Run Processing" nav item (reverted to original) |
| `src/pages/UploadTriplet.jsx` | Added inline **Process Uploaded Triplet** button + success navigation shortcuts |
| `src/pages/DataProducts.jsx` | Now shows dynamic results from context; empty state before processing |
| `src/pages/ScientificEvaluation.jsx` | Dynamic metrics table + interactive param selector + bar chart; empty state before processing |
| `src/pages/ScientificOutputs.jsx` | Dynamic download cards from `dashboard_urls`; empty state before processing |

## API Endpoints Used

- `POST /api/upload-triplet` — FormData: frame_t0, frame_tmid, frame_t1
- `GET  /api/latest-upload`
- `POST /api/process-uploaded-triplet` — returns metrics, dashboard_urls, uncertainty_summary
