import React from "react";
import { Link } from "react-router-dom";
import { ChevronRight } from "lucide-react";

interface TraceabilityHeaderProps {
  fcId: string;
  prId?: string;
  dtId?: string;
  rpId?: string;
  evId?: string;
  rcId?: string;
  activeId: string;
}

export const TraceabilityHeader: React.FC<TraceabilityHeaderProps> = ({
  fcId,
  prId,
  dtId,
  rpId,
  evId,
  rcId,
  activeId
}) => {
  const steps = [
    { label: "Failed Call", id: fcId, path: `/failed-calls/${fcId}`, prefix: "FC" },
    ...(prId ? [{ label: "Pipeline Run", id: prId, path: `/pipeline-runs/${prId}`, prefix: "PR" }] : []),
    ...(dtId ? [{ label: "Digital Twin", id: dtId, path: `/digital-twins/${dtId}`, prefix: "DT" }] : []),
    ...(rpId ? [{ label: "Replay", id: rpId, path: `/replays/${fcId}`, prefix: "RP" }] : []),
    ...(evId ? [{ label: "Evaluation", id: evId, path: `/evaluations/${evId}`, prefix: "EV" }] : []),
    ...(rcId ? [{ label: "Regression", id: rcId, path: `/regression`, prefix: "RC" }] : [])
  ];

  return (
    <div className="flex flex-col gap-1.5 p-3 px-4 bg-surface border border-border rounded-md mb-6">
      <div className="text-[10px] font-semibold text-text-secondary uppercase tracking-widest">
        Traceability Chain
      </div>
      <div className="flex items-center flex-wrap gap-2 text-xs">
        {steps.map((step, index) => {
          const isActive = activeId.startsWith(step.prefix);
          return (
            <React.Fragment key={step.label}>
              {index > 0 && <ChevronRight className="w-3.5 h-3.5 text-text-secondary/50" />}
              <Link
                to={step.path}
                className={`flex items-center gap-1.5 py-1 px-2.5 rounded transition-all ${
                  isActive
                    ? "bg-primary/10 border border-primary text-primary font-medium shadow-sm"
                    : "bg-surface-elevated border border-border hover:border-text-secondary/30 text-text-secondary hover:text-text-primary"
                }`}
              >
                <span className="opacity-60 text-[10px] font-mono tracking-wider font-bold">
                  {step.prefix}
                </span>
                <span className="font-mono text-xs">{step.id}</span>
                <span className="text-[10px] opacity-75 font-sans hidden sm:inline">
                  ({step.label})
                </span>
              </Link>
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
};
