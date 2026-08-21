import React from "react";
import type { TwoModelOrchestrationData } from "../types";
import { Cpu, Mic, ShieldAlert, Award, Activity } from "lucide-react";

interface TwoModelOrchestrationProps {
  data?: TwoModelOrchestrationData;
  isModelBOffline?: boolean;
}

export const TwoModelOrchestration: React.FC<TwoModelOrchestrationProps> = ({
  data,
  isModelBOffline = false
}) => {
  // Default fallback data if none provided
  const defaults: TwoModelOrchestrationData = {
    modelA: {
      modelName: "Gemini 1.5 Pro (Model A)",
      role: "Scenario Generator",
      status: "Completed",
      latency: "1.8s",
      tokens: "1.2K",
      cost: "$0.0096",
      outputSummary: "Generated adversarial scenario variations: Customer Mood = Escalated."
    },
    voiceAgent: {
      modelName: "Echo TTS / ASR System",
      role: "Voice Agent Simulator",
      status: "Completed",
      latency: "3.2s",
      outputSummary: "Processed booking audio waveforms (00:31). ASR quality: 94%."
    },
    modelB: {
      modelName: "Gemini 1.5 Pro (Model B)",
      role: "Independent Judge",
      status: isModelBOffline ? "Failed" : "Completed",
      latency: isModelBOffline ? "0ms" : "2.1s",
      confidence: isModelBOffline ? undefined : 0.72,
      tokens: isModelBOffline ? "0" : "1.8K",
      cost: isModelBOffline ? "$0.00" : "$0.0144",
      outputSummary: isModelBOffline
        ? "Model B unavailable. Request timed out."
        : "Identified recovery loop failure. Score: 84/100."
    },
    finalEvaluation: {
      score: isModelBOffline ? 64 : 84,
      confidence: isModelBOffline ? 0.42 : 0.72
    }
  };

  const active = data || defaults;

  return (
    <div className="flex flex-col gap-4 bg-surface border border-border rounded-lg p-5">
      <div className="flex items-center justify-between border-b border-border pb-3">
        <h4 className="text-sm font-semibold text-text-primary flex items-center gap-2">
          <Activity className="w-4 h-4 text-primary" />
          Two-Model Orchestration Workflow
        </h4>
        <span className="text-[10px] bg-surface-elevated text-text-secondary px-2 py-0.5 rounded border border-border">
          Operational Live Trace
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-center">
        {/* Model A */}
        <div className="flex flex-col gap-2 p-3 bg-surface-elevated border border-border rounded">
          <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
            <Cpu className="w-4 h-4 text-primary" />
            <span>MODEL A</span>
          </div>
          <div className="text-[11px] text-text-secondary">
            Role: <span className="text-text-primary">{active.modelA.role}</span>
          </div>
          <div className="text-[11px] font-mono text-text-secondary flex flex-wrap gap-x-2">
            <span>Latency: {active.modelA.latency}</span>
            <span>Cost: {active.modelA.cost}</span>
          </div>
          <div className="mt-1 p-1.5 bg-black/20 rounded text-[10px] text-text-secondary leading-normal font-mono border border-border/40">
            {active.modelA.outputSummary}
          </div>
          <span className="text-[10px] mt-1 self-start px-2 py-0.5 rounded bg-success/10 text-success border border-success/20">
            {active.modelA.status}
          </span>
        </div>

        {/* Divider 1 */}
        <div className="hidden md:flex flex-col items-center text-text-secondary">
          <span className="text-[10px] font-mono mb-1">adversarial text</span>
          <div className="w-full h-px bg-border relative">
            <div className="absolute right-0 top-1/2 -translate-y-1/2 w-1.5 h-1.5 border-t border-r border-border rotate-45"></div>
          </div>
        </div>

        {/* Voice Agent */}
        <div className="flex flex-col gap-2 p-3 bg-surface-elevated border border-border rounded">
          <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
            <Mic className="w-4 h-4 text-info" />
            <span>VOICE AGENT</span>
          </div>
          <div className="text-[11px] text-text-secondary">
            Target: <span className="text-text-primary">TTS / ASR Pipeline</span>
          </div>
          <div className="text-[11px] font-mono text-text-secondary">
            Duration: {active.voiceAgent.latency}
          </div>
          <div className="mt-1 p-1.5 bg-black/20 rounded text-[10px] text-text-secondary leading-normal font-mono border border-border/40">
            {active.voiceAgent.outputSummary}
          </div>
          <span className="text-[10px] mt-1 self-start px-2 py-0.5 rounded bg-success/10 text-success border border-success/20">
            {active.voiceAgent.status}
          </span>
        </div>

        {/* Divider 2 */}
        <div className="hidden md:flex flex-col items-center text-text-secondary">
          <span className="text-[10px] font-mono mb-1">audio transcripts</span>
          <div className="w-full h-px bg-border relative">
            <div className="absolute right-0 top-1/2 -translate-y-1/2 w-1.5 h-1.5 border-t border-r border-border rotate-45"></div>
          </div>
        </div>

        {/* Model B */}
        <div className={`flex flex-col gap-2 p-3 bg-surface-elevated border rounded transition-colors ${
          isModelBOffline ? "border-danger bg-danger/5" : "border-border"
        }`}>
          <div className="flex items-center justify-between text-xs font-semibold text-text-primary">
            <div className="flex items-center gap-2">
              <ShieldAlert className={`w-4 h-4 ${isModelBOffline ? "text-danger animate-pulse" : "text-warning"}`} />
              <span>MODEL B</span>
            </div>
            {isModelBOffline && (
              <span className="text-[9px] px-1.5 py-0.5 rounded bg-danger text-text-primary uppercase tracking-wider animate-pulse">
                Offline
              </span>
            )}
          </div>
          <div className="text-[11px] text-text-secondary">
            Role: <span className="text-text-primary">{active.modelB.role}</span>
          </div>
          <div className="text-[11px] font-mono text-text-secondary flex flex-wrap gap-x-2">
            <span>Latency: {active.modelB.latency}</span>
            <span>Cost: {active.modelB.cost}</span>
          </div>
          <div className="mt-1 p-1.5 bg-black/20 rounded text-[10px] text-text-secondary leading-normal font-mono border border-border/40">
            {active.modelB.outputSummary}
          </div>
          {isModelBOffline ? (
            <span className="text-[10px] mt-1 self-start px-2 py-0.5 rounded bg-danger/10 text-danger border border-danger/20 font-semibold">
              FAILED
            </span>
          ) : (
            <span className="text-[10px] mt-1 self-start px-2 py-0.5 rounded bg-success/10 text-success border border-success/20">
              {active.modelB.status}
            </span>
          )}
        </div>

        {/* Divider 3 */}
        <div className="hidden md:flex flex-col items-center text-text-secondary">
          <span className="text-[10px] font-mono mb-1">judge verdict</span>
          <div className="w-full h-px bg-border relative">
            <div className="absolute right-0 top-1/2 -translate-y-1/2 w-1.5 h-1.5 border-t border-r border-border rotate-45"></div>
          </div>
        </div>

        {/* Final Evaluation Card */}
        <div className={`flex flex-col gap-2 p-3 bg-surface-elevated border rounded ${
          isModelBOffline ? "border-warning/40 bg-warning/5" : "border-primary/30 bg-primary/5"
        }`}>
          <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
            <Award className={`w-4 h-4 ${isModelBOffline ? "text-warning" : "text-primary"}`} />
            <span>VERDICT</span>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold font-mono tracking-tight text-text-primary">
              {active.finalEvaluation.score}
            </span>
            <span className="text-xs text-text-secondary font-mono">/100</span>
          </div>
          <div className="text-[10px] font-mono text-text-secondary">
            Confidence: <span className="text-text-primary">{active.finalEvaluation.confidence}</span>
          </div>
          <div className="mt-1 text-[9px] text-text-secondary leading-normal italic">
            {isModelBOffline
              ? "⚠ Degraded: Rule-based fallback evaluator computed this score."
              : "✓ Primary Evaluation: Multi-judge consensus completed."}
          </div>
        </div>
      </div>
    </div>
  );
};
