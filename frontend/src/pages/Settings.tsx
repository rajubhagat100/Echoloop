import React from "react";
import { useStore } from "../store/useStore";
import { mockDb } from "../services/mockDb";
import { Settings as SettingsIcon, RefreshCw } from "lucide-react";

export const Settings: React.FC = () => {
  const {
    isNetworkDown,
    isModelBFailing,
    toggleNetworkFailure,
    toggleModelBFailure,
    addToast
  } = useStore();

  const handleReset = () => {
    mockDb.resetData();
    addToast("success", "Demo database reset to default state.");
  };

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">Settings</h2>
        <p className="text-xs text-text-secondary">Configure platform variables, AI budgets, and developer simulations.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-start">
        {/* General config */}
        <div className="md:col-span-2 p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
          <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2 flex items-center gap-1.5">
            <SettingsIcon className="w-4 h-4 text-primary" />
            Developer Simulation Controls
          </h4>

          <div className="flex flex-col gap-4 text-xs">
            {/* Model B Toggle */}
            <div className="flex justify-between items-center p-3 bg-surface-elevated border border-border rounded">
              <div className="flex flex-col gap-0.5">
                <span className="font-semibold text-text-primary">Simulate Model B Outage</span>
                <p className="text-text-secondary text-[11px]">Forces evaluation pipelines to run rule-based fallbacks.</p>
              </div>
              <button
                onClick={toggleModelBFailure}
                className={`py-1.5 px-3 rounded text-[10px] font-bold border uppercase font-mono ${
                  isModelBFailing ? "bg-danger text-text-primary border-danger" : "bg-surface border-border text-text-secondary"
                }`}
              >
                {isModelBFailing ? "Offline" : "Online"}
              </button>
            </div>

            {/* Network Toggle */}
            <div className="flex justify-between items-center p-3 bg-surface-elevated border border-border rounded">
              <div className="flex flex-col gap-0.5">
                <span className="font-semibold text-text-primary">Simulate Network API Failures</span>
                <p className="text-text-secondary text-[11px]">Simulates connectivity timeouts and cached retry loops.</p>
              </div>
              <button
                onClick={toggleNetworkFailure}
                className={`py-1.5 px-3 rounded text-[10px] font-bold border uppercase font-mono ${
                  isNetworkDown ? "bg-warning text-text-primary border-warning" : "bg-surface border-border text-text-secondary"
                }`}
              >
                {isNetworkDown ? "Degraded" : "Active"}
              </button>
            </div>
          </div>
        </div>

        {/* Database state resets */}
        <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
          <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2 flex items-center gap-1.5">
            <RefreshCw className="w-4 h-4 text-warning" />
            Platform Reset
          </h4>
          <p className="text-xs text-text-secondary leading-relaxed">
            Resets the stateful mock database, clear reviews, and resets tokens metrics to baseline values.
          </p>
          <button
            onClick={handleReset}
            className="flex items-center justify-center gap-2 w-full py-2 bg-surface-elevated border border-border text-xs font-semibold rounded hover:bg-border text-text-primary transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Reset Platform Data
          </button>
        </div>
      </div>
    </div>
  );
};
