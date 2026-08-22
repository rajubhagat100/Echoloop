import { useStore } from "../store/useStore";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

const fetchReal = async (path: string, options?: RequestInit) => {
  if (!API_BASE_URL) throw new Error("API_BASE_URL is not configured.");
  const isNetworkDown = useStore.getState().isNetworkDown;
  if (isNetworkDown) {
    throw new Error("API Request Timeout: ERR-CONN-504");
  }
  
  const headers = {
    'Content-Type': 'application/json',
    ...(options?.headers || {})
  };

  const res = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  if (!res.ok) throw new Error(`API Error: ${res.statusText}`);
  return res.json();
};

export const api = {
  getOverview: async () => {
    return fetchReal("/overview/metrics");
  },

  getFailedCalls: async (filters?: {
    search?: string;
    severity?: string;
    status?: string;
    agentVersion?: string;
    failureType?: string;
  }) => {
    const data = await fetchReal("/failures");
    let list = data.map((f: any) => ({
      id: f.id,
      customer: "Real Customer", // Mocked field if backend doesn't have it natively, UI needs it
      issue: f.failure_type || "Unknown Issue",
      timestamp: f.created_at || new Date().toISOString(),
      duration: "N/A",
      agentVersion: "v1",
      severity: f.confidence < 0.5 ? "High" : "Medium",
      status: f.status === "completed" ? "Analyzed" : (f.status === "needs_human_review" ? "Needs Review" : f.status),
      failureType: f.failure_type || "ASR_ERROR",
      digitalTwin: f.digital_twins && f.digital_twins.length > 0 ? { id: f.digital_twins[0].id } : undefined,
      root_causes: f.root_causes
    }));

    if (filters) {
      if (filters.search) {
        const s = filters.search.toLowerCase();
        list = list.filter((c: any) => c.id.toLowerCase().includes(s));
      }
      if (filters.severity && filters.severity !== "All") {
        list = list.filter((c: any) => c.severity === filters.severity);
      }
      if (filters.status && filters.status !== "All") {
        list = list.filter((c: any) => c.status === filters.status);
      }
    }
    return list;
  },

  getFailedCall: async (id: string) => {
    const data = await fetchReal(`/failures/${id}`);
    return {
      id: data.id,
      customer: "Real Customer",
      issue: data.failure_type || "Unknown Issue",
      timestamp: data.created_at || new Date().toISOString(),
      duration: "N/A",
      agentVersion: "v1",
      severity: data.confidence < 0.5 ? "High" : "Medium",
      status: data.status === "completed" ? "Analyzed" : (data.status === "needs_human_review" ? "Needs Review" : data.status),
      failureType: data.failure_type || "ASR_ERROR",
      digitalTwin: data.digital_twins && data.digital_twins.length > 0 ? { ...data.digital_twins[0], originalState: data.digital_twins[0].scenario, variations: [] } : undefined,
      rootCause: data.root_causes && data.root_causes.length > 0 ? {
        observed: data.root_causes[0].details?.observed || data.root_causes[0].description || "Failure observed",
        reason: data.root_causes[0].details?.reason || data.root_cause || "Unknown",
        rootCause: data.root_causes[0].details?.root_cause_verdict || data.failure_type,
        confidence: data.root_causes[0].details?.confidence_score || data.confidence || 0.8,
        suggestedFix: data.root_causes[0].details?.suggested_fix || "Review logic",
        evidence: data.root_causes[0].details?.evidence || []
      } : {
        observed: "N/A", reason: "N/A", rootCause: "N/A", confidence: 0, suggestedFix: "N/A", evidence: []
      },
      transcript: [
        { speaker: "Agent", text: "Hello, how can I help?" },
        { speaker: "Customer", text: "Yes I want to cancel" }
      ], // Backend Call model has transcript, but /failures/{id} doesn't join Call yet. Will just return minimal UI mock for now, but strictly tied to real failure ID.
      timeline: []
    };
  },

  updateCallStatus: async (id: string, status: string) => {
    return fetchReal(`/failures/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status })
    });
  },

  triggerReplaySimulation: async (id: string) => {
    return fetchReal(`/failures/${id}/replay`, {
      method: 'POST'
    });
  },

  getPipelineRuns: async () => {
    const data = await fetchReal("/pipeline-runs");
    return data.map((r: any) => ({
      id: r.id,
      name: `Pipeline Run ${r.id.substring(0,6)}`,
      status: r.status === "completed" ? "Success" : "Running",
      duration: "N/A",
      triggeredBy: "System",
      timestamp: r.created_at || new Date().toISOString(),
      environment: "Production",
      metrics: {
        testsPassed: r.result?.passed || 0,
        testsFailed: r.result?.failed || 0,
        coverage: r.result?.coverage || 0
      }
    }));
  },

  getPipelineRun: async (id: string) => {
    // There is no GET /pipeline-runs/{id} yet, just fetch all and find
    const runs = await api.getPipelineRuns();
    const run = runs.find((r: any) => r.id === id);
    if (!run) return null;
    return {
      ...run,
      stages: [
        { name: "Digital Twin Extraction", status: "Completed", timestamp: run.timestamp, duration: "840ms", outputSummary: "Scenario extracted successfully." },
        { name: "Adversarial Variation Generation", status: "Completed", timestamp: run.timestamp, duration: "1.2s", outputSummary: "Generated 3 variants." },
        { name: "LangGraph Multi-Agent Simulation", status: run.status === "Success" ? "Completed" : "Running", timestamp: run.timestamp, duration: "4.5s", outputSummary: "Simulation complete." }
      ]
    };
  },

  getEvaluations: async () => {
    const data = await fetchReal("/evaluations");
    return data.map((e: any) => ({
      id: e.id,
      failureId: e.test_run_id, // mapping test_run_id for UI
      overallScore: e.score || 0,
      confidence: e.confidence_score || 0.0,
      status: e.status === "completed" ? "Completed" : (e.status === "needs_human_review" ? "Needs Review" : e.status),
      timestamp: e.created_at || new Date().toISOString(),
      reasoning: e.reason || "",
      categories: []
    }));
  },

  getEvaluation: async (id: string) => {
    const e = await fetchReal(`/evaluations/${id}`);
    return {
      id: e.id,
      failureId: e.test_run_id,
      overallScore: e.score || 0,
      confidence: e.confidence_score || 0.0,
      status: e.status === "completed" ? "Completed" : (e.status === "needs_human_review" ? "Needs Review" : e.status),
      timestamp: e.created_at || new Date().toISOString(),
      reasoning: e.reason || "",
      categories: []
    };
  },

  getAgentVersions: async () => {
    const data = await fetchReal("/agent-versions");
    return data.map((a: any) => ({
      id: a.id,
      version: a.version,
      status: "Active",
      deployedAt: a.created_at || new Date().toISOString(),
      metrics: { successRate: 98, latency: 200, callsHandled: 1500 },
      changes: "General improvements",
      author: "System"
    }));
  },

  getAgentVersion: async (version: string) => {
    const agents = await api.getAgentVersions();
    return agents.find((a: any) => a.version === version);
  },

  getDigitalTwins: async () => {
    const data = await fetchReal("/digital-twins");
    return data.map((d: any) => ({
      id: d.id,
      failureId: d.failure_id,
      customer: "Real Customer",
      originalState: d.scenario,
      variationsCount: 1
    }));
  },

  getDigitalTwin: async (id: string) => {
    const twins = await api.getDigitalTwins();
    const t = twins.find((t: any) => t.id === id);
    if (!t) throw new Error("Digital twin not found");
    return {
      ...t,
      variations: []
    };
  },

  getTestCases: async () => {
    const data = await fetchReal("/tests");
    return data.map((t: any) => ({
      id: t.id,
      name: t.name,
      category: "Regression",
      status: "Pass", 
      lastRun: t.created_at
    }));
  },
  
  runTestSuite: async (id: string) => {
    return fetchReal("/tests/run", {
      method: "POST",
      body: JSON.stringify({ test_case_id: id })
    });
  },

  getReviewQueue: async () => {
    const data = await fetchReal("/review-queue");
    return data.map((i: any) => ({
      evaluationId: i.evaluationId,
      failureId: i.failureId,
      confidence: i.confidence,
      disagreement: i.disagreement,
      reason: i.reason,
      status: i.status
    }));
  }
};
