import React from "react";
import { useStore } from "../store/useStore";
import { X, CheckCircle, AlertTriangle, AlertCircle, Info } from "lucide-react";

export const Toast: React.FC = () => {
  const { toasts, removeToast } = useStore();

  if (toasts.length === 0) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-md w-full">
      {toasts.map((toast) => {
        let Icon = Info;
        let bgClass = "bg-surface border-border text-text-primary";
        let iconClass = "text-info";

        if (toast.type === "success") {
          Icon = CheckCircle;
          bgClass = "bg-surface-elevated border-success/30 text-text-primary";
          iconClass = "text-success";
        } else if (toast.type === "warning") {
          Icon = AlertTriangle;
          bgClass = "bg-surface-elevated border-warning/30 text-text-primary";
          iconClass = "text-warning";
        } else if (toast.type === "error") {
          Icon = AlertCircle;
          bgClass = "bg-surface-elevated border-danger/30 text-text-primary";
          iconClass = "text-danger";
        }

        return (
          <div
            key={toast.id}
            className={`flex items-start gap-3 p-4 rounded border shadow-xl ${bgClass} transition-all duration-300 animate-slide-in`}
          >
            <Icon className={`w-5 h-5 mt-0.5 flex-shrink-0 ${iconClass}`} />
            <div className="flex-1 text-sm">{toast.message}</div>
            <button
              onClick={() => removeToast(toast.id)}
              className="text-text-secondary hover:text-text-primary transition-colors flex-shrink-0"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        );
      })}
    </div>
  );
};
