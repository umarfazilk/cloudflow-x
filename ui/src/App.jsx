import React from "react";
import { Routes, Route } from "react-router-dom";
import Sidebar from "./components/Sidebar.jsx";
import Header from "./components/Header.jsx";

import MissionOverview from "./pages/MissionOverview.jsx";
import DataProducts from "./pages/DataProducts.jsx";
import InterpolationResults from "./pages/InterpolationResults.jsx";
import ScientificEvaluation from "./pages/ScientificEvaluation.jsx";
import ReliabilityAnalysis from "./pages/ReliabilityAnalysis.jsx";
import AdaptiveROI from "./pages/AdaptiveROI.jsx";
import ScientificOutputs from "./pages/ScientificOutputs.jsx";
import ValidationRoadmap from "./pages/ValidationRoadmap.jsx";
import UploadTriplet from "./pages/UploadTriplet.jsx";

export default function App() {
  return (
    <div className="flex h-screen w-full bg-paper">
      <Sidebar />
      <div className="flex h-screen flex-1 flex-col overflow-hidden">
        <Header />
        <main className="flex-1 overflow-y-auto">
          <Routes>
            <Route path="/"                      element={<MissionOverview />} />
            <Route path="/upload"                element={<UploadTriplet />} />
            <Route path="/data-products"         element={<DataProducts />} />
            <Route path="/interpolation-results" element={<InterpolationResults />} />
            <Route path="/scientific-evaluation" element={<ScientificEvaluation />} />
            <Route path="/reliability-analysis"  element={<ReliabilityAnalysis />} />
            <Route path="/adaptive-roi"          element={<AdaptiveROI />} />
            <Route path="/scientific-outputs"    element={<ScientificOutputs />} />
            <Route path="/validation-roadmap"    element={<ValidationRoadmap />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
