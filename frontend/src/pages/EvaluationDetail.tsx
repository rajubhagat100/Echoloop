import React, { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { api } from "../services/api";
import { useStore, useMockDb } from "../store/useStore";
import { TraceabilityHeader } from "../components/TraceabilityHeader";
import { TwoModelOrchestration } from "../components/TwoModelOrchestration";
import { FallbackStatusPanel } from "../components/FallbackStatusPanel";
import { ReviewRequiredPanel } from "../components/ReviewRequiredPanel";
import { ConfidenceIndicator } from "../components/ConfidenceIndicator";
import { HelpCircle, FileText } from "lucide-react";

export const EvaluationDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { isModelBFailing, isNetworkDown, addToast } = useStore();
  
  // Sync state statefully from mockDb (important for human decisions updating status)
  const evaluation = useMockDb(db => db.getEvaluations().find(e => e.id === id));
  const [loading, setLoading] = useState(true);
  const [activeMetricDetail, setActiveMetricDetail] = useState<string | null>(null);

  useEffect(() => {
    if (evaluation) {
      setLoading(false);
    } else {
      setLoading(true);
      api.getEvaluations()
        .then(() => setLoading(false))
        .catch(err => {
          setLoading(false);
          addToast("error", err.message || "Failed to load evaluation details.");
        });
    }
  }, [id, evaluation]);

  if (loading || !evaluation) {
    return (
      <div className="flex flex-col gap-6 w-full animate-pulse">
        <div className="h-10 bg-surface-elevated rounded border border-border"></div>
        <div className="h-96 bg-surface-elevated rounded border border-border"></div>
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

  const scoresA = evaluation.modelA.scores || {};
  const scoresB = evaluation.modelB.scores || {};
  const metricsKeys = ["correctness", "contextHandling", "recovery", "policyCompliance", "conversationQuality"];

  const metricsData = metricsKeys.map(k => {
    const detail = evaluation.metrics[k as keyof typeof evaluation.metrics];
    const sA = scoresA[k] || 80;
    const sB = scoresB[k] || 80;
    const diff = sB - sA;

    return {
      key: k,
      name: k.replace(/([A-Z])/g, ' $1').replace(/^./, str => str.toUpperCase()),
      score: detail.score,
      modelA: sA,
      modelB: sB,
      diff,
      evidence: detail.evidence,
      explanation: detail.explanation,
      conflictingSignals: detail.conflictingSignals
    };
  });

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Traceability Header */}
      <TraceabilityHeader
        fcId={evaluation.failureId}
        prId="PR-2045"
        dtId="DT-3310"
        rpId="RP-8821"
        evId={evaluation.id}
        activeId="EV"
      />

      {/* Header Info */}
      <div className="flex justify-between items-center select-none">
        <div>
          <span className="text-[10px] font-bold font-mono tracking-wider px-2 py-0.5 rounded bg-surface-elevated border border-border">
            EVALUATION {evaluation.id}
          </span>
          <h2 className="text-xl font-bold text-text-primary mt-2 tracking-tight">Judge Consensus Analytics</h2>
        </div>
        <span className={`px-2.5 py-0.5 rounded text-xs font-bold border uppercase ${
          evaluation.status === "Accepted"
            ? "bg-success/10 border-success/30 text-success"
            : evaluation.status === "Needs Review"
            ? "bg-warning/10 border-warning/30 text-warning"
            : "bg-surface-elevated border-border text-text-secondary"
        }`}>
          {evaluation.status}
        </span>
      </div>

      {/* Outage status displays */}
      <FallbackStatusPanel type="model" />
      {evaluation.status === "Needs Review" && (
        <ReviewRequiredPanel callId={evaluation.failureId} evalId={evaluation.id} confidence={evaluation.confidence} />
      )}

      {/* Split scores and details layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Left: Score Overview Cards */}
        <div className="flex flex-col gap-6">
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2">
              Consensus Score
            </h4>

            <div className="flex items-baseline gap-2">
              <span className="text-4xl font-bold font-mono tracking-tight text-text-primary">
                {evaluation.overallScore}
              </span>
              <span className="text-sm text-text-secondary font-mono">/100</span>
            </div>

            {/* Confidence indicator */}
            <ConfidenceIndicator confidence={evaluation.confidence} />
          </div>

          {/* Judge Comments */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3 text-xs leading-relaxed">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2 flex items-center gap-1.5">
              <FileText className="w-4 h-4 text-primary" />
              Consensus Judge Summary Notes
            </h4>
            <p className="text-text-secondary">{evaluation.judgeNotes}</p>
            {evaluation.potentialDisagreement !== "None" && (
              <div className="mt-2 p-3 bg-warning/5 border border-warning/15 rounded flex flex-col gap-1 text-[11px] text-warning/90 font-medium">
                <span className="font-bold uppercase tracking-wider text-[9px]">Potential Disagreement</span>
                {evaluation.potentialDisagreement}
              </div>
            )}
          </div>
        </div>

        {/* Right: Model A vs Model B Multi-Perspective Grid */}
        <div className="lg:col-span-2 p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
          <div>
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Multi-Perspective Metrics Grid</h4>
            <p className="text-[10px] text-text-secondary mt-0.5">Click any metric to expand the "Why this score?" evidence tracer.</p>
          </div>

          <div className="flex flex-col border border-border rounded overflow-hidden">
            {/* Headers */}
            <div className="grid grid-cols-5 bg-surface-elevated text-[10px] font-semibold text-text-secondary p-2.5 border-b border-border">
              <div className="col-span-2">VERIFICATION CRITERIA</div>
              <div className="text-center">MODEL A</div>
              <div className="text-center">MODEL B</div>
              <div className="text-center">DELTA</div>
            </div>

            {/* Rows */}
            <div className="flex flex-col divide-y divide-border/60">
              {metricsData.map((metric) => {
                const isSelected = activeMetricDetail === metric.key;
                return (
                  <React.Fragment key={metric.key}>
                    <div
                      onClick={() => setActiveMetricDetail(isSelected ? null : metric.key)}
                      className={`grid grid-cols-5 p-3 text-xs font-mono items-center hover:bg-surface-elevated/20 cursor-pointer transition-colors ${
                        isSelected ? "bg-primary/5" : ""
                      }`}
                    >
                      <div className="col-span-2 font-sans font-medium text-text-primary flex items-center gap-1.5">
                        {metric.name}
                        <HelpCircle className="w-3.5 h-3.5 text-text-secondary opacity-55 hover:opacity-100 transition-opacity" />
                      </div>
                      <div className="text-center text-text-secondary">{metric.modelA}</div>
                      <div className="text-center text-text-secondary">{metric.modelB}</div>
                      <div className={`text-center font-bold flex items-center justify-center gap-1 ${
                        metric.diff > 0
                          ? "text-success"
                          : metric.diff < 0
                          ? "text-danger"
                          : "text-text-secondary opacity-60"
                      }`}>
                        <span>{metric.diff > 0 ? `+${metric.diff}` : metric.diff === 0 ? "—" : metric.diff}</span>
                        {Math.abs(metric.diff) > 15 && (
                          <span className="w-1.5 h-1.5 rounded-full bg-danger animate-pulse" />
                        )}
                      </div>
                    </div>

                    {/* Expandable "Why this score?" evidence tracer */}
                    {isSelected && (
                      <div className="bg-background border-y border-border/40 p-4 text-xs font-sans leading-relaxed animate-scale-in">
                        <div className="flex flex-col gap-3 font-mono text-[11px] text-text-secondary">
                          <div>
                            <strong className="text-text-primary uppercase tracking-wider text-[9px] block mb-1">Supporting Evidence</strong>
                            {metric.evidence}
                          </div>
                          <div>
                            <strong className="text-text-primary uppercase tracking-wider text-[9px] block mb-1">Consensus Verdict Explanation</strong>
                            {metric.explanation}
                          </div>
                          {metric.conflictingSignals && (
                            <div className="p-2.5 bg-danger/5 border border-danger/20 rounded text-[11px] text-danger/90">
                              <strong className="uppercase tracking-wider text-[9px] block mb-1">Conflicting Signals Detected</strong>
                              {metric.conflictingSignals}
                            </div>
                          )}
                        </div>
                      </div>
                    )}
                  </React.Fragment>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Two Model Orchestration block (operational graph) */}
      <TwoModelOrchestration isModelBOffline={isModelBFailing} />
    </div>
  );
};
