import React, { useState } from "react";
import { useStore } from "../store/useStore";
import { AlertCircle, RefreshCw, Database, ShieldAlert } from "lucide-react";

interface FallbackStatusPanelProps {
  type: "network" | "model";
  onRetrySuccess?: () => void;
  onContinueCached?: () => void;
}

export const FallbackStatusPanel: React.FC<FallbackStatusPanelProps> = ({
  type,
  onRetrySuccess,
  onContinueCached
}) => {
  const { isNetworkDown, isModelBFailing, addToast } = useStore();
  const [retrying, setRetrying] = useState(false);

  const handleRetry = () => {
    setRetrying(true);
    setTimeout(() => {
      setRetrying(false);
      if (!isNetworkDown) {
        addToast("success", "API Connection restored successfully.");
        if (onRetrySuccess) onRetrySuccess();
      } else {
        addToast("error", "API Connection failed. Timeout ERR-CONN-504.");
      }
    }, 1200);
  };

  const handleContinueCached = () => {
    addToast("info", "Loading cached dataset from localStorage memory.");
    if (onContinueCached) onContinueCached();
  };

  if (type === "network" && isNetworkDown) {
    return (
      <div className="p-4 bg-danger/10 border border-danger/20 rounded-lg flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 animate-pulse-subtle">
        <div className="flex gap-3 items-start">
          <AlertCircle className="w-5 h-5 text-danger flex-shrink-0 mt-0.5" />
          <div>
            <h5 className="font-semibold text-text-primary text-sm">Evaluation Service Temporarily Unavailable</h5>
            <p className="text-xs text-text-secondary mt-1">
              Gateway connection timed out. Cached evaluation dataset available from 2 minutes ago.
            </p>
          </div>
        </div>
        <div className="flex gap-2 flex-shrink-0 w-full sm:w-auto">
          <button
            onClick={handleRetry}
            disabled={retrying}
            className="flex-1 sm:flex-initial flex items-center justify-center gap-1.5 py-1.5 px-3 bg-surface-elevated hover:bg-border border border-border text-xs rounded font-medium text-text-primary transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${retrying ? "animate-spin" : ""}`} />
            Retry Connection
          </button>
          <button
            onClick={handleContinueCached}
            className="flex-1 sm:flex-initial py-1.5 px-3 bg-primary/20 hover:bg-primary/30 border border-primary/30 text-xs rounded font-medium text-primary transition-colors"
          >
            Use Cached Result
          </button>
        </div>
      </div>
    );
  }

  if (type === "model" && isModelBFailing) {
    return (
      <div className="p-4 bg-warning/10 border border-warning/20 rounded-lg flex flex-col gap-3">
        <div className="flex gap-3 items-start">
          <ShieldAlert className="w-5 h-5 text-warning flex-shrink-0 mt-0.5 animate-pulse" />
          <div className="flex-1">
            <h5 className="font-semibold text-text-primary text-sm flex items-center gap-2">
              Model B Offline (Fallback Active)
              <span className="text-[10px] bg-warning/20 text-warning px-1.5 py-0.5 rounded font-mono font-bold uppercase tracking-wider">
                DEGRADED
              </span>
            </h5>
            <p className="text-xs text-text-secondary mt-1">
              The primary Model B evaluation judge is offline. System automatically redirected to the rule-based verification fallback pipeline.
            </p>
          </div>
        </div>
        
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 pt-2 border-t border-border/30 text-xs">
          <div className="flex items-center gap-2 text-text-secondary">
            <Database className="w-4 h-4 text-info" />
            <span>Rule Engine Accuracy: <strong className="text-text-primary">Rules v1.8 (Deterministic)</strong></span>
          </div>
          <div className="flex items-center gap-2 text-text-secondary">
            <AlertCircle className="w-4 h-4 text-warning" />
            <span>Confidence Threshold: <strong className="text-danger">0.42 (Needs Human Review)</strong></span>
          </div>
        </div>
      </div>
    );
  }

  return null;
};
