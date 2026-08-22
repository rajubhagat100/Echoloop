import React, { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useStore } from "../store/useStore";
import { CommandPalette } from "./CommandPalette";
import { HumanReviewDrawer } from "./HumanReviewDrawer";
import { Toast } from "./Toast";
import { DemoConsole } from "./DemoConsole";
import {
  LayoutDashboard,
  AlertTriangle,
  Terminal,
  Activity,
  Award,
  FlaskConical,
  Bot,
  Layers,
  Settings,
  Bell,
  Search,
  Menu,
  ChevronDown
} from "lucide-react";

interface AppShellProps {
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({ children }) => {
  const location = useLocation();
  const {
    sidebarCollapsed,
    setSidebarCollapsed,
    setCommandPaletteOpen,
    isModelBFailing,
    isNetworkDown
  } = useStore();

  const [notifOpen, setNotifOpen] = useState(false);
  const [healthPanelOpen, setHealthPanelOpen] = useState(false);
  const [demoConsoleOpen, setDemoConsoleOpen] = useState(false);

  const notifications = [
    { id: "1", type: "info", message: "System online.", timestamp: "Just now", read: true }
  ];
  const unreadNotifs = notifications.filter(n => !n.read).length;
  const systemHealth = {
    services: [
      { name: "Model A (Scenario Gen)", status: "Operational" },
      { name: "Voice Agent Generator", status: "Operational" },
      { name: "Model B (Independent Judge)", status: isModelBFailing ? "Outage" : "Operational" },
      { name: "Database Engine", status: isNetworkDown ? "Degraded" : "Operational" },
      { name: "Evaluation Engine", status: isNetworkDown ? "Degraded" : "Operational" }
    ]
  };

  const navItems = [
    { label: "Overview", path: "/", icon: LayoutDashboard },
    { label: "Failed Calls", path: "/failed-calls", icon: AlertTriangle },
    { label: "Pipeline Runs", path: "/pipeline-runs", icon: Terminal },
    { label: "Evaluations", path: "/evaluations", icon: Award },
    { label: "Regression", path: "/regression", icon: Activity },
    { label: "Test Suite", path: "/test-suite", icon: FlaskConical },
    { label: "Agents", path: "/agents", icon: Bot },
    { label: "Digital Twins", path: "/digital-twins", icon: Layers },
    { label: "Review Queue", path: "/review-queue", icon: AlertTriangle }
  ];

  // Helper to check active route
  const isPathActive = (path: string) => {
    if (path === "/") {
      return location.hash === "" || location.hash === "#/" || location.hash.startsWith("#/overview");
    }
    return location.hash.startsWith(`#${path}`);
  };

  const getBreadcrumbs = () => {
    const hash = location.hash.replace("#", "");
    const parts = hash.split("/").filter(Boolean);
    if (parts.length === 0) return ["Overview"];
    
    return ["EchoLoop", ...parts.map(p => {
      // Capitalize and format ID names
      if (p.startsWith("FC-") || p.startsWith("PR-") || p.startsWith("DT-") || p.startsWith("EV-") || p.startsWith("RP-")) {
        return p;
      }
      return p.replace("-", " ").replace(/\b\w/g, c => c.toUpperCase());
    })];
  };

  const breadcrumbs = getBreadcrumbs();

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-background text-text-primary">
      {/* Sidebar */}
      <aside className={`flex flex-col border-r border-border bg-surface select-none transition-all duration-300 ${
        sidebarCollapsed ? "w-16" : "w-64"
      } shrink-0`}>
        {/* Sidebar Header */}
        <div className="flex h-14 items-center justify-between px-4 border-b border-border">
          <Link to="/" className="flex items-center gap-2 overflow-hidden">
            <div className="w-6 h-6 rounded flex items-center justify-center bg-primary text-text-primary shrink-0 font-bold font-mono text-sm tracking-tighter">
              EL
            </div>
            {!sidebarCollapsed && (
              <div className="flex flex-col select-none">
                <span className="font-semibold text-sm tracking-tight text-text-primary">EchoLoop</span>
                <span className="text-[9px] text-text-secondary -mt-1 font-mono tracking-tighter uppercase">Failure Obs.</span>
              </div>
            )}
          </Link>
          <button
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="p-1 rounded hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition-colors"
          >
            <Menu className="w-4 h-4" />
          </button>
        </div>

        {/* Sidebar Nav */}
        <nav className="flex-1 overflow-y-auto p-3 flex flex-col gap-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = isPathActive(item.path);
            return (
              <Link
                key={item.label}
                to={item.path}
                className={`flex items-center gap-3 py-2 px-3 rounded text-sm transition-all ${
                  active
                    ? "bg-primary/10 border border-primary/20 text-primary font-medium shadow-sm"
                    : "border border-transparent text-text-secondary hover:text-text-primary hover:bg-surface-elevated/40"
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${active ? "text-primary" : ""}`} />
                {!sidebarCollapsed && <span>{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        {/* Sidebar Footer */}
        <div className="p-3 border-t border-border bg-surface-elevated/20 flex flex-col gap-1">
          <Link
            to="/settings"
            className={`flex items-center gap-3 py-2 px-3 rounded text-sm transition-all ${
              isPathActive("/settings")
                ? "bg-primary/10 text-primary border border-primary/20 font-medium"
                : "border border-transparent text-text-secondary hover:text-text-primary hover:bg-surface-elevated/40"
            }`}
          >
            <Settings className="w-4 h-4 shrink-0" />
            {!sidebarCollapsed && <span>Settings</span>}
          </Link>
        </div>
      </aside>

      {/* Main Panel Content Area */}
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Top Header */}
        <header className="flex h-14 items-center justify-between border-b border-border bg-surface px-6 select-none relative z-20">
          {/* Breadcrumbs */}
          <div className="flex items-center gap-1.5 text-xs text-text-secondary">
            {breadcrumbs.map((crumb, idx) => (
              <React.Fragment key={crumb}>
                {idx > 0 && <span className="opacity-50">/</span>}
                <span className={idx === breadcrumbs.length - 1 ? "text-text-primary font-medium" : ""}>
                  {crumb}
                </span>
              </React.Fragment>
            ))}
          </div>

          {/* Right Header Navigation controls */}
          <div className="flex items-center gap-4">
            {/* Global Search trigger */}
            <button
              onClick={() => setCommandPaletteOpen(true)}
              className="flex items-center gap-2 py-1.5 px-3 bg-surface-elevated hover:bg-border border border-border text-xs rounded text-text-secondary hover:text-text-primary transition-colors cursor-pointer"
            >
              <Search className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Search platform</span>
              <kbd className="text-[10px] text-text-secondary bg-background px-1.5 py-0.5 rounded font-mono font-bold">
                Ctrl K
              </kbd>
            </button>

            {/* Health Indicator Dropdown */}
            <div className="relative">
              <button
                onClick={() => {
                  setHealthPanelOpen(!healthPanelOpen);
                  setNotifOpen(false);
                }}
                className={`flex items-center gap-1.5 py-1 px-2.5 rounded text-xs border transition-colors ${
                  isModelBFailing || isNetworkDown
                    ? "bg-warning/10 border-warning/30 text-warning"
                    : "bg-success/5 border-success/30 text-success"
                }`}
              >
                <div className={`w-1.5 h-1.5 rounded-full ${
                  isModelBFailing || isNetworkDown ? "bg-warning animate-pulse" : "bg-success"
                }`} />
                <span>{isModelBFailing || isNetworkDown ? "Degraded" : "Operational"}</span>
                <ChevronDown className="w-3 h-3 opacity-60" />
              </button>

              {healthPanelOpen && (
                <div className="absolute right-0 mt-2 w-64 rounded-md border border-border bg-surface shadow-2xl p-4 flex flex-col gap-3">
                  <div className="flex justify-between items-center pb-2 border-b border-border">
                    <span className="font-semibold text-xs text-text-primary">System Health</span>
                    <button
                      onClick={() => setDemoConsoleOpen(true)}
                      className="text-[10px] text-primary hover:underline font-semibold"
                    >
                      Open Demo Console
                    </button>
                  </div>
                  <div className="flex flex-col gap-2">
                    {systemHealth.services.map((srv) => (
                      <div key={srv.name} className="flex justify-between items-center text-xs">
                        <span className="text-text-secondary">{srv.name}</span>
                        <span className={`font-mono text-[10px] font-bold ${
                          srv.status === "Operational"
                            ? "text-success"
                            : srv.status === "Degraded"
                            ? "text-warning"
                            : "text-danger"
                        }`}>
                          {srv.status === "Operational" ? "✓ OK" : srv.status === "Degraded" ? "⚠ WARNING" : "✕ OFFLINE"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Environment Badge */}
            <div className="hidden sm:flex text-[10px] uppercase font-mono font-bold px-2 py-0.5 rounded bg-surface-elevated border border-border text-text-secondary select-none">
              Env: <span className="text-primary ml-0.5">Demo</span>
            </div>

            {/* Notification Bell Dropdown */}
            <div className="relative">
              <button
                onClick={() => {
                  setNotifOpen(!notifOpen);
                  setHealthPanelOpen(false);
                }}
                className="p-1.5 rounded hover:bg-surface-elevated text-text-secondary hover:text-text-primary transition-colors relative"
              >
                <Bell className="w-4 h-4" />
                {unreadNotifs > 0 && (
                  <span className="absolute top-0 right-0 w-2 h-2 bg-danger rounded-full" />
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-md border border-border bg-surface shadow-2xl overflow-hidden flex flex-col max-h-96">
                  <div className="p-3 border-b border-border bg-surface-elevated/40 flex justify-between items-center">
                    <span className="font-semibold text-xs text-text-primary">System Notifications</span>
                    <button
                      onClick={() => {}}
                      className="text-[10px] text-primary hover:underline font-semibold"
                    >
                      Mark all read
                    </button>
                  </div>
                  <div className="overflow-y-auto flex-1 p-2 divide-y divide-border/40">
                    {notifications.length === 0 ? (
                      <div className="py-8 text-center text-xs text-text-secondary font-sans">
                        No notifications.
                      </div>
                    ) : (
                      notifications.map((notif) => (
                        <div key={notif.id} className={`p-2.5 text-xs ${notif.read ? "opacity-60" : "font-medium"}`}>
                          <div className="flex justify-between items-start gap-2">
                            <span className={
                              notif.type === "error"
                                ? "text-danger"
                                : notif.type === "warning"
                                ? "text-warning"
                                : notif.type === "success"
                                ? "text-success"
                                : "text-text-primary"
                            }>
                              {notif.message}
                            </span>
                            <span className="text-[9px] text-text-secondary font-mono flex-shrink-0">
                              {notif.timestamp}
                            </span>
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Profile Avatar */}
            <div className="w-7 h-7 rounded-full bg-surface-elevated border border-border flex items-center justify-center text-text-primary font-mono text-xs font-bold shrink-0">
              EL
            </div>
          </div>
        </header>

        {/* Content Container */}
        <main className="flex-1 overflow-y-auto bg-background p-6">
          {children}
        </main>
      </div>

      {/* Global Dialogues / Drawer modules */}
      <CommandPalette />
      <HumanReviewDrawer />
      <Toast />
      <DemoConsole isOpen={demoConsoleOpen} onClose={() => setDemoConsoleOpen(false)} />
    </div>
  );
};
