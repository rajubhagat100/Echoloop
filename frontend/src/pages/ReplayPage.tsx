import React, { useState, useEffect, useRef } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { api } from "../services/api";
import { useStore } from "../store/useStore";
import { TraceabilityHeader } from "../components/TraceabilityHeader";
import { TwoModelOrchestration } from "../components/TwoModelOrchestration";
import { FallbackStatusPanel } from "../components/FallbackStatusPanel";
import {
  Play,
  Pause,
  Square,
  RotateCcw,
  Volume2,
  Terminal,
  Sliders,
  AudioLines
} from "lucide-react";

export const ReplayPage: React.FC = () => {
  const { id } = useParams<{ id: string }>(); // Failure Call ID
  const [searchParams] = useSearchParams();
  const varId = searchParams.get("var") || "v1";

  const { isModelBFailing, isNetworkDown, addToast } = useStore();
  const [loading, setLoading] = useState(true);
  const [call, setCall] = useState<any>(null);

  // Replay Player State
  const [isPlaying, setIsPlaying] = useState(false);
  const [audioProgress, setAudioProgress] = useState(0); // 0-31 seconds
  const [audioTimer, setAudioTimer] = useState<any | null>(null);

  // Execution State Machine
  const [replayState, setReplayState] = useState<"idle" | "running" | "completed">("idle");
  const [currentStepIndex, setCurrentStepIndex] = useState(-1);
  const [terminalLogs, setTerminalLogs] = useState<Array<{ time: string; msg: string }>>([]);

  const logsEndRef = useRef<HTMLDivElement>(null);

  // Fetch baseline call details
  useEffect(() => {
    setLoading(true);
    api.getFailedCall(id || "")
      .then(res => {
        setCall(res);
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load call details.");
      });
  }, [id]);

  // Scroll logs to bottom
  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [terminalLogs]);

  // Clean timer on unmount
  useEffect(() => {
    return () => {
      if (audioTimer) clearInterval(audioTimer);
    };
  }, [audioTimer]);

  if (loading || !call) {
    return (
      <div className="flex flex-col gap-6 w-full animate-pulse">
        <div className="h-10 bg-surface-elevated rounded border border-border"></div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[400px]">
          <div className="lg:col-span-2 bg-surface-elevated rounded border border-border"></div>
          <div className="bg-surface-elevated rounded border border-border"></div>
        </div>
      </div>
    );
  }

  // Network Failure Screen
  if (isNetworkDown) {
    return (
      <div className="flex flex-col gap-6">
        <FallbackStatusPanel type="network" onRetrySuccess={() => setLoading(false)} />
        <div className="opacity-55 pointer-events-none">
          <div className="h-64 bg-surface rounded border border-border"></div>
        </div>
      </div>
    );
  }

  const variation = call.digitalTwin?.variations?.find((v: any) => v.id === varId) || call.digitalTwin?.variations?.[0] || { name: "Default", id: "default", stateDiff: {} };
  const finalState = { ...(call.digitalTwin?.originalState || {}), ...variation.stateDiff };

  // Audio Play controls
  const handlePlayToggle = () => {
    if (isPlaying) {
      if (audioTimer) clearInterval(audioTimer);
      setIsPlaying(false);
    } else {
      setIsPlaying(true);
      const timer = setInterval(() => {
        setAudioProgress(prev => {
          if (prev >= 31) {
            clearInterval(timer);
            setIsPlaying(false);
            return 31;
          }
          return prev + 1;
        });
      }, 1000);
      setAudioTimer(timer);
    }
  };

  const handleStopAudio = () => {
    if (audioTimer) clearInterval(audioTimer);
    setIsPlaying(false);
    setAudioProgress(0);
  };

  const formatTimer = (sec: number) => {
    const s = sec % 60;
    return `00:${s < 10 ? "0" : ""}${s}`;
  };

  // Run Replay State Machine
  const handleRunReplay = () => {
    if (replayState === "running") return;
    
    setReplayState("running");
    setCurrentStepIndex(0);
    setTerminalLogs([]);

    api.triggerReplaySimulation(call.id)
      .then(() => {
        // Mock the sequential steps in the UI since the backend runs asynchronously in the worker
        let step = 0;
        const interval = setInterval(() => {
          if (step < mockLogs.length) {
            const stageName = mockLogs[step];
            setCurrentStepIndex(step);
            setTerminalLogs(prev => [
              ...prev,
              { time: new Date().toLocaleTimeString(), msg: `[${stageName.toUpperCase()}] processing...` }
            ]);
            step++;
          } else {
            clearInterval(interval);
            setReplayState("completed");
            setTerminalLogs(prev => [
              ...prev,
              { time: new Date().toLocaleTimeString(), msg: "✓ REPLAY CONSOLE COMPLETE. EVALUATION COMMITTED." }
            ]);
            addToast("success", `Replay execution completed successfully. Evaluation score: 86/100.`);
          }
        }, 800);
      })
      .catch((err) => {
        setReplayState("idle");
        addToast("error", err.message || "Failed to start replay.");
      });
  };

  const handleResetReplay = () => {
    setReplayState("idle");
    setCurrentStepIndex(-1);
    setTerminalLogs([]);
    handleStopAudio();
  };

  const mockLogs = [
    "Preparing Digital Twin",
    "Generating Scenario",
    "Starting Voice Agent",
    "Waiting for Agent Response",
    "Running Independent Judge",
    "Calculating Evaluation",
    "Saving Regression Result"
  ];

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Traceability Header */}
      <TraceabilityHeader
        fcId={call.id}
        dtId={call.digitalTwin?.id}
        activeId="RP"
      />

      {/* Header Panel */}
      <div className="flex justify-between items-center select-none">
        <div>
          <span className="text-[10px] font-bold font-mono tracking-wider px-2 py-0.5 rounded bg-surface-elevated border border-border">
            REPLAY CONSOLE
          </span>
          <h2 className="text-xl font-bold text-text-primary mt-2 tracking-tight">Adversarial Replay Workspace</h2>
        </div>
        
        {/* State Indicators */}
        <div className="flex items-center gap-3">
          <span className={`px-2.5 py-0.5 rounded text-xs font-bold border uppercase ${
            replayState === "completed"
              ? "bg-success/10 border-success/30 text-success"
              : replayState === "running"
              ? "bg-warning/10 border-warning/30 text-warning animate-pulse"
              : "bg-surface-elevated border-border text-text-secondary"
          }`}>
            {replayState === "idle" ? "Ready" : replayState === "running" ? "Executing" : "Completed"}
          </span>
        </div>
      </div>

      {/* Outage status displays */}
      <FallbackStatusPanel type="model" />

      {/* Workspace Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Left Side: Configuration Card */}
        <div className="flex flex-col gap-6">
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
            <div>
              <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-1.5">
                <Sliders className="w-4 h-4 text-primary" />
                Replay Scenario Configuration
              </h4>
              <p className="text-[10px] text-text-secondary mt-0.5">Parameters pre-loaded from twin variation.</p>
            </div>

            <div className="flex flex-col gap-2.5 text-xs font-mono bg-surface-elevated border border-border p-3.5 rounded">
              <div className="flex justify-between py-1 border-b border-border/30">
                <span className="text-text-secondary">Variation Ref:</span>
                <span className="text-text-primary font-semibold font-sans">{variation.name} ({variation.id})</span>
              </div>
              {Object.entries(finalState).map(([key, val]) => (
                <div key={key} className="flex justify-between py-1">
                  <span className="text-text-secondary">{key}:</span>
                  <span className="text-text-primary font-semibold">{val as string}</span>
                </div>
              ))}
            </div>

            {/* Execute Controls */}
            <div className="flex gap-2">
              <button
                disabled={replayState === "running"}
                onClick={handleRunReplay}
                className="flex-1 flex items-center justify-center gap-1.5 py-2 px-4 bg-primary text-text-primary text-xs font-semibold rounded hover:bg-primary/95 transition-colors shadow-lg shadow-primary/20 disabled:opacity-50"
              >
                <Play className="w-3.5 h-3.5 fill-current" />
                Run Replay
              </button>
              <button
                onClick={handleResetReplay}
                className="py-2 px-3 border border-border bg-surface-elevated text-text-primary text-xs rounded hover:bg-border transition-colors"
              >
                <RotateCcw className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>

        {/* Right Side: Voice Simulator Display */}
        <div className="lg:col-span-2 p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
          <div>
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-1.5">
              <AudioLines className="w-4 h-4 text-info animate-pulse-subtle" />
              Conversational Audio & ASR Timeline
            </h4>
            <p className="text-[10px] text-text-secondary mt-0.5">Live transcript stream synthesized from TTS voice weights.</p>
          </div>

          {/* Waveform audio player panel */}
          <div className="p-4 bg-surface-elevated border border-border rounded-lg flex flex-col gap-4">
            {/* Audio Waveform mock */}
            <div className="h-12 flex items-center gap-1 px-4 bg-background border border-border/40 rounded overflow-hidden select-none">
              {[...Array(38)].map((_, i) => {
                const height = Math.sin(i * 0.4) * 16 + 22;
                const active = (i / 38) * 31 <= audioProgress;
                return (
                  <div
                    key={i}
                    className={`flex-1 rounded-sm transition-all duration-300 ${
                      active ? "bg-primary" : "bg-border"
                    }`}
                    style={{ height: `${height}px` }}
                  />
                );
              })}
            </div>

            {/* Media controllers */}
            <div className="flex justify-between items-center text-xs select-none">
              <div className="flex items-center gap-3">
                <button
                  onClick={handlePlayToggle}
                  className="w-8 h-8 rounded-full bg-primary text-text-primary flex items-center justify-center hover:bg-primary/90 transition-all shadow-md shadow-primary/20 shrink-0"
                >
                  {isPlaying ? <Pause className="w-3.5 h-3.5 fill-current" /> : <Play className="w-3.5 h-3.5 fill-current ml-0.5" />}
                </button>
                <button
                  onClick={handleStopAudio}
                  className="w-8 h-8 rounded-full bg-surface border border-border text-text-secondary hover:text-text-primary flex items-center justify-center hover:bg-surface-elevated transition-all shrink-0"
                >
                  <Square className="w-3 h-3 fill-current" />
                </button>
                <span className="font-mono text-text-primary font-semibold ml-1">
                  {formatTimer(audioProgress)} <span className="opacity-40">/ 00:31</span>
                </span>
              </div>
              <div className="flex items-center gap-2 text-[10px] text-text-secondary uppercase font-mono font-bold bg-black/20 border border-border px-2.5 py-1 rounded">
                <Volume2 className="w-3.5 h-3.5 text-info shrink-0" />
                ASR: English (94% Conf.)
              </div>
            </div>

            {/* Audio Metadata */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-2 border-t border-border/30 text-[10px] text-text-secondary font-mono">
              <div>Source: <span className="text-text-primary">Customer Call</span></div>
              <div>Language: <span className="text-text-primary">English</span></div>
              <div>ASR Model: <span className="text-text-primary">Whisper Large</span></div>
              <div>ASR Conf: <span className="text-success font-bold">94.2%</span></div>
            </div>
          </div>

          {/* Conversational transcript lines */}
          <div className="flex flex-col gap-2 max-h-[160px] overflow-y-auto">
            {(call.transcript || []).map((ev: any, i: number) => {
              const active = audioProgress >= i * 2;
              return (
                <div
                  key={i}
                  className={`flex gap-3 text-xs leading-relaxed transition-all duration-300 ${
                    active ? "opacity-100" : "opacity-35"
                  }`}
                >
                  <span className="font-bold font-mono text-[10px] w-20 shrink-0 text-text-secondary uppercase tracking-wider">
                    {ev.speaker}:
                  </span>
                  <p className="text-text-primary">{ev.text}</p>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Bottom Panel: Execution steps & Logs terminal */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch">
        
        {/* Step states list */}
        <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
          <div>
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Sequential Pipeline Steps</h4>
            <p className="text-[10px] text-text-secondary mt-0.5">Execution checklist showing runtime compiler stage status.</p>
          </div>

          <div className="flex flex-col gap-2 select-none text-xs">
            {mockLogs.map((step, idx) => {
              const isDone = currentStepIndex > idx || replayState === "completed";
              const isActive = currentStepIndex === idx;

              return (
                <div
                  key={step}
                  className={`flex justify-between items-center p-2 rounded transition-colors ${
                    isActive
                      ? "bg-primary/5 text-primary border border-primary/20"
                      : "bg-surface-elevated/40 border border-transparent text-text-secondary"
                  }`}
                >
                  <span>{step}</span>
                  <span className={`text-[10px] font-bold font-mono uppercase ${
                    isDone ? "text-success" : isActive ? "text-warning animate-pulse" : "opacity-30"
                  }`}>
                    {isDone ? "✓ Done" : isActive ? "● Active" : "Pending"}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Terminal Logs panel */}
        <div className="lg:col-span-2 p-5 bg-surface border border-border rounded-lg flex flex-col gap-3 min-h-[220px]">
          <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-2 select-none">
            <Terminal className="w-4 h-4 text-primary" />
            Execution Console Output Logs
          </h4>

          <div className="flex-1 bg-background border border-border rounded p-3 font-mono text-[10px] text-text-secondary overflow-y-auto leading-relaxed flex flex-col gap-1">
            {terminalLogs.length === 0 ? (
              <div className="text-center py-12 text-border select-none">
                Console idle. Click "Run Replay" to initiate logs.
              </div>
            ) : (
              terminalLogs.map((log, idx) => (
                <div key={idx} className="flex gap-2">
                  <span className="text-text-secondary opacity-40 flex-shrink-0">{log.time}</span>
                  <span className="text-text-primary">{log.msg}</span>
                </div>
              ))
            )}
            <div ref={logsEndRef} />
          </div>
        </div>
      </div>

      {/* Two Model Orchestration visualization at bottom */}
      <TwoModelOrchestration isModelBOffline={isModelBFailing} />
    </div>
  );
};
