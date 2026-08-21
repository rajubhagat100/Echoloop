import { create } from "zustand";
import { useState, useEffect } from "react";
import { mockDb } from "../services/mockDb";

// Global UI states managed by Zustand
interface UIState {
  isNetworkDown: boolean;
  isModelBFailing: boolean;
  sidebarCollapsed: boolean;
  commandPaletteOpen: boolean;
  activeReviewCallId: string | null;
  activeReviewEvalId: string | null;
  toasts: Array<{ id: string; type: "info" | "success" | "warning" | "error"; message: string }>;
  
  toggleNetworkFailure: () => void;
  toggleModelBFailure: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  setCommandPaletteOpen: (open: boolean) => void;
  openReviewDrawer: (callId: string, evalId: string) => void;
  closeReviewDrawer: () => void;
  addToast: (type: "info" | "success" | "warning" | "error", message: string) => void;
  removeToast: (id: string) => void;
}

export const useStore = create<UIState>((set) => ({
  isNetworkDown: false,
  isModelBFailing: false,
  sidebarCollapsed: false,
  commandPaletteOpen: false,
  activeReviewCallId: null,
  activeReviewEvalId: null,
  toasts: [],

  toggleNetworkFailure: () => set((state) => {
    const nextVal = !state.isNetworkDown;
    if (nextVal) {
      mockDb.addNotification("error", "API Network Outage Simulation activated.");
      mockDb.setSystemHealth("Degraded", [
        { name: "Model A (Scenario Gen)", status: "Operational" },
        { name: "Voice Agent Generator", status: "Operational" },
        { name: "Model B (Independent Judge)", status: "Operational" },
        { name: "Database Engine", status: "Degraded" },
        { name: "Evaluation Engine", status: "Degraded" }
      ]);
    } else {
      mockDb.addNotification("success", "API Connection restored.");
      mockDb.setSystemHealth("Operational");
    }
    return { isNetworkDown: nextVal };
  }),

  toggleModelBFailure: () => set((state) => {
    const nextVal = !state.isModelBFailing;
    if (nextVal) {
      mockDb.addNotification("error", "Model B (Independent Judge) entered outage mode. Fallback activated.");
      mockDb.setSystemHealth("Degraded", [
        { name: "Model A (Scenario Gen)", status: "Operational" },
        { name: "Voice Agent Generator", status: "Operational" },
        { name: "Model B (Independent Judge)", status: "Outage" },
        { name: "Database Engine", status: "Operational" },
        { name: "Evaluation Engine", status: "Operational" }
      ]);
    } else {
      mockDb.addNotification("success", "Model B services recovered. Re-routing requests to main judge.");
      mockDb.setSystemHealth("Operational");
    }
    return { isModelBFailing: nextVal };
  }),

  setSidebarCollapsed: (collapsed) => set({ sidebarCollapsed: collapsed }),
  setCommandPaletteOpen: (open) => set({ commandPaletteOpen: open }),
  
  openReviewDrawer: (callId, evalId) => set({ activeReviewCallId: callId, activeReviewEvalId: evalId }),
  closeReviewDrawer: () => set({ activeReviewCallId: null, activeReviewEvalId: null }),

  addToast: (type, message) => set((state) => {
    const id = `TS-${Date.now()}-${Math.floor(Math.random() * 1000)}`;
    // Clear toast after 4s
    setTimeout(() => {
      useStore.getState().removeToast(id);
    }, 4000);
    return { toasts: [...state.toasts, { id, type, message }] };
  }),

  removeToast: (id) => set((state) => ({
    toasts: state.toasts.filter((t) => t.id !== id)
  }))
}));

// Reactive database sync hook
export function useMockDb<T>(selector: (db: typeof mockDb) => T): T {
  const [state, setState] = useState(() => selector(mockDb));

  useEffect(() => {
    const unsubscribe = mockDb.subscribe(() => {
      setState(selector(mockDb));
    });
    return unsubscribe;
  }, [selector]);

  return state;
}
