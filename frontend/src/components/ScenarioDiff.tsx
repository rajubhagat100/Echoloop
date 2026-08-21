import React from "react";
import { ArrowRight, Info } from "lucide-react";

interface ScenarioDiffProps {
  original: Record<string, string>;
  variation: Record<string, string>;
}

export const ScenarioDiff: React.FC<ScenarioDiffProps> = ({ original, variation }) => {
  // Combine all keys to ensure we list all properties
  const allKeys = Array.from(new Set([...Object.keys(original), ...Object.keys(variation)]));

  return (
    <div className="flex flex-col gap-3 bg-surface border border-border rounded-lg p-4">
      <div className="flex items-center gap-2 border-b border-border pb-2.5">
        <Info className="w-4 h-4 text-info" />
        <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider">
          Scenario Adversarial Diff Viewer
        </h4>
      </div>

      <div className="flex flex-col border border-border rounded overflow-hidden">
        {/* Table Header */}
        <div className="grid grid-cols-3 bg-surface-elevated text-[11px] font-semibold text-text-secondary border-b border-border p-2 px-3">
          <div>VARIABLE</div>
          <div>ORIGINAL CALL</div>
          <div>ADVERSARIAL VARIANT</div>
        </div>

        {/* Table Rows */}
        <div className="flex flex-col divide-y divide-border/60">
          {allKeys.map((key) => {
            const origVal = original[key] || "—";
            const varVal = variation[key];
            const hasChanged = varVal !== undefined && varVal !== origVal;
            const finalVal = varVal !== undefined ? varVal : origVal;

            return (
              <div
                key={key}
                className={`grid grid-cols-3 p-2.5 px-3 text-xs font-mono transition-colors ${
                  hasChanged ? "bg-warning/5" : "hover:bg-surface-elevated/40"
                }`}
              >
                <div className="text-text-secondary font-sans font-medium self-center">{key}</div>
                <div className="text-text-primary self-center">{origVal}</div>
                <div className="flex items-center gap-2 self-center">
                  {hasChanged ? (
                    <>
                      <ArrowRight className="w-3.5 h-3.5 text-warning flex-shrink-0" />
                      <span className="text-warning font-semibold bg-warning/10 px-1.5 py-0.5 rounded border border-warning/20">
                        {finalVal}
                      </span>
                    </>
                  ) : (
                    <span className="text-text-secondary opacity-75">{origVal}</span>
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
