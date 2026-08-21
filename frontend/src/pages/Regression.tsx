import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useStore, useMockDb } from "../store/useStore";
import { mockDb } from "../services/mockDb";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from "recharts";
import { ShieldCheck, Play } from "lucide-react";

export const Regression: React.FC = () => {
  const navigate = useNavigate();
  const { isNetworkDown, addToast } = useStore();
  const [loading, setLoading] = useState(true);

  // Sync state statefully from mockDb
  const calls = useMockDb(db => db.getCalls());

  useEffect(() => {
    setLoading(false);
  }, [calls]);

  if (loading) {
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
        <FallbackStatusPanel onRetrySuccess={() => setLoading(false)} />
        <div className="opacity-55 pointer-events-none border border-border rounded-lg p-6">
          <div className="h-64 bg-surface rounded"></div>
        </div>
      </div>
    );
  }

  // Helper Fallback component wrapper in case network is down
  function FallbackStatusPanel({ onRetrySuccess }: { onRetrySuccess: any }) {
    return (
      <div className="p-4 bg-danger/10 border border-danger/20 rounded text-xs">
        Evaluation service unavailable. <button onClick={onRetrySuccess} className="underline text-primary">Retry</button>
      </div>
    );
  }

  // Version Pass Rate Chart Data (V1 -> V2 -> V3 success)
  const chartData = [
    { name: "V1", passRate: 72 },
    { name: "V2", passRate: 84 },
    { name: "V3", passRate: 91 }
  ];

  // Failure cases mapped to version matrix
  const matrixData = [
    { id: "FC-1024", desc: "Refund policy exception mismatch", v1: "FAIL", v2: "FAIL", v3: "PASS", current: "PASS", active: true },
    { id: "FC-1023", desc: "Checkout API webhook latency timeout", v1: "FAIL", v2: "PASS", v3: "PASS", current: "PASS", active: true },
    { id: "FC-1022", desc: "Platinum tier routing SLA ignore", v1: "FAIL", v2: "FAIL", v3: "FAIL", current: "Needs Review", active: true },
    { id: "FC-1021", desc: "Duplicate payment check timed out", v1: "FAIL", v2: "FAIL", v3: "PASS", current: "PASS", active: true },
    { id: "FC-1020", desc: "Address fields database validation syntax", v1: "FAIL", v2: "PASS", v3: "PASS", current: "PASS", active: true }
  ];

  const handleRunAgainstLatest = (callId: string) => {
    addToast("info", `Executing evaluation regression script for ${callId} against V3...`);
    mockDb.triggerReplaySimulation(
      callId,
      "v2",
      () => {},
      () => {
        addToast("success", `Regression verified. ${callId} is protected under V3.`);
      }
    );
  };

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">Regression Memory</h2>
        <p className="text-xs text-text-secondary">Verify historical failure cases and monitor pass rates across active agent versions.</p>
      </div>

      {/* Split chart row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch">
        {/* Pass rate lines */}
        <div className="lg:col-span-2 p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
          <div>
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Pass Rate Curve Trends</h4>
            <p className="text-[10px] text-text-secondary mt-0.5">Continuous regression improvement (V1 → V2 → V3).</p>
          </div>
          
          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData} margin={{ top: 10, right: 10, left: -25, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#252D3A" opacity={0.3} />
                <XAxis dataKey="name" stroke="#9AA4B2" fontSize={10} className="font-mono" tickLine={false} />
                <YAxis stroke="#9AA4B2" fontSize={10} className="font-mono" tickLine={false} domain={[50, 100]} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0E131D", borderColor: "#252D3A", borderRadius: "4px" }}
                  labelStyle={{ color: "#F5F7FA", fontSize: "11px", fontWeight: "bold" }}
                />
                <Line type="monotone" dataKey="passRate" stroke="#7C5CFF" strokeWidth={2} dot={{ fill: "#7C5CFF", r: 5 }} name="Pass Rate (%)" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Regression Memory definition card */}
        <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3 text-xs leading-relaxed">
          <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2.5 flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-success" />
            Regression Memory System
          </h4>
          <p className="text-text-secondary">
            EchoLoop automatically converts verified conversational failures into testing assertions.
          </p>
          <div className="p-3 bg-surface-elevated border border-border rounded flex flex-col gap-1 font-mono text-[10px] text-text-secondary">
            <div>• Database: <span className="text-text-primary">94 Failures Protected</span></div>
            <div>• Auto-triggers: <span className="text-text-primary">Enabled on Commit</span></div>
            <div>• Assertions: <span className="text-text-primary">Dynamic LLM Consensus</span></div>
          </div>
        </div>
      </div>

      {/* Regression Matrix */}
      <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
        <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider border-b border-border pb-2.5">
          Version Regression Matrix
        </h4>
        
        <div className="overflow-x-auto w-full">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-border text-text-secondary text-[10px] font-semibold uppercase tracking-wider">
                <th className="py-2.5">Failure ID</th>
                <th>Assertion Requirement</th>
                <th className="text-center">V1</th>
                <th className="text-center">V2</th>
                <th className="text-center">V3</th>
                <th className="text-center">Current</th>
                <th className="text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/40 text-text-secondary">
              {matrixData.map((row) => (
                <tr
                  key={row.id}
                  onClick={() => navigate(`/failed-calls/${row.id}`)}
                  className="hover:bg-surface-elevated/30 cursor-pointer text-text-secondary hover:text-text-primary transition-colors"
                >
                  <td className="py-3.5 font-mono font-semibold text-text-primary">{row.id}</td>
                  <td className="max-w-[200px] truncate pr-4">{row.desc}</td>
                  
                  {/* V1 cell */}
                  <td className="text-center">
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-danger/10 border border-danger/25 text-danger font-mono">
                      {row.v1}
                    </span>
                  </td>
                  
                  {/* V2 cell */}
                  <td className="text-center">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border font-mono ${
                      row.v2 === "PASS"
                        ? "bg-success/10 border-success/25 text-success"
                        : "bg-danger/10 border-danger/25 text-danger"
                    }`}>
                      {row.v2}
                    </span>
                  </td>

                  {/* V3 cell */}
                  <td className="text-center">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border font-mono ${
                      row.v3 === "PASS"
                        ? "bg-success/10 border-success/25 text-success"
                        : "bg-danger/10 border-danger/25 text-danger"
                    }`}>
                      {row.v3}
                    </span>
                  </td>

                  {/* Current cell */}
                  <td className="text-center">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border font-mono ${
                      row.current === "PASS"
                        ? "bg-success/10 border-success/25 text-success animate-pulse-subtle"
                        : "bg-warning/10 border-warning/25 text-warning"
                    }`}>
                      {row.current}
                    </span>
                  </td>

                  <td className="text-right" onClick={(e) => e.stopPropagation()}>
                    <button
                      onClick={() => handleRunAgainstLatest(row.id)}
                      className="py-1 px-2.5 bg-surface-elevated border border-border hover:bg-border text-[10px] font-semibold text-text-primary rounded transition-colors flex items-center gap-1 ml-auto"
                    >
                      <Play className="w-3 h-3" />
                      Run Test
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
