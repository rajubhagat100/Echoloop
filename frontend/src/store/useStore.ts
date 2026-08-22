import { create } from "zustand";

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
  openReviewDrawer: (callId: string, evalId?: string) => void;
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
      useStore.getState().addToast("error", "API Network Outage Simulation activated.");
    } else {
      useStore.getState().addToast("success", "API Connection restored.");
    }
    return { isNetworkDown: nextVal };
  }),

  toggleModelBFailure: () => set((state) => {
    const nextVal = !state.isModelBFailing;
    if (nextVal) {
      useStore.getState().addToast("error", "Model B (Independent Judge) entered outage mode. Fallback activated.");
    } else {
      useStore.getState().addToast("success", "Model B services recovered. Re-routing requests to main judge.");
    }
    return { isModelBFailing: nextVal };
  }),

  setSidebarCollapsed: (collapsed) => set({ sidebarCollapsed: collapsed }),
  setCommandPaletteOpen: (open) => set({ commandPaletteOpen: open }),
  
  openReviewDrawer: (callId, evalId) => set({ activeReviewCallId: callId, activeReviewEvalId: evalId || null }),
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

