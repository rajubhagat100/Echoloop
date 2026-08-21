import React, { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { useStore, useMockDb } from "../store/useStore";
import { TraceabilityHeader } from "../components/TraceabilityHeader";
import { TwoModelOrchestration } from "../components/TwoModelOrchestration";
import { FallbackStatusPanel } from "../components/FallbackStatusPanel";
import { ReviewRequiredPanel } from "../components/ReviewRequiredPanel";
import {
  MessageSquare,
  Activity,
  Play,
  User,
  ChevronRight,
  Sliders
} from "lucide-react";

export const FailedCallDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { isModelBFailing, isNetworkDown, addToast } = useStore();
  
  // Reactive subscription to db call state updates (e.g. human reviews)
  const call = useMockDb(db => db.getCalls().find(c => c.id === id));

  const [loading, setLoading] = useState(true);
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);
  const [selectedVariationId, setSelectedVariationId] = useState<string>("v1");
  const [activeTab, setActiveTab] = useState<"conversation" | "rootcause" | "twin">("conversation");

  useEffect(() => {
    if (call) {
      setLoading(false);
      // Auto select first variation
      if (call.digitalTwin?.variations?.length > 0) {
        const activeVar = call.digitalTwin.variations.find(v => v.active);
        if (activeVar) setSelectedVariationId(activeVar.id);
      }
    } else {
      setLoading(true);
      api.getFailedCall(id || "")
        .then(() => setLoading(false))
        .catch(err => {
          setLoading(false);
          addToast("error", err.message || "Failed to load failed call details.");
        });
    }
  }, [id, call]);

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

  // Network Offline State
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

  const handleCreateReplay = () => {
    // Navigate to Replay page with variation details
    navigate(`/replays/${call.id}?var=${selectedVariationId}`);
  };

  const handleEvidenceClick = (eventId: string) => {
    setActiveTab("conversation");
    setSelectedEventId(eventId);
    addToast("info", `Highlighted evidence event: ${eventId}`);
    // Scroll to event element if in viewport
    setTimeout(() => {
      document.getElementById(`event-${eventId}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 150);
  };

  const selectedVariation = call.digitalTwin.variations.find(v => v.id === selectedVariationId) || call.digitalTwin.variations[0];

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Traceability Header */}
      <TraceabilityHeader
        fcId={call.id}
        prId={call.pipelineRunId}
        dtId={call.digitalTwin.id}
        rpId={call.replayId}
        evId={call.evaluationId}
        activeId="FC"
      />

      {/* Header Info */}
      <div className="flex flex-col md:flex-row md:justify-between md:items-center gap-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-[10px] font-bold font-mono tracking-wider px-2 py-0.5 rounded bg-surface-elevated border border-border">
              {call.id}
            </span>
            <span className={`px-2 py-0.5 rounded text-[9px] font-bold border uppercase ${
              call.severity === "High"
                ? "bg-danger/10 border-danger/20 text-danger"
                : "bg-warning/10 border-warning/20 text-warning"
            }`}>
              {call.severity} Severity
            </span>
            <span className={`px-2 py-0.5 rounded text-[9px] font-bold border uppercase bg-primary/10 border-primary/20 text-primary`}>
              Agent {call.agentVersion}
            </span>
          </div>
          <h2 className="text-xl font-bold text-text-primary mt-2 tracking-tight">{call.issue}</h2>
        </div>
      </div>

      {/* Outage status displays */}
      <FallbackStatusPanel type="model" />
      {call.status === "Needs Review" && (
        <ReviewRequiredPanel callId={call.id} evalId={call.evaluationId || "EV-8891"} confidence={call.confidence} />
      )}

      {/* Split Debug Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        
        {/* Left/Center Workspace */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          {/* Tab Selector */}
          <div className="flex border-b border-border bg-surface rounded-t-lg text-xs font-semibold select-none">
            <button
              onClick={() => setActiveTab("conversation")}
              className={`py-3 px-5 border-b-2 font-medium flex items-center gap-2 transition-colors ${
                activeTab === "conversation"
                  ? "border-primary text-primary"
                  : "border-transparent text-text-secondary hover:text-text-primary"
              }`}
            >
              <MessageSquare className="w-4 h-4" />
              Conversation Timeline
            </button>
            <button
              onClick={() => setActiveTab("rootcause")}
              className={`py-3 px-5 border-b-2 font-medium flex items-center gap-2 transition-colors ${
                activeTab === "rootcause"
                  ? "border-primary text-primary"
                  : "border-transparent text-text-secondary hover:text-text-primary"
              }`}
            >
              <Activity className="w-4 h-4" />
              Root Cause Analysis
            </button>
            <button
              onClick={() => setActiveTab("twin")}
              className={`py-3 px-5 border-b-2 font-medium flex items-center gap-2 transition-colors ${
                activeTab === "twin"
                  ? "border-primary text-primary"
                  : "border-transparent text-text-secondary hover:text-text-primary"
              }`}
            >
              <Sliders className="w-4 h-4" />
              Digital Twin Variables
            </button>
          </div>

          <div className="bg-surface border-x border-b border-border rounded-b-lg p-5">
            {/* Conversation Tab */}
            {activeTab === "conversation" && (
              <div className="flex flex-col gap-4">
                <div className="text-xs text-text-secondary border-b border-border/40 pb-2.5 flex justify-between select-none">
                  <span>DIALOGUE TRANSCRIPT EVENTS</span>
                  <span>Click system events to inspect tool logs</span>
                </div>
                
                <div className="flex flex-col gap-3">
                  {call.conversation.map((event) => {
                    const isSystem = event.type === "system";
                    const isCustomer = event.type === "customer";
                    const isSelected = selectedEventId === event.id;

                    return (
                      <div
                        key={event.id}
                        id={`event-${event.id}`}
                        onClick={() => isSystem && setSelectedEventId(isSelected ? null : event.id)}
                        className={`flex flex-col p-3 rounded border transition-all ${
                          isSystem
                            ? "bg-surface-elevated/40 border-border/60 hover:bg-surface-elevated/75 cursor-pointer"
                            : isCustomer
                            ? "bg-black/10 border-transparent align-self-start"
                            : "bg-primary/5 border-primary/10 ml-6"
                        } ${isSelected ? "border-primary ring-1 ring-primary/40" : ""}`}
                      >
                        <div className="flex justify-between items-start gap-3 select-none text-[10px] text-text-secondary">
                          <span className="font-semibold uppercase tracking-wider font-mono">
                            {isSystem ? "System Log" : isCustomer ? "Customer" : "Agent"}
                          </span>
                          <span className="font-mono">{event.timestamp}</span>
                        </div>
                        <div className={`text-xs mt-1 leading-relaxed ${
                          isSystem ? "font-mono text-text-secondary" : "text-text-primary font-medium"
                        }`}>
                          {event.message}
                        </div>

                        {/* Expandable System event metadata popover */}
                        {isSystem && isSelected && event.metadata && (
                          <div className="mt-3 p-3 bg-background border border-border rounded text-[11px] font-mono text-text-secondary flex flex-col gap-2 animate-scale-in">
                            {event.metadata.tool && (
                              <div>
                                <span className="text-primary font-semibold">Tool executed:</span> {event.metadata.tool}
                              </div>
                            )}
                            {event.metadata.input && (
                              <div>
                                <span className="text-info font-semibold">Payload Input:</span> {event.metadata.input}
                              </div>
                            )}
                            {event.metadata.response && (
                              <div>
                                <span className="text-success font-semibold">Response:</span> {event.metadata.response}
                              </div>
                            )}
                            {event.metadata.error && (
                              <div>
                                <span className="text-danger font-semibold">Exception Block:</span> {event.metadata.error}
                              </div>
                            )}
                            {event.metadata.latency && (
                              <div>
                                <span className="text-text-secondary font-semibold">Latency:</span> {event.metadata.latency}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Root Cause Tab */}
            {activeTab === "rootcause" && (
              <div className="flex flex-col gap-5">
                {/* Structure: Observed -> Evidence -> Reason -> Root Cause */}
                <div className="flex flex-col gap-4">
                  <div className="flex flex-col gap-1.5 p-3 bg-surface-elevated border border-border rounded">
                    <span className="text-[10px] uppercase font-mono text-text-secondary font-bold">Observed Failure</span>
                    <p className="text-xs text-text-primary font-medium">{call.rootCause.observed}</p>
                  </div>

                  <div className="flex flex-col gap-2">
                    <span className="text-[10px] uppercase font-mono text-text-secondary font-bold">Evidence Triggers (Interactive)</span>
                    <div className="flex flex-col gap-2">
                      {call.rootCause.evidence.map(ev => (
                        <div
                          key={ev.id}
                          onClick={() => handleEvidenceClick(ev.id)}
                          className="p-3 bg-surface-elevated/50 hover:bg-surface-elevated border border-border rounded flex justify-between items-start cursor-pointer hover:border-text-secondary/20 transition-all text-xs"
                        >
                          <div className="flex flex-col gap-1">
                            <span className="font-semibold text-text-primary">{ev.label}</span>
                            <span className="text-text-secondary text-[11px] leading-relaxed">{ev.whyItMatters}</span>
                            <span className="text-[10px] text-text-secondary font-mono mt-1">Event {ev.id} | Timestamp {ev.timestamp}</span>
                          </div>
                          <ChevronRight className="w-4 h-4 text-text-secondary shrink-0 mt-1" />
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="flex flex-col gap-1.5 p-3 bg-surface-elevated border border-border rounded">
                      <span className="text-[10px] uppercase font-mono text-text-secondary font-bold">Reasoning</span>
                      <p className="text-xs text-text-secondary leading-relaxed font-sans">{call.rootCause.reason}</p>
                    </div>
                    <div className="flex flex-col gap-1.5 p-3 bg-surface-elevated border border-border rounded">
                      <span className="text-[10px] uppercase font-mono text-text-secondary font-bold">Root Cause Verdict</span>
                      <p className="text-xs text-text-primary font-semibold leading-relaxed font-sans">{call.rootCause.rootCause}</p>
                    </div>
                  </div>

                  {call.rootCause.alternativeExplanation && (
                    <div className="p-3 bg-surface-elevated border border-border rounded text-xs flex justify-between">
                      <div className="flex flex-col gap-1">
                        <span className="text-[10px] font-bold text-text-secondary uppercase font-mono">Alternative Explanation</span>
                        <p className="text-text-secondary">{call.rootCause.alternativeExplanation.text}</p>
                      </div>
                      <span className="text-[10px] font-mono bg-black/20 text-text-secondary border border-border px-2 py-0.5 rounded font-bold h-fit self-center shrink-0">
                        Conf. {call.rootCause.alternativeExplanation.confidence}
                      </span>
                    </div>
                  )}

                  <div className="p-3 bg-primary/5 border border-primary/20 rounded flex flex-col gap-1.5 text-xs">
                    <span className="text-[10px] font-bold text-primary uppercase font-mono">Suggested Fix Action</span>
                    <p className="text-text-primary font-medium">{call.rootCause.suggestedFix}</p>
                  </div>
                </div>
              </div>
            )}

            {/* Digital Twin Tab */}
            {activeTab === "twin" && (
              <div className="flex flex-col gap-4">
                <div className="text-xs text-text-secondary border-b border-border/40 pb-2 flex justify-between">
                  <span>SCENARIO BASELINE CONFIGURATION</span>
                  <span>Twin ID: {call.digitalTwin.id}</span>
                </div>
                
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {Object.entries(call.digitalTwin.originalState).map(([key, val]) => (
                    <div key={key} className="p-2.5 bg-surface-elevated border border-border rounded text-xs font-mono">
                      <span className="text-text-secondary text-[10px] block mb-0.5">{key}</span>
                      <span className="text-text-primary font-semibold">{val}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Two Model Orchestration block (operational diagram) */}
          <TwoModelOrchestration isModelBOffline={isModelBFailing} />
        </div>

        {/* Right Panel Workspace (Metadata, Twin Variations, Replay actions) */}
        <div className="flex flex-col gap-6">
          
          {/* Metadata Card */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2 flex items-center gap-1.5">
              <User className="w-4 h-4 text-primary" />
              Caller Metadata
            </h4>
            
            <div className="flex flex-col gap-2.5 text-xs">
              <div className="flex justify-between">
                <span className="text-text-secondary">Customer:</span>
                <span className="text-text-primary font-semibold">{call.customer}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-secondary">First Detected:</span>
                <span className="text-text-primary font-mono">{call.time}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-secondary">Severity Rating:</span>
                <span className={`px-2 py-0.5 rounded text-[9px] font-bold uppercase ${
                  call.severity === "High" ? "text-danger bg-danger/10" : "text-warning bg-warning/10"
                }`}>
                  {call.severity}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-secondary">Analyzed Status:</span>
                <span className="text-text-primary font-semibold">{call.status}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-text-secondary">Detection Confidence:</span>
                <span className="text-text-primary font-mono font-semibold">{call.confidence}</span>
              </div>
            </div>
          </div>

          {/* Scenario Variations Panel */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
            <div>
              <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-1.5">
                <Sliders className="w-4 h-4 text-info" />
                Adversarial Twin Variations
              </h4>
              <p className="text-[10px] text-text-secondary mt-0.5">Select scenario parameters to generate a mock execution.</p>
            </div>

            <div className="flex flex-col gap-2">
              {call.digitalTwin.variations.map((v) => (
                <div
                  key={v.id}
                  onClick={() => setSelectedVariationId(v.id)}
                  className={`p-3 border rounded text-left cursor-pointer transition-all duration-200 ${
                    selectedVariationId === v.id
                      ? "border-primary bg-primary/5 text-text-primary"
                      : "border-border hover:border-text-secondary/30 text-text-secondary bg-surface-elevated/40"
                  }`}
                >
                  <div className="flex justify-between items-center text-xs font-semibold">
                    <span>{v.name}</span>
                    <span className="text-[9px] font-mono opacity-60 uppercase">{v.id}</span>
                  </div>
                  <p className="text-[11px] opacity-75 mt-1 leading-normal">{v.description}</p>
                </div>
              ))}
            </div>

            {/* Scenario Diff viewer */}
            <div className="border-t border-border/40 pt-3">
              <div className="text-[10px] font-bold text-text-secondary uppercase mb-2">Variation Diff</div>
              {selectedVariation && (
                <div className="flex flex-col gap-1 text-[11px] font-mono bg-background border border-border p-2.5 rounded divide-y divide-border/30">
                  {Object.entries(selectedVariation.stateDiff).map(([key, val]) => (
                    <div key={key} className="py-1 flex justify-between">
                      <span className="text-text-secondary">{key}:</span>
                      <span className="text-warning font-semibold">
                        {call.digitalTwin.originalState[key]} → {val}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <button
              onClick={handleCreateReplay}
              className="flex items-center justify-center gap-2 w-full py-2 bg-primary text-text-primary text-xs font-semibold rounded hover:bg-primary/95 transition-colors shadow-lg shadow-primary/20"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              Create Replay Scenario
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
