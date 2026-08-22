import React from "react";
import { useStore } from "../store/useStore";
import { api } from "../services/api";
import { X, Play, ShieldAlert, WifiOff, RefreshCw, AlertTriangle } from "lucide-react";

interface DemoConsoleProps {
  isOpen: boolean;
  onClose: () => void;
}

export const DemoConsole: React.FC<DemoConsoleProps> = ({ isOpen, onClose }) => {
  const {
    isNetworkDown,
    isModelBFailing,
    toggleNetworkFailure,
    toggleModelBFailure,
    addToast
  } = useStore();

  if (!isOpen) return null;

  const handleReset = () => {
    addToast("warning", "Database reset is disabled in production.");
  };

  const handleRunFullLoop = async () => {
    try {
      const calls = await api.getFailedCalls();
      if (!calls || calls.length === 0) {
        addToast("warning", "No failed calls available to simulate.");
        return;
      }
      const targetId = calls[0].id;
      addToast("info", `Starting full pipeline loop for ${targetId.substring(0, 8)}...`);
      await api.triggerReplaySimulation(targetId);
      addToast("success", "Pipeline loop complete.");
    } catch (err: any) {
      addToast("error", err.message || "Failed to trigger loop.");
    }
  };

  return (
    <div className="fixed inset-0 z-40 flex justify-end">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />

      {/* Drawer */}
      <div className="relative w-80 h-full bg-surface border-l border-border p-6 flex flex-col gap-6 shadow-2xl z-50">
        <div className="flex justify-between items-center pb-4 border-b border-border">
          <div>
            <h3 className="font-semibold text-text-primary">Demo Console</h3>
            <p className="text-xs text-text-secondary">Simulate platform conditions</p>
          </div>
          <button onClick={onClose} className="p-1.5 rounded hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Console Actions */}
        <div className="flex flex-col gap-5 flex-1">
          <div className="flex flex-col gap-2">
            <label className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Trigger Scenario</label>
            <button
              onClick={handleRunFullLoop}
              className="flex items-center justify-center gap-2 w-full py-2.5 px-4 bg-primary text-text-primary font-medium text-sm rounded hover:bg-primary/90 transition-colors shadow-lg shadow-primary/20"
            >
              <Play className="w-4 h-4 fill-current" />
              Run Full EchoLoop
            </button>
            <p className="text-xs text-text-secondary">
              Simulates Replay, voice dialogue, Model B judge, and updates failure status statefully.
            </p>
          </div>

          <div className="border-t border-border my-2"></div>

          <div className="flex flex-col gap-4">
            <label className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Inject Outages</label>
            
            {/* Model B Toggle */}
            <div className="flex flex-col gap-2">
              <button
                onClick={toggleModelBFailure}
                className={`flex items-center justify-between w-full py-2.5 px-4 font-medium text-sm rounded border transition-colors ${
                  isModelBFailing
                    ? "bg-danger/10 border-danger text-danger hover:bg-danger/20"
                    : "bg-surface-elevated border-border text-text-primary hover:border-text-secondary"
                }`}
              >
                <span className="flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4" />
                  Model B Judge
                </span>
                <span className="text-xs px-2 py-0.5 rounded bg-black/30">
                  {isModelBFailing ? "Offline" : "Online"}
                </span>
              </button>
              <p className="text-xs text-text-secondary">
                Simulates evaluation API downtime. Downstream tasks degrade and switch to rule-based fallback evaluations.
              </p>
            </div>

            {/* Network Down Toggle */}
            <div className="flex flex-col gap-2">
              <button
                onClick={toggleNetworkFailure}
                className={`flex items-center justify-between w-full py-2.5 px-4 font-medium text-sm rounded border transition-colors ${
                  isNetworkDown
                    ? "bg-warning/10 border-warning text-warning hover:bg-warning/20"
                    : "bg-surface-elevated border-border text-text-primary hover:border-text-secondary"
                }`}
              >
                <span className="flex items-center gap-2">
                  <WifiOff className="w-4 h-4" />
                  API Network Failure
                </span>
                <span className="text-xs px-2 py-0.5 rounded bg-black/30">
                  {isNetworkDown ? "Failed" : "Active"}
                </span>
              </button>
              <p className="text-xs text-text-secondary">
                Simulates complete connection timeout. Triggers retry panels and loads cached results dynamically.
              </p>
            </div>
          </div>

          <div className="border-t border-border my-2"></div>

          <div className="flex flex-col gap-2">
            <label className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Reset Platform State</label>
            <button
              onClick={handleReset}
              className="flex items-center justify-center gap-2 w-full py-2 px-4 border border-border bg-surface-elevated text-text-primary text-sm rounded hover:bg-border transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
              Reset Demo Data
            </button>
          </div>
        </div>

        {/* Warning Indicator */}
        {(isModelBFailing || isNetworkDown) && (
          <div className="p-3 bg-warning/5 border border-warning/20 rounded flex gap-2 items-start text-xs text-warning/90">
            <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
            <div>
              Platform health degraded. System status in header will display degraded alert.
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
