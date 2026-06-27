import React, { createContext, useContext, useState, useEffect, useCallback } from "react";

const STORAGE_KEY = "cloudflowx_processing_result";

const ProcessingContext = createContext(null);

export function ProcessingProvider({ children }) {
  const [processingResult, setProcessingResult] = useState(() => {
    try {
      const saved = sessionStorage.getItem(STORAGE_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  const saveResult = useCallback((data) => {
    setProcessingResult(data);
    try {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    } catch {
      // storage full or unavailable — state still held in memory
    }
  }, []);

  const clearResult = useCallback(() => {
    setProcessingResult(null);
    try {
      sessionStorage.removeItem(STORAGE_KEY);
    } catch {}
  }, []);

  return (
    <ProcessingContext.Provider value={{ processingResult, saveResult, clearResult }}>
      {children}
    </ProcessingContext.Provider>
  );
}

export function useProcessing() {
  const ctx = useContext(ProcessingContext);
  if (!ctx) throw new Error("useProcessing must be used inside ProcessingProvider");
  return ctx;
}
