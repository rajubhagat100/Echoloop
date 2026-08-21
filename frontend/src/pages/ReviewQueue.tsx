import React, { useState, useEffect } from "react";
import { api } from "../services/api";
import { useStore, useMockDb } from "../store/useStore";
import { AlertTriangle, Eye } from "lucide-react";

export const ReviewQueue: React.FC = () => {
  const { openReviewDrawer, addToast } = useStore();
  const [loading, setLoading] = useState(true);
  const [list, setList] = useState<any[]>([]);
  const [activeFilter, setActiveFilter] = useState("All");

  // Sync state statefully from mockDb
  const calls = useMockDb(db => db.getCalls());
  const evals = useMockDb(db => db.getEvaluations());

  const fetchQueue = () => {
    setLoading(true);
    api.getReviewQueue()
      .then(res => {
        setList(res);
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load review items.");
      });
  };

  useEffect(() => {
    fetchQueue();
  }, [calls, evals]);

  // Filters mapping
  const filteredList = list.filter(item => {
    if (activeFilter === "All") return true;
    if (activeFilter === "Low Confidence") return item.confidence < 0.5;
    if (activeFilter === "Model Disagreement") return item.reason === "Model disagreement";
    if (activeFilter === "Fallback Evaluation") return item.reason.toLowerCase().includes("fallback");
    return true;
  });

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">Review Queue</h2>
        <p className="text-xs text-text-secondary">Manage and resolve high disagreement or low confidence model evaluations.</p>
      </div>

      {/* Filter Tabs */}
      <div className="flex border-b border-border text-xs font-semibold select-none">
        {["All", "Low Confidence", "Model Disagreement", "Fallback Evaluation"].map((filter) => (
          <button
            key={filter}
            onClick={() => setActiveFilter(filter)}
            className={`py-3 px-4 border-b-2 font-medium transition-colors ${
              activeFilter === filter
                ? "border-primary text-primary"
                : "border-transparent text-text-secondary hover:text-text-primary"
            }`}
          >
            {filter}
          </button>
        ))}
      </div>

      {/* Grid List */}
      <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
        {loading ? (
          <div className="flex flex-col gap-3 py-6">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="h-12 bg-surface-elevated rounded border border-border shimmer"></div>
            ))}
          </div>
        ) : filteredList.length === 0 ? (
          <div className="py-16 text-center border border-dashed border-border rounded-lg flex flex-col items-center justify-center gap-2 select-none">
            <CheckCircleIcon className="w-8 h-8 text-success" />
            <div className="text-sm font-semibold text-text-primary">Review Queue Clear</div>
            <div className="text-xs text-text-secondary">All evaluations are resolved or meet confidence thresholds.</div>
          </div>
        ) : (
          <div className="overflow-x-auto w-full">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-border text-text-secondary text-[10px] font-semibold uppercase tracking-wider">
                  <th className="py-2.5">Evaluation ID</th>
                  <th>Failure ID</th>
                  <th className="text-center">Confidence</th>
                  <th className="text-center">Disagreement Delta</th>
                  <th>Trigger Reason</th>
                  <th>Status</th>
                  <th className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40 text-text-secondary">
                {filteredList.map((item) => (
                  <tr
                    key={item.evaluationId}
                    className="hover:bg-surface-elevated/20 text-text-secondary hover:text-text-primary transition-colors"
                  >
                    <td className="py-3.5 font-mono font-semibold text-text-primary">{item.evaluationId}</td>
                    <td className="font-mono">{item.failureId}</td>
                    <td className="text-center font-mono font-semibold">{item.confidence}</td>
                    <td className="text-center font-mono text-danger font-semibold">
                      {item.disagreement} pts
                    </td>
                    <td>
                      <span className="flex items-center gap-1.5 text-text-secondary">
                        <AlertTriangle className="w-3.5 h-3.5 text-warning shrink-0" />
                        <span>{item.reason}</span>
                      </span>
                    </td>
                    <td>
                      <span className="px-2 py-0.5 rounded text-[9px] font-bold border border-warning/20 bg-warning/5 text-warning uppercase">
                        {item.status}
                      </span>
                    </td>
                    <td className="text-right">
                      <button
                        onClick={() => openReviewDrawer(item.failureId, item.evaluationId)}
                        className="py-1 px-2.5 bg-primary text-text-primary font-semibold rounded text-[10px] hover:bg-primary/95 transition-colors inline-flex items-center gap-1 shadow-sm"
                      >
                        <Eye className="w-3 h-3" />
                        Review
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );

  function CheckCircleIcon(props: any) {
    return (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
        strokeWidth={1.5}
        stroke="currentColor"
        {...props}
      >
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    );
  }
};
