import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import type { EvaluationData } from "../types";
import { useStore, useMockDb } from "../store/useStore";
import { Award, ChevronRight } from "lucide-react";

export const Evaluations: React.FC = () => {
  const navigate = useNavigate();
  const { addToast } = useStore();
  
  // Sync state statefully from mockDb
  const evals = useMockDb(db => db.getEvaluations());
  const [list, setList] = useState<EvaluationData[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.getEvaluations()
      .then(res => {
        setList(res);
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load evaluations.");
      });
  }, [evals]);

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">Evaluations</h2>
        <p className="text-xs text-text-secondary">Explore multi-perspective evaluations, judge notes, and metric score differences.</p>
      </div>

      {/* Main Table */}
      <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
        {loading ? (
          <div className="flex flex-col gap-3 py-6">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-14 bg-surface-elevated rounded border border-border shimmer"></div>
            ))}
          </div>
        ) : (
          <div className="flex flex-col border border-border rounded divide-y divide-border/60">
            {list.map((item) => (
              <div
                key={item.id}
                onClick={() => navigate(`/evaluations/${item.id}`)}
                className="p-4 hover:bg-surface-elevated/40 cursor-pointer flex justify-between items-center transition-colors text-xs"
              >
                <div className="flex items-center gap-4">
                  <Award className="w-5 h-5 text-text-secondary" />
                  <div className="flex flex-col gap-0.5">
                    <span className="font-mono font-semibold text-text-primary">{item.id}</span>
                    <span className="text-[11px] text-text-secondary font-mono">Reference Failure Call: {item.failureId}</span>
                  </div>
                </div>

                <div className="flex gap-8 items-center font-mono text-[10px]">
                  <div className="flex flex-col gap-0.5 text-right">
                    <span className="text-text-secondary font-sans">Confidence</span>
                    <span className="text-text-primary font-bold">{item.confidence}</span>
                  </div>
                  <div className="flex flex-col gap-0.5 text-right">
                    <span className="text-text-secondary font-sans">Overall Score</span>
                    <span className="text-text-primary font-bold text-sm">{item.overallScore}/100</span>
                  </div>

                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold border uppercase ${
                    item.status === "Accepted"
                      ? "bg-success/10 border-success/30 text-success"
                      : item.status === "Needs Review"
                      ? "bg-warning/10 border-warning/30 text-warning"
                      : "bg-surface-elevated border-border text-text-secondary"
                  }`}>
                    {item.status}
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
