export type Severity = "High" | "Medium" | "Low";
export type CallStatus = "Analyzed" | "Needs Review" | "Accepted" | "Rejected" | "Running" | "Degraded";
export type StageStatus = "Completed" | "Running" | "Pending" | "Failed" | "Skipped";
export type SystemStatusType = "Operational" | "Degraded" | "Partial Outage" | "Review Required";

export interface ConversationEvent {
  id: string;
  type: "customer" | "agent" | "system";
  speaker?: string;
  message: string;
  timestamp: string;
  metadata?: {
    tool?: string;
    input?: string;
    response?: string;
    error?: string;
    confidence?: number;
    asrConfidence?: number;
    latency?: string;
  };
}

export interface RootCauseEvidence {
  id: string;
  label: string;
  timestamp: string;
  tool?: string;
  input?: string;
  response?: string;
  whyItMatters: string;
}

export interface RootCauseData {
  observed: string;
  evidence: RootCauseEvidence[];
  reason: string;
  rootCause: string;
  confidence: number;
  alternativeExplanation?: {
    text: string;
    confidence: number;
  };
  suggestedFix: string;
}

export interface ScenarioVariation {
  id: string;
  name: string;
  description: string;
  stateDiff: Record<string, string>;
  active?: boolean;
}

export interface DigitalTwinData {
  id: string;
  originalState: Record<string, string>;
  variations: ScenarioVariation[];
}

export interface ModelOrchestrationNode {
  modelName: string;
  role: string;
  status: "Completed" | "Running" | "Pending" | "Failed" | "Skipped";
  latency: string;
  confidence?: number;
  tokens?: string;
  cost?: string;
  outputSummary: string;
}

export interface TwoModelOrchestrationData {
  modelA: ModelOrchestrationNode;
  voiceAgent: ModelOrchestrationNode;
  modelB: ModelOrchestrationNode;
  finalEvaluation: {
    score: number;
    confidence: number;
  };
}

export interface MetricDetail {
  score: number;
  evidence: string;
  explanation: string;
  conflictingSignals?: string;
}

export interface EvaluationData {
  id: string;
  failureId: string;
  overallScore: number;
  confidence: number;
  status: "Needs Review" | "Accepted" | "Rejected" | "Completed" | "Degraded";
  metrics: {
    correctness: MetricDetail;
    contextHandling: MetricDetail;
    recovery: MetricDetail;
    policyCompliance: MetricDetail;
    conversationQuality: MetricDetail;
  };
  modelA: {
    scores: Record<string, number>;
    notes: string;
  };
  modelB: {
    scores: Record<string, number>;
    notes: string;
  };
  judgeNotes: string;
  potentialDisagreement: string;
  orchestration?: TwoModelOrchestrationData;
  isFallback?: boolean;
}

export interface PipelineRunStage {
  name: string;
  status: StageStatus;
  timestamp: string;
  duration: string;
  outputSummary?: string;
}

export interface PipelineRun {
  id: string;
  failureId: string;
  startTime: string;
  duration: string;
  status: "Completed" | "Running" | "Pending" | "Failed";
  currentStage: string;
  stages: PipelineRunStage[];
  score?: number;
}

export interface AgentVersion {
  version: string;
  status: "Active" | "Archived" | "Draft";
  model: string;
  created: string;
  successRate: number;
  averageScore: number;
  regressionStatus: string;
  costPerRequest: string;
  metrics?: {
    successRate: number;
    latency: number;
    callsHandled: number;
  };
  changes?: string;
  author?: string;
  deployedAt?: string;
  parameters: {
    temperature: number;
    maxTokens: number;
  };
  tools: string[];
  systemInstructionsSummary: string;
}

export interface TestCase {
  id: string;
  category: string;
  scenario: string;
  expectedBehaviour: string;
  agentVersion: string;
  lastRun?: string;
  score?: number;
  confidence?: number;
  status: "Pass" | "Fail" | "Review" | "Pending" | "Running" | "Queued";
}

export interface FailedCall {
  id: string;
  customer: string;
  issue: string;
  time: string;
  timestamp: string;
  severity: Severity;
  status: CallStatus;
  agentVersion: string;
  failureType: string;
  confidence: number;
  impact: string;
  recommendedAction: string;
  conversation: ConversationEvent[];
  rootCause: RootCauseData;
  digitalTwin: DigitalTwinData;
  pipelineRunId?: string;
  replayId?: string;
  evaluationId?: string;
}

export interface CostTracker {
  modelARequests: number;
  modelATokens: number;
  modelACost: number;
  modelBRequests: number;
  modelBTokens: number;
  modelBCost: number;
  replayCost: number;
  evaluationCost: number;
  dailyCost: number;
  monthlyCost: number;
  monthlyBudget: number;
}

export interface SystemHealthService {
  name: string;
  status: "Operational" | "Degraded" | "Outage";
}

export interface SystemHealth {
  status: SystemStatusType;
  services: SystemHealthService[];
}

export interface NotificationItem {
  id: string;
  type: "info" | "success" | "warning" | "error";
  message: string;
  timestamp: string;
  read: boolean;
}
