import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import type { PipelineRun } from "../types";
import { useStore, useMockDb } from "../store/useStore";
import { Terminal, ChevronRight } from "lucide-react";

export const PipelineRuns: React.FC = () => {
  const navigate = useNavigate();
  const { addToast } = useStore();
  
  // Sync stateful updates from mockDb
  const runs = useMockDb(db => db.getRuns());
  const [list, setList] = useState<PipelineRun[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.getPipelineRuns()
      .then(res => {
        setList(res);
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load pipeline runs.");
      });
  }, [runs]);

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">Pipeline Runs</h2>
        <p className="text-xs text-text-secondary">Track live and historical execution stages of the EchoLoop reliability compiler.</p>
      </div>

      {/* Main List */}
      <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
        {loading ? (
          <div className="flex flex-col gap-3 py-6">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-14 bg-surface-elevated rounded border border-border shimmer"></div>
            ))}
          </div>
        ) : (
          <div className="flex flex-col border border-border rounded divide-y divide-border/60">
            {list.map((run) => (
              <div
                key={run.id}
                onClick={() => navigate(`/pipeline-runs/${run.id}`)}
                className="p-4 hover:bg-surface-elevated/40 cursor-pointer flex justify-between items-center transition-colors text-xs"
              >
                <div className="flex items-center gap-4">
                  <Terminal className="w-5 h-5 text-text-secondary" />
                  <div className="flex flex-col gap-0.5">
                    <span className="font-mono font-semibold text-text-primary">{run.id}</span>
                    <span className="text-[11px] text-text-secondary font-mono">Failed Call Ref: {run.failureId}</span>
                  </div>
                </div>

                <div className="flex gap-8 items-center">
                  <div className="hidden sm:flex flex-col gap-0.5 text-right font-mono text-[10px]">
                    <span className="text-text-secondary">Start Time</span>
                    <span className="text-text-primary">{run.startTime}</span>
                  </div>
                  <div className="hidden sm:flex flex-col gap-0.5 text-right font-mono text-[10px]">
                    <span className="text-text-secondary">Duration</span>
                    <span className="text-text-primary">{run.duration}</span>
                  </div>
                  <div className="flex flex-col gap-0.5 text-right font-mono text-[10px]">
                    <span className="text-text-secondary">Evaluation Score</span>
                    <span className="text-text-primary font-bold">{run.score ? `${run.score}/100` : "Pending"}</span>
                  </div>

                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold border uppercase ${
                    run.status === "Completed"
                      ? "bg-success/10 border-success/30 text-success"
                      : "bg-warning/10 border-warning/30 text-warning"
                  }`}>
                    {run.status}
                  </span>

                  <ChevronRight className="w-4 h-4 text-text-secondary" />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
