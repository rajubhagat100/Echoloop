import React from "react";
import { useStore } from "../store/useStore";
import { api } from "../services/api";
import { X, CheckCircle, XCircle, RotateCcw, AlertTriangle } from "lucide-react";

export const HumanReviewDrawer: React.FC = () => {
  const {
    activeReviewCallId,
    activeReviewEvalId,
    closeReviewDrawer,
    addToast
  } = useStore();

  const [call, setCall] = React.useState<any>(null);
  const [evaluation, setEvaluation] = React.useState<any>(null);

  React.useEffect(() => {
    if (activeReviewCallId && activeReviewEvalId) {
      Promise.all([
        api.getFailedCall(activeReviewCallId),
        api.getEvaluation(activeReviewEvalId)
      ]).then(([c, e]) => {
        setCall(c);
        setEvaluation(e);
      }).catch(() => {
        addToast("error", "Failed to load review data.");
      });
    }
  }, [activeReviewCallId, activeReviewEvalId]);

  if (!call || !evaluation) return null;

  const scoresA = evaluation.modelA?.scores || {};
  const scoresB = evaluation.modelB?.scores || {};
  const metricsKeys = ["correctness", "contextHandling", "recovery", "policyCompliance", "conversationQuality"];
  
  const scoreDiffs = metricsKeys.map(k => {
    const sA = scoresA[k] || 80;
    const sB = scoresB[k] || 80;
    return {
      name: k.replace(/([A-Z])/g, ' $1').replace(/^./, str => str.toUpperCase()),
      modelA: sA,
      modelB: sB,
      diff: sB - sA
    };
  });

  const handleDecision = async (decision: "Accept" | "Reject" | "Rerun") => {
    if (!activeReviewCallId) return;
    if (decision === "Accept") {
      await api.updateCallStatus(activeReviewCallId, "Accepted");
      addToast("success", `Evaluation for ${activeReviewCallId} approved.`);
    } else if (decision === "Reject") {
      await api.updateCallStatus(activeReviewCallId, "Rejected");
      addToast("error", `Evaluation for ${activeReviewCallId} rejected.`);
    } else if (decision === "Rerun") {
      addToast("info", `Re-running evaluations for ${activeReviewCallId}...`);
      await api.triggerReplaySimulation(activeReviewCallId);
      addToast("success", `Adversarial replay triggered for ${activeReviewCallId}.`);
    }
    closeReviewDrawer();
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={closeReviewDrawer} />

      {/* Drawer Body */}
      <div className="relative w-[480px] max-w-full h-full bg-surface border-l border-border p-6 flex flex-col gap-6 shadow-2xl z-10 overflow-y-auto">
        <div className="flex justify-between items-center pb-4 border-b border-border">
          <div>
            <h3 className="font-semibold text-text-primary text-base">Human-In-The-Loop Review</h3>
            <p className="text-xs text-text-secondary">Resolve evaluator conflict: {call.id}</p>
          </div>
          <button onClick={closeReviewDrawer} className="p-1.5 rounded hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Audit Details */}
        <div className="flex flex-col gap-5 flex-1">
          <div className="p-3 bg-warning/5 border border-warning/15 rounded flex gap-2 text-xs text-warning/90 leading-relaxed">
            <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
            <div>
              <strong>Reason:</strong> Low confidence judge consensus (Threshold &lt; 0.50). Model disagreement delta exceeds 20 points on Recovery.
            </div>
          </div>

          {/* Model Side-by-Side Summary */}
          <div className="grid grid-cols-2 gap-4">
            <div className="p-3 bg-surface-elevated border border-border rounded text-center">
              <div className="text-[10px] text-text-secondary uppercase tracking-wider font-semibold">Model A Score</div>
              <div className="text-3xl font-bold font-mono mt-1 text-text-primary">88</div>
              <div className="text-[9px] text-text-secondary mt-1">Gemini 1.5 Pro (A)</div>
            </div>
            <div className="p-3 bg-surface-elevated border border-border rounded text-center">
              <div className="text-[10px] text-text-secondary uppercase tracking-wider font-semibold">Model B Score</div>
              <div className="text-3xl font-bold font-mono mt-1 text-text-primary">61</div>
              <div className="text-[9px] text-text-secondary mt-1">Gemini 1.5 Pro (B)</div>
            </div>
          </div>

          {/* Metric Comparison Table */}
          <div className="flex flex-col gap-2">
            <label className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Metric Disagreement Deltas</label>
            <div className="border border-border rounded overflow-hidden">
              <div className="grid grid-cols-4 bg-surface-elevated text-[10px] font-semibold text-text-secondary p-2 border-b border-border">
                <div className="col-span-2">METRIC</div>
                <div className="text-center">MODEL A</div>
                <div className="text-center">MODEL B</div>
              </div>
              <div className="divide-y divide-border/60">
                {scoreDiffs.map(metric => (
                  <div key={metric.name} className="grid grid-cols-4 p-2 text-xs font-mono">
                    <div className="col-span-2 font-sans text-text-secondary">{metric.name}</div>
                    <div className="text-center text-text-primary">{metric.modelA || 80}</div>
                    <div className={`text-center font-bold ${
                      Math.abs(metric.diff) > 15 ? "text-danger" : "text-text-primary"
                    }`}>
                      {metric.modelB || 80}
                      {metric.diff !== 0 && (
                        <span className="text-[10px] font-normal ml-1">
                          ({metric.diff > 0 ? `+${metric.diff}` : metric.diff})
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Conflicting Signals Evidence */}
          <div className="flex flex-col gap-2">
            <label className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Evidence Highlights</label>
            <ul className="text-xs text-text-secondary flex flex-col gap-2 pl-4 list-disc font-sans leading-relaxed">
              <li>
                <strong className="text-text-primary">Policy Exception Mismatch:</strong> Model B notes the agent aborted dialogue when Stripe returned error exception. Model A considered this strict compliance.
              </li>
              <li>
                <strong className="text-text-primary">Recovery Incompleteness:</strong> Recovery scored at 64 overall. Agent failed to provide manual backup routing links to user John Doe.
              </li>
              <li>
                <strong className="text-text-primary">Tool Error:</strong> RefundAPI returned digital goods limit error, but agent lacked knowledge retrieve script exceptions.
              </li>
            </ul>
          </div>

          <div className="border-t border-border my-2"></div>

          {/* Decisions */}
          <div className="flex flex-col gap-2">
            <label className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Select Reviewer Decision</label>
            <div className="grid grid-cols-3 gap-2">
              <button
                onClick={() => handleDecision("Accept")}
                className="flex flex-col items-center justify-center gap-2 p-3 rounded border border-success/30 hover:border-success bg-success/5 hover:bg-success/10 text-success text-center transition-all"
              >
                <CheckCircle className="w-5 h-5" />
                <span className="text-xs font-semibold">Accept Eval</span>
              </button>
              <button
                onClick={() => handleDecision("Reject")}
                className="flex flex-col items-center justify-center gap-2 p-3 rounded border border-danger/30 hover:border-danger bg-danger/5 hover:bg-danger/10 text-danger text-center transition-all"
              >
                <XCircle className="w-5 h-5" />
                <span className="text-xs font-semibold">Reject Eval</span>
              </button>
              <button
                onClick={() => handleDecision("Rerun")}
                className="flex flex-col items-center justify-center gap-2 p-3 rounded border border-primary/30 hover:border-primary bg-primary/5 hover:bg-primary/10 text-primary text-center transition-all"
              >
                <RotateCcw className="w-5 h-5" />
                <span className="text-xs font-semibold">Request Re-run</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
