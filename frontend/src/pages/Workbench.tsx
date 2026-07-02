import { useState, useEffect } from "react";
import { Send, Clock } from "lucide-react";
import api from "../api/client";
import JsonEditor from "../components/JsonEditor";
import StatusBadge from "../components/StatusBadge";
import type { WorkbenchHistoryItem } from "../types";

const METHODS = ["GET", "POST", "PUT", "DELETE"];

export default function Workbench() {
  const [method, setMethod] = useState("GET");
  const [urlPath, setUrlPath] = useState("/api/fdm/latest/");
  const [requestBody, setRequestBody] = useState("{}");
  const [response, setResponse] = useState<{
    status_code: number;
    body: unknown;
    elapsed_ms: number;
  } | null>(null);
  const [history, setHistory] = useState<WorkbenchHistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadHistory = () => {
    api.get("/workbench/history").then((r) => setHistory(r.data));
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const execute = async () => {
    setLoading(true);
    setError("");
    setResponse(null);
    try {
      let jsonBody = null;
      if (method !== "GET" && requestBody.trim() !== "{}" && requestBody.trim() !== "") {
        try {
          jsonBody = JSON.parse(requestBody);
        } catch {
          setError("Invalid JSON in request body");
          setLoading(false);
          return;
        }
      }

      const res = await api.post("/workbench/execute", {
        method,
        url_path: urlPath,
        json_body: jsonBody,
      });
      setResponse(res.data);
      loadHistory();
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : JSON.stringify(detail || "Request failed"));
    } finally {
      setLoading(false);
    }
  };

  const loadFromHistory = (item: WorkbenchHistoryItem) => {
    setMethod(item.method);
    setUrlPath(item.url_path);
    if (item.request_body) {
      setRequestBody(JSON.stringify(item.request_body, null, 2));
    }
  };

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">REST API Workbench</h2>

      {/* Request builder */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-4">
        <div className="flex gap-2 mb-3">
          <select
            value={method}
            onChange={(e) => setMethod(e.target.value)}
            className="bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm font-mono focus:border-blue-500 focus:outline-none"
          >
            {METHODS.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
          <input
            type="text"
            value={urlPath}
            onChange={(e) => setUrlPath(e.target.value)}
            className="flex-1 bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm font-mono focus:border-blue-500 focus:outline-none"
            placeholder="/api/fdm/latest/..."
          />
          <button
            onClick={execute}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50 text-sm"
          >
            <Send size={16} />
            {loading ? "Sending..." : "Send"}
          </button>
        </div>

        {/* Request body (for POST/PUT) */}
        {method !== "GET" && method !== "DELETE" && (
          <div className="mb-3">
            <label className="block text-xs text-gray-400 mb-1">
              Request Body (JSON)
            </label>
            <JsonEditor
              value={requestBody}
              onChange={setRequestBody}
              height="200px"
            />
          </div>
        )}

        {error && (
          <div className="bg-red-500/10 border border-red-500/30 rounded p-3 text-sm text-red-400">
            {error}
          </div>
        )}
      </div>

      {/* Response */}
      {response && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-4">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <h3 className="font-medium">Response</h3>
              <StatusBadge
                status={response.status_code < 400 ? "success" : "failed"}
                size="md"
              />
            </div>
            <div className="flex items-center gap-2 text-xs text-gray-500">
              <span>Status: {response.status_code}</span>
              <span>{response.elapsed_ms.toFixed(0)}ms</span>
            </div>
          </div>
          <JsonEditor
            value={JSON.stringify(response.body, null, 2)}
            onChange={() => {}}
            height="300px"
            readOnly
          />
        </div>
      )}

      {/* History */}
      {history.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h3 className="font-medium mb-3 flex items-center gap-2">
            <Clock size={16} className="text-gray-500" />
            History
          </h3>
          <div className="space-y-2 max-h-64 overflow-auto">
            {history
              .slice()
              .reverse()
              .map((item, idx) => (
                <button
                  key={idx}
                  onClick={() => loadFromHistory(item)}
                  className="w-full text-left bg-gray-800 rounded p-2 hover:bg-gray-700 transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs px-1.5 py-0.5 bg-gray-700 rounded">
                        {item.method}
                      </span>
                      <span className="text-xs font-mono text-gray-300 truncate max-w-md">
                        {item.url_path}
                      </span>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <StatusBadge
                        status={item.status_code < 400 ? "success" : "failed"}
                      />
                      <span>{item.elapsed_ms.toFixed(0)}ms</span>
                    </div>
                  </div>
                </button>
              ))}
          </div>
        </div>
      )}
    </div>
  );
}
