import React, { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { useStore } from "../store/useStore";
import { FallbackStatusPanel } from "../components/FallbackStatusPanel";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell
} from "recharts";
import {
  ArrowUpRight,
  Coins
} from "lucide-react";

export const Overview: React.FC = () => {
  const navigate = useNavigate();
  const { isNetworkDown, addToast } = useStore();
  const [timeRange, setTimeRange] = useState<"7d" | "30d" | "90d">("7d");
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<any>(null);

  const [calls, setCalls] = useState<any[]>([]);
  const [runs, setRuns] = useState<any[]>([]);
  const [evals, setEvals] = useState<any[]>([]);

  // Fetch overview data statefully
  const fetchOverview = () => {
    setLoading(true);
    
    Promise.all([
      api.getOverview(),
      api.getFailedCalls(),
      api.getPipelineRuns(),
      api.getEvaluations()
    ]).then(([res, c, r, e]) => {
      setData(res);
      setCalls(c);
      setRuns(r);
      setEvals(e);
      setLoading(false);
    }).catch((err) => {
      setLoading(false);
      addToast("error", err.message || "Failed to load overview data.");
    });
  };

  useEffect(() => {
    fetchOverview();
  }, [isNetworkDown]); // Fetch on updates or simulated outages

  if (loading && !data) {
    return (
      <div className="flex flex-col gap-6 w-full animate-pulse">
        <div className="h-10 w-48 bg-surface-elevated rounded"></div>
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-24 bg-surface-elevated rounded border border-border"></div>
          ))}
        </div>
        <div className="h-32 bg-surface-elevated rounded border border-border"></div>
      </div>
    );
  }

  // Network offline state
  if (isNetworkDown) {
    return (
      <div className="flex flex-col gap-6">
        <FallbackStatusPanel type="network" onRetrySuccess={fetchOverview} />
        {data && (
          <div className="opacity-55 pointer-events-none">
            <div className="flex flex-col gap-6">
              {/* Dummy container representing normal overview state blurred out */}
              <div className="h-32 bg-surface-elevated rounded border border-border"></div>
            </div>
          </div>
        )}
      </div>
    );
  }

  const { failedCount, avgScore, highRiskCount, testCasesCount, loop, usage } = data;

  // Chart Data: Evaluation trend over time (fluctuating)
  const chartData7d = [
    { date: "May 20", score: 81, confidence: 0.84 },
    { date: "May 21", score: 83, confidence: 0.86 },
    { date: "May 22", score: 82, confidence: 0.85 },
    { date: "May 23", score: 85, confidence: 0.88 },
    { date: "May 24", score: 84, confidence: 0.87 },
    { date: "May 25", score: 86, confidence: 0.89 },
    { date: "May 26", score: avgScore, confidence: 0.88 }
  ];

  const chartData30d = [
    { date: "May 01", score: 76, confidence: 0.80 },
    { date: "May 05", score: 79, confidence: 0.82 },
    { date: "May 10", score: 80, confidence: 0.83 },
    { date: "May 15", score: 82, confidence: 0.85 },
    { date: "May 20", score: 83, confidence: 0.86 },
    { date: "May 26", score: avgScore, confidence: 0.88 }
  ];

  const currentChartData = timeRange === "7d" ? chartData7d : chartData30d;

  // Root Cause Distribution data
  const rootCauseDistribution = [
    { name: "Policy Misunderstood", value: 12, color: "#7C5CFF" },
    { name: "Tool Failure", value: 8, color: "#EF4444" },
    { name: "Context Loss", value: 6, color: "#38BDF8" },
    { name: "Escalation Failure", value: 4, color: "#F59E0B" }
  ];

  // Active platform risks
  const activeRisks: any[] = [];
  if (calls && calls.length > 0) {
    activeRisks.push({ id: calls[0].id.substring(0, 8), type: "High confidence failure", label: calls[0].issue, severity: calls[0].severity, link: `/failed-calls/${calls[0].id}` });
  }
  if (evals && evals.length > 0) {
    activeRisks.push({ id: evals[0].id.substring(0, 8), type: "Low confidence evaluation", label: "Model disagreement", severity: evals[0].status, link: `/evaluations/${evals[0].id}` });
  }
  if (calls && calls.length > 1) {
    activeRisks.push({ id: calls[1].id.substring(0, 8), type: "Model degradation warning", label: "Recovery score dropped", severity: "Medium", link: `/failed-calls/${calls[1].id}` });
  }

  // Recent Failed Calls (first 4 items)
  const recentCalls = calls.slice(0, 4);

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in">
      {/* Page Header */}
      <div className="flex justify-between items-center select-none">
        <div>
          <h2 className="text-xl font-bold text-text-primary tracking-tight">Overview</h2>
          <p className="text-xs text-text-secondary">Monitor agent reliability, failures, and evaluation performance.</p>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-4">
        {/* KPI 1 */}
        <div className="p-4 bg-surface border border-border rounded-lg flex flex-col gap-2">
          <span className="text-[10px] uppercase font-mono text-text-secondary font-bold">Failed Calls</span>
          <div className="flex justify-between items-baseline">
            <span className="text-2xl font-bold font-mono text-text-primary">{failedCount}</span>
            <span className="text-xs text-danger font-semibold font-mono">+12%</span>
          </div>
          <span className="text-[9px] text-text-secondary font-sans mt-0.5">vs last 7 days</span>
        </div>

        {/* KPI 2 */}
        <div className="p-4 bg-surface border border-border rounded-lg flex flex-col gap-2">
          <span className="text-[10px] uppercase font-mono text-text-secondary font-bold">Pipeline Runs</span>
          <div className="flex justify-between items-baseline">
            <span className="text-2xl font-bold font-mono text-text-primary">{runs.length}</span>
            <span className="text-xs text-success font-semibold font-mono">100% OK</span>
          </div>
          <span className="text-[9px] text-text-secondary font-sans mt-0.5">Active integrations</span>
        </div>

        {/* KPI 3 */}
        <div className="p-4 bg-surface border border-border rounded-lg flex flex-col gap-2">
          <span className="text-[10px] uppercase font-mono text-text-secondary font-bold">Average Score</span>
          <div className="flex justify-between items-baseline">
            <span className="text-2xl font-bold font-mono text-text-primary">{avgScore}</span>
            <span className="text-xs text-success font-semibold font-mono">+2.4%</span>
          </div>
          <span className="text-[9px] text-text-secondary font-sans mt-0.5">Mean evaluator score</span>
        </div>

        {/* KPI 4 */}
        <div className="p-4 bg-surface border border-border rounded-lg flex flex-col gap-2">
          <span className="text-[10px] uppercase font-mono text-text-secondary font-bold">High Risk Failures</span>
          <div className="flex justify-between items-baseline">
            <span className="text-2xl font-bold font-mono text-text-primary">{highRiskCount}</span>
            <span className="text-xs text-danger font-semibold font-mono">18 review</span>
          </div>
          <span className="text-[9px] text-text-secondary font-sans mt-0.5">Require prompt attention</span>
        </div>

        {/* KPI 5 */}
        <div className="p-4 bg-surface border border-border rounded-lg flex flex-col gap-2">
          <span className="text-[10px] uppercase font-mono text-text-secondary font-bold">Regression Tests</span>
          <div className="flex justify-between items-baseline">
            <span className="text-2xl font-bold font-mono text-text-primary">{testCasesCount}</span>
            <span className="text-xs text-text-secondary font-semibold font-mono">Pass: 16</span>
          </div>
          <span className="text-[9px] text-text-secondary font-sans mt-0.5">Harness assertions</span>
        </div>
      </div>

      {/* Reliability Loop section */}
      <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
        <div>
          <h3 className="text-sm font-semibold text-text-primary tracking-tight">EchoLoop Reliability Loop</h3>
          <p className="text-[11px] text-text-secondary mt-0.5">
            Operational pipeline tracking the regression lifecycle from failure captures to regression suite memory protection.
          </p>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-6 gap-2 pt-2">
          {[
            { label: "Failed Capture", count: loop.failed, path: "/failed-calls", color: "border-danger/30 text-danger bg-danger/5" },
            { label: "Analyzed Causes", count: loop.analyzed, path: "/failed-calls", color: "border-warning/30 text-warning bg-warning/5" },
            { label: "Twins Created", count: loop.twins, path: "/digital-twins", color: "border-info/30 text-info bg-info/5" },
            { label: "Replayed runs", count: loop.replayed, path: "/pipeline-runs", color: "border-primary/30 text-primary bg-primary/5" },
            { label: "Evals Completed", count: loop.evaluated, path: "/evaluations", color: "border-primary/30 text-primary bg-primary/5" },
            { label: "Protected Memory", count: loop.protected, path: "/test-suite", color: "border-success/30 text-success bg-success/5" }
          ].map((step) => (
            <div
              key={step.label}
              onClick={() => navigate(step.path)}
              className={`p-3.5 border rounded flex flex-col items-center justify-center text-center cursor-pointer hover:-translate-y-0.5 transition-transform duration-200 ${step.color}`}
            >
              <span className="text-[10px] font-bold text-text-secondary uppercase select-none tracking-wider">{step.label}</span>
              <span className="text-xl font-bold font-mono mt-1.5">{step.count}</span>
            </div>
          ))}
        </div>
        <div className="text-[11px] text-text-secondary flex justify-between items-center select-none pt-1">
          <span>* 18 failures currently require manual reviewer attention.</span>
          <Link to="/review-queue" className="text-primary hover:underline font-semibold flex items-center gap-0.5">
            Open review queue <ArrowUpRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Score Trend chart */}
        <div className="lg:col-span-2 p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
          <div className="flex justify-between items-center select-none">
            <div>
              <h4 className="text-sm font-semibold text-text-primary">Evaluation Score Trends</h4>
              <p className="text-[11px] text-text-secondary">Fluctuations in agent outputs under adversarial evaluation conditions.</p>
            </div>
            <div className="flex border border-border rounded p-0.5 bg-background text-[10px]">
              {["7d", "30d"].map(t => (
                <button
                  key={t}
                  onClick={() => setTimeRange(t as any)}
                  className={`px-2.5 py-1 rounded font-semibold transition-colors ${
                    timeRange === t ? "bg-surface text-text-primary border border-border" : "text-text-secondary hover:text-text-primary"
                  }`}
                >
                  {t === "7d" ? "7 Days" : "30 Days"}
                </button>
              ))}
            </div>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={currentChartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#252D3A" opacity={0.3} />
                <XAxis dataKey="date" stroke="#9AA4B2" fontSize={10} className="font-mono" tickLine={false} />
                <YAxis stroke="#9AA4B2" fontSize={10} className="font-mono" tickLine={false} domain={[60, 100]} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0E131D", borderColor: "#252D3A", borderRadius: "4px" }}
                  labelStyle={{ color: "#F5F7FA", fontSize: "11px", fontWeight: "bold" }}
                  itemStyle={{ color: "#7C5CFF", fontSize: "11px" }}
                />
                <Line type="monotone" dataKey="score" stroke="#7C5CFF" strokeWidth={2} dot={{ fill: "#7C5CFF", r: 4 }} activeDot={{ r: 6 }} name="Score" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* AI Usage / Budget & Root Cause */}
        <div className="flex flex-col gap-6">
          {/* Cost Tracker Card */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
            <div className="flex justify-between items-center border-b border-border pb-2.5">
              <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider flex items-center gap-1.5">
                <Coins className="w-4 h-4 text-primary" />
                AI Usage & Token Budget
              </h4>
              <span className="text-[10px] text-text-secondary font-mono font-semibold">Live cost</span>
            </div>
            
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="p-2.5 bg-surface-elevated border border-border rounded">
                <span className="text-text-secondary text-[10px]">Today's Cost</span>
                <div className="text-lg font-bold font-mono text-text-primary mt-0.5">${usage.dailyCost.toFixed(2)}</div>
              </div>
              <div className="p-2.5 bg-surface-elevated border border-border rounded">
                <span className="text-text-secondary text-[10px]">Replay/Eval Cost</span>
                <div className="text-lg font-bold font-mono text-text-primary mt-0.5">
                  ${(usage.replayCost + usage.evaluationCost).toFixed(2)}
                </div>
              </div>
            </div>

            <div className="flex flex-col gap-1.5 mt-2 select-none">
              <div className="flex justify-between text-xs text-text-secondary">
                <span>Monthly Budget Utilization</span>
                <span className="font-mono text-text-primary font-semibold">
                  ${usage.monthlyCost.toFixed(0)} / ${usage.monthlyBudget.toFixed(0)}
                </span>
              </div>
              <div className="w-full h-1.5 bg-surface-elevated rounded-full overflow-hidden border border-border/30">
                <div
                  className="h-full rounded-full bg-primary transition-all duration-500"
                  style={{ width: `${(usage.monthlyCost / usage.monthlyBudget) * 100}%` }}
                />
              </div>
            </div>
          </div>

          {/* Root Cause Distribution card */}
          <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
            <div>
              <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Root Causes</h4>
              <p className="text-[10px] text-text-secondary mt-0.5">Failure types frequency classification.</p>
            </div>
            <div className="h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={rootCauseDistribution} layout="vertical" margin={{ left: -10, right: 10, top: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#252D3A" opacity={0.3} horizontal={false} />
                  <XAxis type="number" stroke="#9AA4B2" fontSize={10} className="font-mono" tickLine={false} />
                  <YAxis dataKey="name" type="category" stroke="#9AA4B2" fontSize={9} tickLine={false} width={80} />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0E131D", borderColor: "#252D3A", borderRadius: "4px" }}
                    itemStyle={{ fontSize: "11px" }}
                  />
                  <Bar dataKey="value" fill="#7C5CFF" radius={[0, 4, 4, 0]} barSize={10}>
                    {rootCauseDistribution.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>

      {/* Risks & Recent Calls Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Failed Calls */}
        <div className="lg:col-span-2 p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
          <div className="flex justify-between items-center border-b border-border pb-2.5">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Recent Failed Calls</h4>
            <Link to="/failed-calls" className="text-[10px] text-primary hover:underline font-semibold">
              View all calls
            </Link>
          </div>
          
          <div className="overflow-x-auto w-full">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-border text-text-secondary text-[10px] font-semibold uppercase tracking-wider">
                  <th className="py-2.5">ID</th>
                  <th>Customer</th>
                  <th>Issue</th>
                  <th>Time</th>
                  <th>Severity</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40 text-text-secondary select-none">
                {recentCalls.map((call) => (
                  <tr
                    key={call.id}
                    onClick={() => navigate(`/failed-calls/${call.id}`)}
                    className="hover:bg-surface-elevated/40 cursor-pointer text-text-secondary hover:text-text-primary transition-colors"
                  >
                    <td className="py-3 font-mono font-semibold text-text-primary">{call.id}</td>
                    <td>{call.customer}</td>
                    <td className="max-w-[200px] truncate">{call.issue}</td>
                    <td className="font-mono text-[10px]">{call.time}</td>
                    <td>
                      <span className={`px-2 py-0.5 rounded text-[9px] font-bold border uppercase ${
                        call.severity === "High"
                          ? "bg-danger/10 border-danger/30 text-danger"
                          : "bg-warning/10 border-warning/30 text-warning"
                      }`}>
                        {call.severity}
                      </span>
                    </td>
                    <td>
                      <span className="flex items-center gap-1.5">
                        <span className={`w-1.5 h-1.5 rounded-full ${
                          call.status === "Accepted"
                            ? "bg-success"
                            : call.status === "Needs Review"
                            ? "bg-warning"
                            : "bg-primary"
                        }`} />
                        <span>{call.status}</span>
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Current Risks Panel */}
        <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-3">
          <div className="border-b border-border pb-2.5">
            <h4 className="text-xs font-semibold text-text-primary uppercase tracking-wider">Current Risks Alert Board</h4>
          </div>
          
          <div className="flex flex-col gap-3">
            {activeRisks.map((risk) => (
              <div
                key={risk.id}
                onClick={() => navigate(risk.link)}
                className="p-3 bg-surface-elevated border border-border hover:border-text-secondary/30 rounded flex justify-between items-start cursor-pointer hover:bg-surface-elevated/80 transition-all duration-200"
              >
                <div className="flex flex-col gap-1">
                  <span className="text-[10px] font-bold text-text-secondary uppercase font-mono">{risk.type}</span>
                  <span className="text-xs font-semibold text-text-primary">{risk.label}</span>
                  <span className="text-[10px] text-text-secondary mt-1 font-mono">{risk.id}</span>
                </div>
                <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold border uppercase ${
                  risk.severity === "High" || risk.severity === "Needs review"
                    ? "bg-danger/10 border-danger/20 text-danger"
                    : "bg-warning/10 border-warning/20 text-warning"
                }`}>
                  {risk.severity}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Sync Status Footer */}
      <div className="text-[10px] font-mono text-text-secondary border-t border-border pt-4 flex justify-between items-center select-none">
        <span>Platform Connection Status: ● Operational</span>
        <span>Last synchronization: Just now</span>
      </div>
    </div>
  );
};
