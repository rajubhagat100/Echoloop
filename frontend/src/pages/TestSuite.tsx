import React, { useState, useEffect } from "react";
import type { TestCase } from "../types";
import { api } from "../services/api";
import { useStore } from "../store/useStore";
import { Play, RefreshCw } from "lucide-react";

export const TestSuite: React.FC = () => {
  const { addToast } = useStore();
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [runProgress, setRunProgress] = useState(0); // number of completed tests
  const [activeTest, setActiveTest] = useState<TestCase | null>(null);

  const [tests, setTests] = useState<TestCase[]>([]);

  useEffect(() => {
    setLoading(true);
    api.getTestCases()
      .then(res => {
        setTests(res);
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load tests.");
      });
  }, []);

  const handleRunAll = async () => {
    if (running) return;
    setRunning(true);
    setRunProgress(0);
    
    for (let i = 0; i < tests.length; i++) {
      const currentTest = tests[i];
      setActiveTest(currentTest);
      
      try {
        await api.runTestSuite(currentTest.id);
      } catch (err) {
        console.error("Test run failed", err);
      }
      
      setRunProgress(i + 1);
      // artificial delay for UI to show progress if it's too fast
      await new Promise(resolve => setTimeout(resolve, 500));
    }
    
    setRunning(false);
    setActiveTest(null);
    addToast("success", "Regression test suite run completed.");
    
    // Refresh tests
    api.getTestCases().then(setTests);
  };

  const categories = ["All", "Policy", "Context Loss", "Tool Failure", "Recovery", "Escalation", "Payment", "Refund", "Authentication", "Voice", "Safety"];
  const [selectedCategory, setSelectedCategory] = useState("All");

  const filteredTests = tests.filter(
    t => selectedCategory === "All" || t.category === selectedCategory
  );

  // Stats
  const passed = tests.filter(t => t.status === "Pass").length;
  const failed = tests.filter(t => t.status === "Fail").length;
  const review = tests.filter(t => t.status === "Review").length;

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div className="flex justify-between items-center select-none">
        <div>
          <h2 className="text-xl font-bold text-text-primary tracking-tight">Regression Test Suite</h2>
          <p className="text-xs text-text-secondary">Execute assertion harnesses across agent prompts, instructions, and tools.</p>
        </div>
        <button
          onClick={handleRunAll}
          disabled={running}
          className="flex items-center gap-1.5 py-2 px-4 bg-primary text-text-primary text-xs font-semibold rounded hover:bg-primary/95 transition-colors shadow-lg shadow-primary/20 disabled:opacity-50"
        >
          <Play className="w-3.5 h-3.5 fill-current" />
          Run All Tests
        </button>
      </div>

      {/* Runner progress tracker banner */}
      {running && (
        <div className="p-4 bg-surface border border-primary/30 rounded-lg flex flex-col gap-3 animate-pulse-subtle">
          <div className="flex justify-between items-center text-xs">
            <span className="text-primary font-semibold flex items-center gap-2">
              <RefreshCw className="w-4 h-4 animate-spin" />
              Running 20 Regression Test Cases...
            </span>
            <span className="font-mono text-text-primary font-bold">
              Progress: {runProgress} / 20 ({Math.round((runProgress / 20) * 100)}%)
            </span>
          </div>

          <div className="w-full h-2 bg-surface-elevated rounded-full overflow-hidden border border-border/30">
            <div
              className="h-full bg-primary rounded-full transition-all duration-300"
              style={{ width: `${(runProgress / 20) * 100}%` }}
            />
          </div>

          {activeTest && (
            <div className="text-[11px] text-text-secondary font-mono">
              Active test: <span className="text-text-primary">{activeTest.id}</span> | Category: <span className="text-info">{activeTest.category}</span>
            </div>
          )}
        </div>
      )}

      {/* Aggregate Results Banner */}
      {!running && (tests.some(t => t.score !== undefined)) && (
        <div className="p-4 bg-surface border border-border rounded-lg grid grid-cols-2 sm:grid-cols-4 gap-4 text-center">
          <div className="flex flex-col gap-1 border-r border-border/60">
            <span className="text-[10px] text-text-secondary font-semibold uppercase tracking-wider">Passed</span>
            <span className="text-xl font-bold font-mono text-success">{passed}</span>
          </div>
          <div className="flex flex-col gap-1 border-r border-border/60">
            <span className="text-[10px] text-text-secondary font-semibold uppercase tracking-wider">Failed</span>
            <span className="text-xl font-bold font-mono text-danger">{failed}</span>
          </div>
          <div className="flex flex-col gap-1 border-r border-border/60">
            <span className="text-[10px] text-text-secondary font-semibold uppercase tracking-wider">Needs Review</span>
            <span className="text-xl font-bold font-mono text-warning">{review}</span>
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-[10px] text-text-secondary font-semibold uppercase tracking-wider">Average Score</span>
            <span className="text-xl font-bold font-mono text-text-primary">
              {(tests.reduce((acc, t) => acc + (t.score || 0), 0) / tests.length).toFixed(1)}/100
            </span>
          </div>
        </div>
      )}

      {/* Filter and Table Grid */}
      <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
        {/* Category selector */}
        <div className="flex flex-wrap gap-1 border-b border-border/40 pb-3 text-xs">
          {categories.map((c) => (
            <button
              key={c}
              onClick={() => setSelectedCategory(c)}
              className={`py-1.5 px-3 rounded font-semibold transition-colors ${
                selectedCategory === c
                  ? "bg-surface-elevated text-text-primary border border-border"
                  : "text-text-secondary hover:text-text-primary"
              }`}
            >
              {c}
            </button>
          ))}
        </div>

        {/* List Table */}
        {loading ? (
          <div className="flex flex-col gap-3 py-6">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-10 bg-surface-elevated rounded border border-border/40 shimmer"></div>
            ))}
          </div>
        ) : (
          <div className="overflow-x-auto w-full">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-border text-text-secondary text-[10px] font-semibold uppercase tracking-wider">
                  <th className="py-2.5">Test ID</th>
                  <th>Category</th>
                  <th>Scenario Parameter</th>
                  <th>Expected Behaviour Assertion</th>
                  <th className="text-center">Last Run</th>
                  <th className="text-center">Score</th>
                  <th className="text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40 text-text-secondary">
                {filteredTests.map((test) => {
                  let statusColor = "bg-surface-elevated border-border text-text-secondary";
                  if (test.status === "Pass") statusColor = "bg-success/10 border-success/35 text-success";
                  if (test.status === "Fail") statusColor = "bg-danger/10 border-danger/35 text-danger animate-pulse-subtle";
                  if (test.status === "Review") statusColor = "bg-warning/10 border-warning/35 text-warning";
                  if (test.status === "Running") statusColor = "bg-primary/10 border-primary/35 text-primary animate-pulse";
                  if (test.status === "Queued") statusColor = "bg-background border-border/60 text-text-secondary";

                  return (
                    <tr
                      key={test.id}
                      className="hover:bg-surface-elevated/20 text-text-secondary hover:text-text-primary transition-colors"
                    >
                      <td className="py-3.5 font-mono font-semibold text-text-primary">{test.id}</td>
                      <td>
                        <span className="font-semibold text-info">{test.category}</span>
                      </td>
                      <td className="max-w-[180px] truncate pr-4">{test.scenario}</td>
                      <td className="max-w-[280px] truncate pr-4 text-text-secondary leading-normal">
                        {test.expectedBehaviour}
                      </td>
                      <td className="text-center font-mono text-[10px]">
                        {test.lastRun || "Never"}
                      </td>
                      <td className="text-center font-mono font-semibold text-text-primary">
                        {test.score !== undefined ? `${test.score}/100` : "—"}
                      </td>
                      <td className="text-right">
                        <span className={`px-2 py-0.5 rounded text-[9px] font-bold border uppercase font-mono ${statusColor}`}>
                          {test.status}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
