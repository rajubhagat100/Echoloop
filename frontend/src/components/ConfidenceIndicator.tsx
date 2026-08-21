import React from "react";

interface ConfidenceIndicatorProps {
  confidence: number;
  size?: "sm" | "md";
}

export const ConfidenceIndicator: React.FC<ConfidenceIndicatorProps> = ({
  confidence,
  size = "md"
}) => {
  const percentage = Math.round(confidence * 100);
  
  let colorClass = "text-success bg-success/15 border-success/20";
  let barColor = "bg-success";
  let label = "High Confidence";

  if (confidence < 0.5) {
    colorClass = "text-danger bg-danger/15 border-danger/20";
    barColor = "bg-danger";
    label = "Low Confidence";
  } else if (confidence < 0.75) {
    colorClass = "text-warning bg-warning/15 border-warning/20";
    barColor = "bg-warning";
    label = "Medium Confidence";
  }

  const heightClass = size === "sm" ? "h-1" : "h-1.5";

  return (
    <div className="flex flex-col gap-1.5 w-full">
      <div className="flex justify-between items-center text-xs">
        <span className="text-text-secondary font-medium">Confidence Score</span>
        <span className={`px-2 py-0.5 rounded border text-[10px] font-semibold tracking-wide uppercase ${colorClass}`}>
          {label} ({percentage}%)
        </span>
      </div>
      <div className={`w-full bg-surface-elevated rounded-full overflow-hidden border border-border/40 ${heightClass}`}>
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
};
