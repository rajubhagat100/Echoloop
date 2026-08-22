import React, { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { useStore } from "../store/useStore";
import { TraceabilityHeader } from "../components/TraceabilityHeader";
import { ScenarioDiff } from "../components/ScenarioDiff";
import { Sliders, Play, Settings } from "lucide-react";

export const DigitalTwinDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { addToast } = useStore();

  const [loading, setLoading] = useState(true);
  const [twin, setTwin] = useState<any>(null);
  const [selectedVarId, setSelectedVarId] = useState<string>("");


  useEffect(() => {
    setLoading(true);
    api.getDigitalTwin(id || "")
      .then(res => {
        setTwin(res);
        if (res.variations?.length > 0) {
          setSelectedVarId(res.variations[0].id);
        }
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load digital twin details.");
      });
  }, [id]);

  if (loading || !twin) {
    return (
      <div className="flex flex-col gap-6 w-full animate-pulse">
        <div className="h-10 bg-surface-elevated rounded border border-border"></div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[400px]">
          <div className="lg:col-span-2 bg-surface-elevated rounded border border-border"></div>
          <div className="bg-surface-elevated rounded border border-border"></div>
        </div>
      </div>
    );
  }

  const activeVariation = twin.variations && twin.variations.length > 0 ? (twin.variations.find((v: any) => v.id === selectedVarId) || twin.variations[0]) : null;

  const handleCreateReplay = () => {
    addToast("success", `Scenario variation loaded. Preparing Replay console.`);
    navigate(`/replays/${twin.failureId}?var=${selectedVarId}`);
  };

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Traceability Header */}
      <TraceabilityHeader
        fcId={twin.failureId}
        dtId={twin.id}
        activeId="DT"
      />

      {/* Header Info */}
      <div className="flex justify-between items-center select-none">
        <div>
          <span className="text-[10px] font-bold font-mono tracking-wider px-2 py-0.5 rounded bg-surface-elevated border border-border">
            TWIN CONFIG {twin.id}
          </span>
          <h2 className="text-xl font-bold text-text-primary mt-2 tracking-tight">Digital Twin Scenario Workspace</h2>
        </div>
        <button
          onClick={handleCreateReplay}
          className="flex items-center gap-2 py-2 px-4 bg-primary text-text-primary text-xs font-semibold rounded hover:bg-primary/95 transition-colors shadow-lg shadow-primary/20"
        >
          <Play className="w-3.5 h-3.5 fill-current" />
          Create Replay Console
        </button>
      </div>

      {/* Split grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Left Side: Variables and Diff Comparison */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          {/* Baseline config variables */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2.5 flex items-center gap-2">
              <Settings className="w-4 h-4 text-primary" />
              Original Scenario Baseline Parameters
            </h4>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
              {Object.entries(twin.originalState).map(([key, val]) => (
                <div key={key} className="p-2.5 bg-surface-elevated border border-border rounded">
                  <span className="text-text-secondary text-[10px] block mb-0.5">{key}</span>
                  <span className="text-text-primary font-semibold">{val as string}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Scenario Diff View */}
          {activeVariation && (
            <ScenarioDiff
              original={twin.originalState}
              variation={activeVariation.stateDiff}
            />
          )}
        </div>

        {/* Right Side: Variations Catalog list */}
        <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
          <div>
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-1.5">
              <Sliders className="w-4 h-4 text-info" />
              Adversarial Scenario Variations
            </h4>
            <p className="text-[10px] text-text-secondary mt-0.5">Select a variation to inspect diff parameter mutations.</p>
          </div>

          <div className="flex flex-col gap-2">
            {(twin.variations || []).map((v: any) => (
              <div
                key={v.id}
                onClick={() => setSelectedVarId(v.id)}
                className={`p-3 border rounded text-left cursor-pointer transition-all duration-200 ${
                  selectedVarId === v.id
                    ? "border-primary bg-primary/5 text-text-primary"
                    : "border-border hover:border-text-secondary/30 text-text-secondary bg-surface-elevated/40"
                }`}
              >
                <div className="flex justify-between items-center text-xs font-semibold">
                  <span>{v.name}</span>
                  <span className="text-[9px] font-mono opacity-60 uppercase">{v.id}</span>
                </div>
                <p className="text-[11px] opacity-75 mt-1 leading-normal">{v.description}</p>
              </div>
            ))}
            {(!twin.variations || twin.variations.length === 0) && (
              <div className="text-xs text-text-secondary italic">No variations available for this scenario.</div>
            )}
          </div>

          <button
            onClick={handleCreateReplay}
            className="flex items-center justify-center gap-2 w-full py-2 bg-primary text-text-primary text-xs font-semibold rounded hover:bg-primary/95 transition-colors shadow-lg shadow-primary/20 mt-2"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            Proceed to Replay
          </button>
        </div>
      </div>
    </div>
  );
};
