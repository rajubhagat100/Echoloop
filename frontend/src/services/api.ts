import { mockDb } from "./mockDb";
import { useStore } from "../store/useStore";

// Simulate network latency wrapper
const withDelay = <T>(data: T, delay = 500): Promise<T> => {
  return new Promise((resolve, reject) => {
    // If global store has network failure simulation active
    const isNetworkDown = useStore.getState().isNetworkDown;
    if (isNetworkDown) {
      setTimeout(() => reject(new Error("API Request Timeout: ERR-CONN-504")), delay);
      return;
    }
    setTimeout(() => resolve(data), delay);
  });
};

export const api = {
  getOverview: () => {
    const calls = mockDb.getCalls();
    const runs = mockDb.getRuns();
    const tests = mockDb.getTests();
    const evals = mockDb.getEvaluations();

    const failedCount = calls.length;
    const runningCount = runs.filter(r => r.status === "Running").length;
    const avgScore = parseFloat(
      (evals.reduce((acc, e) => acc + e.overallScore, 0) / evals.length).toFixed(1)
    );
    const highRiskCount = calls.filter(c => c.severity === "High" && c.status === "Analyzed").length;
    const testCasesCount = tests.length;

    // Reliability Loop metrics (counts)
    const loop = {
      failed: failedCount,
      analyzed: calls.filter(c => c.status === "Analyzed").length,
      twins: calls.filter(c => c.digitalTwin).length,
      replayed: calls.filter(c => c.status === "Needs Review" || c.status === "Accepted").length,
      evaluated: evals.filter(e => e.status === "Completed" || e.status === "Accepted" || e.status === "Needs Review").length,
      protected: tests.filter(t => t.status === "Pass").length
    };

    return withDelay({
      failedCount,
      runningCount,
      avgScore,
      highRiskCount,
      testCasesCount,
      loop,
      usage: mockDb.getCostTracker()
    }, 400);
  },

  getFailedCalls: (filters?: {
    search?: string;
    severity?: string;
    status?: string;
    agentVersion?: string;
    failureType?: string;
  }) => {
    let list = [...mockDb.getCalls()];

    if (filters) {
      if (filters.search) {
        const s = filters.search.toLowerCase();
        list = list.filter(
          c => c.id.toLowerCase().includes(s) ||
               c.customer.toLowerCase().includes(s) ||
               c.issue.toLowerCase().includes(s)
        );
      }
      if (filters.severity && filters.severity !== "All") {
        list = list.filter(c => c.severity === filters.severity);
      }
      if (filters.status && filters.status !== "All") {
        list = list.filter(c => c.status === filters.status);
      }
      if (filters.agentVersion && filters.agentVersion !== "All") {
        list = list.filter(c => c.agentVersion === filters.agentVersion);
      }
      if (filters.failureType && filters.failureType !== "All") {
        list = list.filter(c => c.failureType === filters.failureType);
      }
    }

    return withDelay(list, 500);
  },

  getFailedCall: (id: string) => {
    const call = mockDb.getCallById(id);
    if (!call) return Promise.reject(new Error("Call not found"));
    return withDelay(call, 300);
  },

  getPipelineRuns: () => {
    return withDelay(mockDb.getRuns(), 400);
  },

  getPipelineRun: (id: string) => {
    const run = mockDb.getRunById(id);
    if (!run) return Promise.reject(new Error("Pipeline run not found"));
    return withDelay(run, 300);
  },

  getEvaluations: () => {
    return withDelay(mockDb.getEvaluations(), 400);
  },

  getEvaluation: (id: string) => {
    const evalData = mockDb.getEvaluationById(id);
    if (!evalData) return Promise.reject(new Error("Evaluation not found"));
    return withDelay(evalData, 300);
  },

  getAgentVersions: () => {
    return withDelay(mockDb.getAgents(), 300);
  },

  getAgentVersion: (version: string) => {
    const agent = mockDb.getAgentByVersion(version);
    if (!agent) return Promise.reject(new Error("Agent version not found"));
    return withDelay(agent, 300);
  },

  getDigitalTwins: () => {
    const list = mockDb.getCalls().map(c => ({
      id: c.digitalTwin.id,
      failureId: c.id,
      customer: c.customer,
      originalState: c.digitalTwin.originalState,
      variationsCount: c.digitalTwin.variations.length
    }));
    return withDelay(list, 400);
  },

  getDigitalTwin: (id: string) => {
    const call = mockDb.getCalls().find(c => c.digitalTwin.id === id);
    if (!call) return Promise.reject(new Error("Digital twin not found"));
    return withDelay({
      id: call.digitalTwin.id,
      failureId: call.id,
      customer: call.customer,
      originalState: call.digitalTwin.originalState,
      variations: call.digitalTwin.variations
    }, 300);
  },

  getTestCases: () => {
    return withDelay(mockDb.getTests(), 400);
  },

  getReviewQueue: () => {
    // Show Calls that are "Needs Review" or "Degraded" or Evaluations that have low confidence
    const evals = mockDb.getEvaluations().filter(e => e.status === "Needs Review" || e.confidence < 0.5);

    const merged = evals.map(ev => {
      const call = mockDb.getCallById(ev.failureId);
      return {
        evaluationId: ev.id,
        failureId: ev.failureId,
        confidence: ev.confidence,
        disagreement: ev.orchestration ? Math.floor(Math.random() * 10) + 15 : 24, // Simulated difference
        reason: ev.confidence < 0.5 ? "Low confidence evaluation" : "Model disagreement",
        status: call?.status || "Needs Review"
      };
    });

    return withDelay(merged, 400);
  }
};
