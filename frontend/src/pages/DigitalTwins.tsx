import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { useStore, useMockDb } from "../store/useStore";
import { Layers, ChevronRight } from "lucide-react";

export const DigitalTwins: React.FC = () => {
  const navigate = useNavigate();
  const { addToast } = useStore();
  
  // Sync state statefully from mockDb
  const calls = useMockDb(db => db.getCalls());
  const [list, setList] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.getDigitalTwins()
      .then(res => {
        setList(res);
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load digital twins.");
      });
  }, [calls]);

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">Digital Twins</h2>
        <p className="text-xs text-text-secondary">Explore reproducible scenario variables generated from failed calls to test boundary states.</p>
      </div>

      {/* Grid */}
      <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
        {loading ? (
          <div className="flex flex-col gap-3 py-6">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="h-14 bg-surface-elevated rounded border border-border shimmer"></div>
            ))}
          </div>
        ) : (
          <div className="flex flex-col border border-border rounded divide-y divide-border/60">
            {list.map((twin) => (
              <div
                key={twin.id}
                onClick={() => navigate(`/digital-twins/${twin.id}`)}
                className="p-4 hover:bg-surface-elevated/40 cursor-pointer flex justify-between items-center transition-colors text-xs"
              >
                <div className="flex items-center gap-4">
                  <Layers className="w-5 h-5 text-text-secondary" />
                  <div className="flex flex-col gap-0.5">
                    <span className="font-mono font-semibold text-text-primary">{twin.id}</span>
                    <span className="text-[11px] text-text-secondary">Baseline Reference Call: {twin.failureId}</span>
                  </div>
                </div>

                <div className="flex gap-8 items-center font-mono text-[10px]">
                  <div className="flex flex-col gap-0.5 text-right">
                    <span className="text-text-secondary font-sans">Baseline Variables</span>
                    <span className="text-text-primary font-bold">{Object.keys(twin.originalState).length} keys</span>
                  </div>
                  <div className="flex flex-col gap-0.5 text-right">
                    <span className="text-text-secondary font-sans">Adversarial Variations</span>
                    <span className="text-text-primary font-bold">{twin.variationsCount} variations</span>
                  </div>
                  <span className="text-primary hover:underline font-sans font-semibold flex items-center gap-0.5">
                    Configure <ChevronRight className="w-3.5 h-3.5" />
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
