import React, { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { api } from "../services/api";
import { useStore, useMockDb } from "../store/useStore";
import { TraceabilityHeader } from "../components/TraceabilityHeader";
import { ChevronDown, ChevronRight } from "lucide-react";

export const PipelineRunDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { addToast } = useStore();
  
  // Sync state statefully from mockDb
  const run = useMockDb(db => db.getRuns().find(r => r.id === id));
  const [loading, setLoading] = useState(true);
  const [expandedStageIndex, setExpandedStageIndex] = useState<number | null>(0);

  useEffect(() => {
    if (run) {
      setLoading(false);
    } else {
      setLoading(true);
      api.getPipelineRuns()
        .then(() => setLoading(false))
        .catch(err => {
          setLoading(false);
          addToast("error", err.message || "Failed to load run details.");
        });
    }
  }, [id, run]);

  if (loading || !run) {
    return (
      <div className="flex flex-col gap-6 w-full animate-pulse">
        <div className="h-10 bg-surface-elevated rounded border border-border"></div>
        <div className="h-96 bg-surface-elevated rounded border border-border"></div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Traceability Header */}
      <TraceabilityHeader
        fcId={run.failureId}
        prId={run.id}
        dtId="DT-3310"
        rpId="RP-8821"
        evId="EV-8891"
        activeId="PR"
      />

      <div className="flex justify-between items-center select-none">
        <div>
          <span className="text-[10px] font-bold font-mono tracking-wider px-2 py-0.5 rounded bg-surface-elevated border border-border">
            RUN {run.id}
          </span>
          <h2 className="text-xl font-bold text-text-primary mt-2 tracking-tight">Pipeline Run Workflow</h2>
        </div>
        <span className={`px-2.5 py-0.5 rounded text-xs font-bold border uppercase ${
          run.status === "Completed"
            ? "bg-success/10 border-success/30 text-success"
            : "bg-warning/10 border-warning/30 text-warning"
        }`}>
          {run.status}
        </span>
      </div>

      {/* Vertical timeline details */}
      <div className="p-6 bg-surface border border-border rounded-lg flex flex-col gap-6">
        <div className="flex justify-between items-center text-xs text-text-secondary border-b border-border/40 pb-3">
          <span>PIPELINE EXECUTION CHRONOLOGICAL TIMELINE</span>
          <span className="font-mono">Total Latency: {run.duration}</span>
        </div>

        <div className="flex flex-col pl-4 relative border-l border-border/60 ml-2 py-2 gap-6">
          {run.stages.map((stage, idx) => {
            const isExpanded = expandedStageIndex === idx;
            const isCompleted = stage.status === "Completed";
            const isRunning = stage.status === "Running";

            return (
              <div key={stage.name} className="relative">
                {/* Timeline dot */}
                <div className={`absolute -left-[25px] top-1.5 w-4 h-4 rounded-full border border-surface flex items-center justify-center ${
                  isCompleted
                    ? "bg-success text-text-primary"
                    : isRunning
                    ? "bg-warning animate-pulse"
                    : "bg-surface-elevated text-text-secondary"
                }`}>
                  {isCompleted && <div className="w-1.5 h-1.5 rounded-full bg-surface" />}
                </div>

                {/* Stage container */}
                <div
                  onClick={() => setExpandedStageIndex(isExpanded ? null : idx)}
                  className={`p-4 border rounded-lg cursor-pointer transition-all duration-200 select-none ${
                    isExpanded
                      ? "border-primary bg-primary/5"
                      : "border-border hover:border-text-secondary/30 bg-surface-elevated/40"
                  }`}
                >
                  <div className="flex justify-between items-center text-xs">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-text-primary">{stage.name}</span>
                      <span className={`px-1.5 py-0.5 rounded text-[8px] font-bold uppercase tracking-wider ${
                        isCompleted
                          ? "bg-success/15 text-success"
                          : isRunning
                          ? "bg-warning/15 text-warning"
                          : "bg-border/35 text-text-secondary"
                      }`}>
                        {stage.status}
                      </span>
                    </div>

                    <div className="flex items-center gap-4 text-text-secondary font-mono text-[10px]">
                      <span>{stage.timestamp}</span>
                      <span>Duration: {stage.duration}</span>
                      {isExpanded ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                    </div>
                  </div>

                  {isExpanded && stage.outputSummary && (
                    <div className="mt-3 p-3 bg-background border border-border rounded text-[11px] font-mono text-text-secondary leading-relaxed animate-scale-in">
                      <div>
                        <strong className="text-text-primary uppercase tracking-wide text-[9px] block mb-1">Execution Log Summary</strong>
                        {stage.outputSummary}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
