import React, { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import { api } from "../services/api";
import type { FailedCall } from "../types";
import { useStore, useMockDb } from "../store/useStore";
import { Search, Eye, AlertTriangle } from "lucide-react";

export const FailedCalls: React.FC = () => {
  const navigate = useNavigate();
  const { addToast } = useStore();

  // Dynamic refresh on mockDb updates
  const calls = useMockDb(db => db.getCalls());

  const [loading, setLoading] = useState(true);
  const [list, setList] = useState<FailedCall[]>([]);
  const [search, setSearch] = useState("");
  const [severity, setSeverity] = useState("All");
  const [status, setStatus] = useState("All");
  const [agentVersion, setAgentVersion] = useState("All");
  const [failureType, setFailureType] = useState("All");

  // Pagination
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const fetchCalls = () => {
    setLoading(true);
    api.getFailedCalls({
      search,
      severity,
      status,
      agentVersion,
      failureType
    })
      .then(res => {
        setList(res);
        setLoading(false);
      })
      .catch(err => {
        setLoading(false);
        addToast("error", err.message || "Failed to load failed calls.");
      });
  };

  useEffect(() => {
    fetchCalls();
  }, [search, severity, status, agentVersion, failureType, calls]);

  // Derived failure categories for filtering
  const categories = ["All", "Policy Misunderstood", "Tool Failure", "Escalation Failure", "Context Loss", "Authentication Failure"];

  // Paginated records
  const totalPages = Math.ceil(list.length / pageSize);
  const paginatedList = list.slice((page - 1) * pageSize, page * pageSize);

  return (
    <div className="flex flex-col gap-6 w-full animate-slide-in select-none">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold text-text-primary tracking-tight">Failed Calls</h2>
        <p className="text-xs text-text-secondary">Inspect failed agent customer interactions and trace root causes.</p>
      </div>

      {/* Filter Bar */}
      <div className="p-4 bg-surface border border-border rounded-lg flex flex-col md:flex-row md:items-center gap-3">
        {/* Search */}
        <div className="flex-1 flex items-center gap-2 bg-background border border-border rounded px-3 py-1.5 text-xs text-text-secondary focus-within:border-primary/50 transition-colors">
          <Search className="w-3.5 h-3.5" />
          <input
            type="text"
            placeholder="Search by ID, customer, issue..."
            className="flex-1 bg-transparent border-none outline-none text-text-primary placeholder:text-text-secondary font-sans"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
        </div>

        {/* Severity filter */}
        <div className="flex items-center gap-1 bg-background border border-border rounded px-2.5 py-1 text-xs">
          <span className="text-text-secondary">Severity:</span>
          <select
            className="bg-transparent border-none outline-none text-text-primary font-semibold font-sans py-0.5 cursor-pointer"
            value={severity}
            onChange={(e) => { setSeverity(e.target.value); setPage(1); }}
          >
            <option value="All">All</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
        </div>

        {/* Status filter */}
        <div className="flex items-center gap-1 bg-background border border-border rounded px-2.5 py-1 text-xs">
          <span className="text-text-secondary">Status:</span>
          <select
            className="bg-transparent border-none outline-none text-text-primary font-semibold font-sans py-0.5 cursor-pointer"
            value={status}
            onChange={(e) => { setStatus(e.target.value); setPage(1); }}
          >
            <option value="All">All</option>
            <option value="Analyzed">Analyzed</option>
            <option value="Needs Review">Needs Review</option>
            <option value="Accepted">Accepted</option>
            <option value="Rejected">Rejected</option>
            <option value="Degraded">Degraded</option>
          </select>
        </div>

        {/* Agent Version */}
        <div className="flex items-center gap-1 bg-background border border-border rounded px-2.5 py-1 text-xs">
          <span className="text-text-secondary">Agent:</span>
          <select
            className="bg-transparent border-none outline-none text-text-primary font-semibold font-sans py-0.5 cursor-pointer"
            value={agentVersion}
            onChange={(e) => { setAgentVersion(e.target.value); setPage(1); }}
          >
            <option value="All">All</option>
            <option value="V3">V3 (Active)</option>
            <option value="V2">V2 (Archived)</option>
            <option value="V1">V1 (Archived)</option>
          </select>
        </div>

        {/* Category Type */}
        <div className="flex items-center gap-1 bg-background border border-border rounded px-2.5 py-1 text-xs">
          <span className="text-text-secondary">Type:</span>
          <select
            className="bg-transparent border-none outline-none text-text-primary font-semibold font-sans py-0.5 cursor-pointer"
            value={failureType}
            onChange={(e) => { setFailureType(e.target.value); setPage(1); }}
          >
            {categories.map(c => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Main Table Grid */}
      <div className="p-5 bg-surface border border-border rounded-lg flex flex-col gap-4">
        {loading ? (
          <div className="flex flex-col gap-3 py-6">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="h-10 bg-surface-elevated rounded border border-border/40 shimmer"></div>
            ))}
          </div>
        ) : paginatedList.length === 0 ? (
          <div className="py-16 text-center border border-dashed border-border rounded-lg flex flex-col items-center justify-center gap-2">
            <AlertTriangle className="w-8 h-8 text-text-secondary" />
            <div className="text-sm font-semibold text-text-primary">No failed calls found</div>
            <div className="text-xs text-text-secondary">Modify filters or search queries.</div>
          </div>
        ) : (
          <div className="overflow-x-auto w-full">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-border text-text-secondary text-[10px] font-semibold uppercase tracking-wider">
                  <th className="py-3">Failure ID</th>
                  <th>Agent</th>
                  <th>Scenario</th>
                  <th>Customer</th>
                  <th>Root Cause Reason</th>
                  <th>Severity</th>
                  <th>Confidence</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40 text-text-secondary">
                {paginatedList.map((call) => (
                  <tr
                    key={call.id}
                    onClick={() => navigate(`/failed-calls/${call.id}`)}
                    className="hover:bg-surface-elevated/40 cursor-pointer text-text-secondary hover:text-text-primary transition-colors"
                  >
                    <td className="py-3.5 font-mono font-semibold text-text-primary">{call.id}</td>
                    <td className="font-mono text-xs font-semibold">{call.agentVersion}</td>
                    <td className="max-w-[150px] truncate">{call.issue}</td>
                    <td>{call.customer}</td>
                    <td className="max-w-[240px] truncate font-sans text-xs opacity-80">
                      {call.rootCause.rootCause}
                    </td>
                    <td>
                      <span className={`px-2 py-0.5 rounded text-[9px] font-bold border uppercase ${call.severity === "High"
                          ? "bg-danger/10 border-danger/30 text-danger"
                          : "bg-warning/10 border-warning/30 text-warning"
                        }`}>
                        {call.severity}
                      </span>
                    </td>
                    <td className="font-mono text-xs font-semibold">{call.confidence}</td>
                    <td>
                      <span className="flex items-center gap-1.5">
                        <span className={`w-1.5 h-1.5 rounded-full ${call.status === "Accepted"
                            ? "bg-success"
                            : call.status === "Needs Review"
                              ? "bg-warning"
                              : "bg-primary"
                          }`} />
                        <span>{call.status}</span>
                      </span>
                    </td>
                    <td>
                      <div className="flex gap-2" onClick={(e) => e.stopPropagation()}>
                        <Link
                          to={`/failed-calls/${call.id}`}
                          className="p-1 rounded bg-surface-elevated hover:bg-border text-text-secondary hover:text-text-primary transition-colors border border-border"
                        >
                          <Eye className="w-3.5 h-3.5" />
                        </Link>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination controls */}
        {totalPages > 1 && (
          <div className="flex justify-between items-center border-t border-border pt-4 text-xs select-none">
            <span className="text-text-secondary font-mono">
              Page {page} of {totalPages} ({list.length} calls)
            </span>
            <div className="flex gap-2">
              <button
                disabled={page === 1}
                onClick={() => setPage(page - 1)}
                className="py-1 px-3 bg-surface-elevated hover:bg-border disabled:opacity-40 border border-border rounded font-semibold text-text-primary font-sans transition-colors"
              >
                Previous
              </button>
              <button
                disabled={page === totalPages}
                onClick={() => setPage(page + 1)}
                className="py-1 px-3 bg-surface-elevated hover:bg-border disabled:opacity-40 border border-border rounded font-semibold text-text-primary font-sans transition-colors"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
