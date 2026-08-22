import React, { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { api } from "../services/api";
import type { AgentVersion } from "../types";
import { useStore } from "../store/useStore";
import { Settings, ShieldCheck, Cpu } from "lucide-react";

export const AgentDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>(); // Version ID
  const { addToast } = useStore();
  const [loading, setLoading] = useState(true);
  const [agent, setAgent] = useState<AgentVersion | null>(null);


  useEffect(() => {
    setLoading(true);
    api.getAgentVersion(id || "")
      .then(res => {
        setAgent(res);
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load agent details.");
      });
  }, [id]);

  if (loading || !agent) {
    return (
      <div className="flex flex-col gap-6 w-full animate-pulse">
        <div className="h-10 bg-surface-elevated rounded border border-border"></div>
        <div className="h-96 bg-surface-elevated rounded border border-border"></div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div className="flex justify-between items-center select-none">
        <div>
          <span className="text-[10px] font-bold font-mono tracking-wider px-2 py-0.5 rounded bg-surface-elevated border border-border">
            AGENT REGISTRY
          </span>
          <h2 className="text-xl font-bold text-text-primary mt-2 tracking-tight">
            Customer Support Agent ({agent.version})
          </h2>
        </div>
        <span className={`px-2.5 py-0.5 rounded text-xs font-bold border uppercase ${
          agent.status === "Active"
            ? "bg-success/10 border-success/30 text-success"
            : "bg-surface-elevated border-border text-text-secondary"
        }`}>
          {agent.status}
        </span>
      </div>

      {/* Grid splits */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Left Side: Parameters, Instructions & Tools */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          
          {/* System Instructions summary */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2 flex items-center gap-1.5">
              <Cpu className="w-4 h-4 text-primary" />
              Active Prompt Instructions Summary
            </h4>
            <p className="text-xs text-text-secondary leading-relaxed font-sans bg-background/50 border border-border p-3.5 rounded">
              {agent.systemInstructionsSummary || "Standard default instructions."}
            </p>
            <p className="text-[10px] text-text-secondary italic">
              * Sensitive prompt contexts, guardrail strings, and system examples are summarized for compliance.
            </p>
          </div>

          {/* Tool bindings */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2">
              Registered Backend Tool Schemas
            </h4>
            <div className="flex flex-wrap gap-2 pt-1">
              {(agent.tools || []).map(tool => (
                <span
                  key={tool}
                  className="px-3 py-1.5 bg-surface-elevated border border-border hover:border-text-secondary/20 rounded font-mono text-xs text-text-primary select-none flex items-center gap-1.5"
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-info" />
                  {tool}
                </span>
              ))}
              {(!agent.tools || agent.tools.length === 0) && (
                <div className="text-xs text-text-secondary italic">No active tool calls registered.</div>
              )}
            </div>
          </div>
        </div>

        {/* Right Side: Configuration Parameters & Statistics */}
        <div className="flex flex-col gap-6">
          {/* Parameters card */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2 flex items-center gap-1.5">
              <Settings className="w-4 h-4 text-primary" />
              Runtime Hyperparameters
            </h4>

            <div className="flex flex-col gap-2.5 text-xs font-mono">
              <div className="flex justify-between">
                <span className="text-text-secondary">AI Model Name:</span>
                <span className="text-text-primary font-sans font-semibold">{agent.model || "openai/gpt-4"}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-secondary">Temperature:</span>
                <span className="text-text-primary font-semibold">{agent.parameters?.temperature || 0.0}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-secondary">Max Tokens:</span>
                <span className="text-text-primary font-semibold">{agent.parameters?.maxTokens || 4096}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-secondary">Cost per Request:</span>
                <span className="text-text-primary font-semibold">{agent.costPerRequest || "$0.00"}</span>
              </div>
            </div>
          </div>

          {/* Reliability stats */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2 flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-success" />
              Reliability Statistics
            </h4>

            <div className="flex flex-col gap-2.5 text-xs font-mono">
              <div className="flex justify-between">
                <span className="text-text-secondary">Reliability rate:</span>
                <span className="text-success font-bold">{agent.metrics?.successRate || 100}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-secondary">Average Eval Score:</span>
                <span className="text-text-primary font-semibold">{agent.averageScore || 85}/100</span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-secondary">Regression Status:</span>
                <span className="text-info font-bold">{agent.regressionStatus || "Passing"}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
