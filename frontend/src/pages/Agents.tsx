import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import type { AgentVersion } from "../types";
import { useStore, useMockDb } from "../store/useStore";
import { Bot, ChevronRight } from "lucide-react";

export const Agents: React.FC = () => {
  const navigate = useNavigate();
  const { addToast } = useStore();
  const [loading, setLoading] = useState(true);
  const [list, setList] = useState<AgentVersion[]>([]);

  // Sync state statefully from mockDb on modifications
  const agents = useMockDb(db => db.getAgents());

  useEffect(() => {
    setLoading(true);
    api.getAgentVersions()
      .then(res => {
        setList(res);
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load agent versions.");
      });
  }, [agents]);

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">Agents Registry</h2>
        <p className="text-xs text-text-secondary">Register and configure agent system prompts, instructions, parameters, and tools.</p>
      </div>

      {/* Grid List */}
      <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
        {loading ? (
          <div className="flex flex-col gap-3 py-6">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="h-14 bg-surface-elevated rounded border border-border shimmer"></div>
            ))}
          </div>
        ) : (
          <div className="flex flex-col border border-border rounded divide-y divide-border/60">
            {list.map((agent) => (
              <div
                key={agent.version}
                onClick={() => navigate(`/agents/${agent.version}`)}
                className="p-4 hover:bg-surface-elevated/40 cursor-pointer flex justify-between items-center transition-colors text-xs"
              >
                <div className="flex items-center gap-4">
                  <Bot className="w-5 h-5 text-text-secondary" />
                  <div className="flex flex-col gap-0.5">
                    <span className="font-semibold text-text-primary">Customer Support Agent ({agent.version})</span>
                    <span className="text-[11px] text-text-secondary font-mono">Model: {agent.model}</span>
                  </div>
                </div>

                <div className="flex gap-8 items-center font-mono text-[10px]">
                  <div className="flex flex-col gap-0.5 text-right">
                    <span className="text-text-secondary font-sans">Avg Cost/Req</span>
                    <span className="text-text-primary font-bold">{agent.costPerRequest}</span>
                  </div>
                  <div className="flex flex-col gap-0.5 text-right">
                    <span className="text-text-secondary font-sans">Reliability Rate</span>
                    <span className="text-text-primary font-bold text-sm">{agent.successRate}%</span>
                  </div>

                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold border uppercase ${
                    agent.status === "Active"
                      ? "bg-success/10 border-success/30 text-success"
                      : "bg-surface-elevated border-border text-text-secondary"
                  }`}>
                    {agent.status}
                  </span>

                  <ChevronRight className="w-4 h-4 text-text-secondary" />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
