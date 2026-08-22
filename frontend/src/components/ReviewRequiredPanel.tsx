import React from "react";
import { useStore } from "../store/useStore";
import { api } from "../services/api";
import { AlertCircle, Eye, CheckCircle2, XCircle, RotateCcw } from "lucide-react";

interface ReviewRequiredPanelProps {
  callId: string;
  evalId?: string;
  confidence: number;
  reason?: string;
}

export const ReviewRequiredPanel: React.FC<ReviewRequiredPanelProps> = ({
  callId,
  evalId,
  confidence,
  reason = "Judge disagreement exceeds threshold."
}) => {
  const { openReviewDrawer, addToast } = useStore();

  const handleDirectAccept = async () => {
    await api.updateCallStatus(callId, "Accepted");
    addToast("success", `Evaluation for ${callId} accepted manually.`);
  };

  const handleDirectReject = async () => {
    await api.updateCallStatus(callId, "Rejected");
    addToast("error", `Evaluation for ${callId} rejected manually.`);
  };

  const handleRerun = async () => {
    addToast("info", `Initiating fresh evaluation re-run for ${callId}...`);
    await api.triggerReplaySimulation(callId);
    addToast("success", `Re-run completed statefully for ${callId}.`);
  };

  return (
    <div className="p-4 bg-warning/10 border border-warning/20 rounded-lg flex flex-col gap-3">
      <div className="flex gap-3 items-start">
        <AlertCircle className="w-5 h-5 text-warning flex-shrink-0 mt-0.5 animate-pulse" />
        <div>
          <h5 className="font-semibold text-text-primary text-sm">Human Review Required</h5>
          <p className="text-xs text-text-secondary mt-1">
            Status: <span className="text-warning font-semibold uppercase">Needs Review</span>. Reason: {reason} (Confidence: {confidence})
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2 pt-1">
        {evalId && (
          <button
            onClick={() => openReviewDrawer(callId, evalId)}
            className="flex items-center gap-1.5 py-1.5 px-3 bg-primary hover:bg-primary/90 text-text-primary text-xs rounded font-medium transition-colors shadow-lg shadow-primary/20"
          >
            <Eye className="w-3.5 h-3.5" />
            Review Evaluation
          </button>
        )}

        <button
          onClick={handleRerun}
          className="flex items-center gap-1.5 py-1.5 px-3 bg-surface-elevated hover:bg-border border border-border text-xs rounded font-medium text-text-primary transition-colors"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          Request Re-run
        </button>

        <button
          onClick={handleDirectAccept}
          className="flex items-center gap-1.5 py-1.5 px-3 bg-success/15 hover:bg-success/25 border border-success/30 text-success text-xs rounded font-medium transition-colors"
        >
          <CheckCircle2 className="w-3.5 h-3.5" />
          Accept Evaluation
        </button>

        <button
          onClick={handleDirectReject}
          className="flex items-center gap-1.5 py-1.5 px-3 bg-danger/15 hover:bg-danger/25 border border-danger/30 text-danger text-xs rounded font-medium transition-colors"
        >
          <XCircle className="w-3.5 h-3.5" />
          Reject Evaluation
        </button>
      </div>
    </div>
  );
};
