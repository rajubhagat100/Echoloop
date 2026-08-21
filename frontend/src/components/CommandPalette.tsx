import React, { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { useStore } from "../store/useStore";
import { Search, Terminal, AlertTriangle, Play, HelpCircle, Activity } from "lucide-react";

export const CommandPalette: React.FC = () => {
  const { commandPaletteOpen, setCommandPaletteOpen, toggleNetworkFailure, toggleModelBFailure, addToast } = useStore();
  const [search, setSearch] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);
  const navigate = useNavigate();
  const containerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Toggle Command Palette with Ctrl+K
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        setCommandPaletteOpen(!commandPaletteOpen);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [commandPaletteOpen, setCommandPaletteOpen]);

  // Focus input when opened
  useEffect(() => {
    if (commandPaletteOpen) {
      setSearch("");
      setSelectedIndex(0);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [commandPaletteOpen]);

  // Handle clicking outside
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setCommandPaletteOpen(false);
      }
    };
    if (commandPaletteOpen) {
      document.addEventListener("mousedown", handleClickOutside);
    }
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [commandPaletteOpen, setCommandPaletteOpen]);

  if (!commandPaletteOpen) return null;

  // Search list options
  const defaultCommands = [
    { category: "Navigation", label: "Go to Dashboard / Overview", action: () => navigate("/"), icon: Activity },
    { category: "Navigation", label: "Go to Failed Calls", action: () => navigate("/failed-calls"), icon: AlertTriangle },
    { category: "Navigation", label: "Go to Pipeline Runs", action: () => navigate("/pipeline-runs"), icon: Terminal },
    { category: "Navigation", label: "Go to Evaluations", action: () => navigate("/evaluations"), icon: HelpCircle },
    { category: "Navigation", label: "Go to Regression Memory", action: () => navigate("/regression"), icon: Activity },
    { category: "Navigation", label: "Go to Test Suite Panel", action: () => navigate("/test-suite"), icon: Terminal },
    { category: "Navigation", label: "Go to Agents Registry", action: () => navigate("/agents"), icon: Activity },
    { category: "Navigation", label: "Go to Review Queue", action: () => navigate("/review-queue"), icon: AlertTriangle },
    { category: "Simulation", label: "Simulate Model B Judge Failure / Recovery", action: () => { toggleModelBFailure(); setCommandPaletteOpen(false); }, icon: ShieldAlertIcon },
    { category: "Simulation", label: "Simulate API Network Failure / Restore", action: () => { toggleNetworkFailure(); setCommandPaletteOpen(false); }, icon: WifiOffIcon },
    { category: "Execution", label: "Run Test Suite stateful runner", action: () => { navigate("/test-suite"); setCommandPaletteOpen(false); addToast("info", "Starting test run from Command Palette."); }, icon: Play }
  ];

  // ShieldAlertIcon helper
  function ShieldAlertIcon(props: any) {
    return <AlertTriangle className="text-danger" {...props} />;
  }
  // WifiOffIcon helper
  function WifiOffIcon(props: any) {
    return <Search className="text-warning" {...props} />;
  }

  // Filter commands by search text
  const filtered = defaultCommands.filter(
    cmd => cmd.label.toLowerCase().includes(search.toLowerCase()) ||
           cmd.category.toLowerCase().includes(search.toLowerCase())
  );

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setSelectedIndex(prev => (prev + 1) % filtered.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setSelectedIndex(prev => (prev - 1 + filtered.length) % filtered.length);
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (filtered[selectedIndex]) {
        filtered[selectedIndex].action();
        setCommandPaletteOpen(false);
      }
    } else if (e.key === "Escape") {
      e.preventDefault();
      setCommandPaletteOpen(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-24 bg-black/40 backdrop-blur-sm p-4">
      <div
        ref={containerRef}
        className="w-full max-w-lg bg-surface border border-border rounded-lg shadow-2xl flex flex-col overflow-hidden max-h-[420px] animate-scale-in"
      >
        {/* Search Input */}
        <div className="flex items-center gap-3 px-4 border-b border-border py-3">
          <Search className="w-4 h-4 text-text-secondary flex-shrink-0" />
          <input
            ref={inputRef}
            type="text"
            placeholder="Type a command or search platform..."
            className="flex-1 bg-transparent border-none outline-none text-sm text-text-primary placeholder:text-text-secondary font-sans"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setSelectedIndex(0);
            }}
            onKeyDown={handleKeyDown}
          />
          <kbd className="hidden sm:inline-block text-[10px] text-text-secondary bg-surface-elevated border border-border px-1.5 py-0.5 rounded font-mono font-bold">
            ESC
          </kbd>
        </div>

        {/* Command List */}
        <div className="overflow-y-auto flex-1 p-2 divide-y divide-border/20">
          {filtered.length === 0 ? (
            <div className="py-8 text-center text-xs text-text-secondary font-sans">
              No command paths match "{search}"
            </div>
          ) : (
            filtered.map((cmd, index) => {
              const isSelected = index === selectedIndex;
              const Icon = cmd.icon;
              return (
                <button
                  key={cmd.label}
                  onClick={() => {
                    cmd.action();
                    setCommandPaletteOpen(false);
                  }}
                  className={`w-full flex items-center justify-between p-2.5 rounded text-left transition-colors ${
                    isSelected ? "bg-surface-elevated text-text-primary" : "text-text-secondary hover:text-text-primary hover:bg-surface-elevated/40"
                  }`}
                  onMouseEnter={() => setSelectedIndex(index)}
                >
                  <div className="flex items-center gap-3 text-xs font-medium">
                    <Icon className="w-4 h-4 text-text-secondary" />
                    <span>{cmd.label}</span>
                  </div>
                  <span className="text-[9px] uppercase font-mono px-2 py-0.5 rounded bg-black/20 text-text-secondary">
                    {cmd.category}
                  </span>
                </button>
              );
            })
          )}
        </div>
        
        {/* Footer shortcuts */}
        <div className="p-2 border-t border-border bg-surface-elevated/40 flex justify-between items-center text-[10px] text-text-secondary px-4">
          <span>Search directories, runs, metrics, and failures</span>
          <div className="flex gap-2">
            <span>↑↓ Navigate</span>
            <span>↵ Select</span>
          </div>
        </div>
      </div>
    </div>
  );
};
