import { useState, useEffect } from "react";
import { RefreshCw, Download } from "lucide-react";
import api from "../api/client";

interface RunLogEntry {
  filename: string;
  size_bytes: number;
  run_id: string;
}

export default function Logs() {
  const [runs, setRuns] = useState<RunLogEntry[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [logContent, setLogContent] = useState("");
  const [apiHistory, setApiHistory] = useState<{
    requests: unknown[];
    responses: unknown[];
  } | null>(null);
  const [activeTab, setActiveTab] = useState<"run" | "api">("run");
  const [loading, setLoading] = useState(false);

  const loadRuns = async () => {
    const res = await api.get("/logs/runs");
    setRuns(res.data.runs);
  };

  const loadRunLog = async (runId: string) => {
    setLoading(true);
    try {
      const res = await api.get(`/logs/runs/${runId}`);
      setLogContent(res.data.content);
      setSelectedRunId(runId);
    } finally {
      setLoading(false);
    }
  };

  const loadApiHistory = async () => {
    setLoading(true);
    try {
      const res = await api.get("/logs/api-history");
      setApiHistory(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRuns();
  }, []);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">Logs</h2>
        <button
          onClick={loadRuns}
          className="flex items-center gap-2 px-3 py-1.5 bg-gray-800 text-gray-400 rounded hover:bg-gray-700 text-sm"
        >
          <RefreshCw size={14} />
          Refresh
        </button>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 mb-4">
        <button
          onClick={() => setActiveTab("run")}
          className={`px-3 py-1.5 rounded text-sm ${
            activeTab === "run"
              ? "bg-blue-600 text-white"
              : "bg-gray-800 text-gray-400"
          }`}
        >
          Run Logs
        </button>
        <button
          onClick={() => {
            setActiveTab("api");
            loadApiHistory();
          }}
          className={`px-3 py-1.5 rounded text-sm ${
            activeTab === "api"
              ? "bg-blue-600 text-white"
              : "bg-gray-800 text-gray-400"
          }`}
        >
          API History
        </button>
      </div>

      {activeTab === "run" && (
        <div className="grid grid-cols-3 gap-4">
          {/* Run list */}
          <div className="bg-gray-900 border border-gray-800 rounded-lg p-3">
            <h3 className="text-sm text-gray-400 mb-2">Runs</h3>
            {runs.length === 0 ? (
              <p className="text-xs text-gray-500">No logs yet</p>
            ) : (
              <div className="space-y-1">
                {runs.map((run) => (
                  <button
                    key={run.run_id}
                    onClick={() => loadRunLog(run.run_id)}
                    className={`w-full text-left px-2 py-1.5 rounded text-xs transition-colors ${
                      selectedRunId === run.run_id
                        ? "bg-blue-600/20 text-blue-400"
                        : "text-gray-400 hover:bg-gray-800"
                    }`}
                  >
                    <span className="font-mono">{run.run_id}</span>
                    <span className="text-gray-600 ml-2">
                      ({(run.size_bytes / 1024).toFixed(1)}KB)
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Log content */}
          <div className="col-span-2 bg-gray-900 border border-gray-800 rounded-lg p-3">
            {loading ? (
              <p className="text-gray-500 text-sm">Loading...</p>
            ) : logContent ? (
              <pre className="text-xs text-gray-300 whitespace-pre-wrap overflow-auto max-h-[70vh] font-mono">
                {logContent}
              </pre>
            ) : (
              <p className="text-gray-500 text-sm">
                Select a run log to view
              </p>
            )}
          </div>
        </div>
      )}

      {activeTab === "api" && apiHistory && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h3 className="font-medium mb-3">
            API Requests ({apiHistory.requests.length})
          </h3>
          <div className="space-y-2 max-h-[70vh] overflow-auto">
            {apiHistory.requests.map((req, idx) => {
              const r = req as Record<string, unknown>;
              const resp = apiHistory.responses[idx] as
                | Record<string, unknown>
                | undefined;
              return (
                <details
                  key={idx}
                  className="bg-gray-800 rounded p-2"
                >
                  <summary className="cursor-pointer text-sm flex items-center justify-between">
                    <span className="font-mono text-xs">
                      {String(r.method)} {String(r.url)}
                    </span>
                    <span className="text-xs text-gray-500">
                      {resp ? `${String(resp.status_code)}` : ""}
                    </span>
                  </summary>
                  <div className="mt-2 text-xs">
                    <p className="text-gray-500 mb-1">Request:</p>
                    <pre className="text-gray-300 overflow-auto max-h-32">
                      {JSON.stringify(r.body, null, 2)}
                    </pre>
                    {resp && (
                      <>
                        <p className="text-gray-500 mt-2 mb-1">Response:</p>
                        <pre className="text-gray-300 overflow-auto max-h-32">
                          {JSON.stringify(resp.body, null, 2)}
                        </pre>
                      </>
                    )}
                  </div>
                </details>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
