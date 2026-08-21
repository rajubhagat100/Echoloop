import { HashRouter, Routes, Route, Navigate } from "react-router-dom";
import { AppShell } from "./components/AppShell";

// Page imports
import { Overview } from "./pages/Overview";
import { FailedCalls } from "./pages/FailedCalls";
import { FailedCallDetail } from "./pages/FailedCallDetail";
import { PipelineRuns } from "./pages/PipelineRuns";
import { PipelineRunDetail } from "./pages/PipelineRunDetail";
import { DigitalTwins } from "./pages/DigitalTwins";
import { DigitalTwinDetail } from "./pages/DigitalTwinDetail";
import { ReplayPage } from "./pages/ReplayPage";
import { Evaluations } from "./pages/Evaluations";
import { EvaluationDetail } from "./pages/EvaluationDetail";
import { Regression } from "./pages/Regression";
import { TestSuite } from "./pages/TestSuite";
import { Agents } from "./pages/Agents";
import { AgentDetail } from "./pages/AgentDetail";
import { ReviewQueue } from "./pages/ReviewQueue";
import { Settings } from "./pages/Settings";

export default function App() {
  return (
    <HashRouter>
      <AppShell>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/failed-calls" element={<FailedCalls />} />
          <Route path="/failed-calls/:id" element={<FailedCallDetail />} />
          <Route path="/pipeline-runs" element={<PipelineRuns />} />
          <Route path="/pipeline-runs/:id" element={<PipelineRunDetail />} />
          <Route path="/digital-twins" element={<DigitalTwins />} />
          <Route path="/digital-twins/:id" element={<DigitalTwinDetail />} />
          <Route path="/replays/:id" element={<ReplayPage />} />
          <Route path="/evaluations" element={<Evaluations />} />
          <Route path="/evaluations/:id" element={<EvaluationDetail />} />
          <Route path="/regression" element={<Regression />} />
          <Route path="/test-suite" element={<TestSuite />} />
          <Route path="/agents" element={<Agents />} />
          <Route path="/agents/:id" element={<AgentDetail />} />
          <Route path="/review-queue" element={<ReviewQueue />} />
          <Route path="/settings" element={<Settings />} />
          {/* Catch-all redirect */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AppShell>
    </HashRouter>
  );
}
