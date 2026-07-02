import { useEffect, useState } from "react";
import api from "../api/client";
import StatusBadge from "../components/StatusBadge";
import type { SessionStatus, SessionHistoryItem } from "../types";

export default function Sessions() {
  const [session, setSession] = useState<SessionStatus | null>(null);
  const [history, setHistory] = useState<SessionHistoryItem[]>([]);
  const [form, setForm] = useState({
    base_url: "https://192.168.100.50",
    username: "admin",
    password: "",
    ssl_verify: false,
    timeout_seconds: 30,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const refresh = () => {
    api.get("/session/status").then((r) => setSession(r.data));
    api.get("/session/history").then((r) => setHistory(r.data));
  };

  useEffect(() => {
    refresh();
  }, []);

  const handleLogin = async () => {
    setLoading(true);
    setError("");
    try {
      await api.post("/session/login", form);
      refresh();
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(
        typeof detail === "string"
          ? detail
          : JSON.stringify(detail || "Login failed")
      );
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    await api.post("/session/logout");
    refresh();
  };

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">Session Manager</h2>

      {/* Active session */}
      {session?.status === "connected" ? (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-medium">Active Session</h3>
            <StatusBadge status="connected" size="md" />
          </div>
          <div className="grid grid-cols-2 gap-4 text-sm mb-4">
            <div>
              <span className="text-gray-500">Firewall:</span>{" "}
              <span className="font-mono">{session.base_url}</span>
            </div>
            <div>
              <span className="text-gray-500">User:</span> {session.username}
            </div>
            <div>
              <span className="text-gray-500">Connected:</span>{" "}
              {session.connected_at
                ? new Date(session.connected_at).toLocaleString()
                : "N/A"}
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="px-4 py-2 bg-red-600/20 text-red-400 rounded hover:bg-red-600/30 text-sm"
          >
            Disconnect
          </button>
        </div>
      ) : (
        /* Login form */
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-6">
          <h3 className="font-medium mb-4">Connect to Firewall</h3>
          {error && (
            <div className="bg-red-500/10 border border-red-500/30 rounded p-3 mb-4 text-sm text-red-400">
              {error}
            </div>
          )}
          <div className="space-y-3">
            <div>
              <label className="block text-xs text-gray-400 mb-1">
                Firewall URL
              </label>
              <input
                type="text"
                value={form.base_url}
                onChange={(e) =>
                  setForm({ ...form, base_url: e.target.value })
                }
                className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm font-mono focus:border-blue-500 focus:outline-none"
                placeholder="https://192.168.100.50"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Username
                </label>
                <input
                  type="text"
                  value={form.username}
                  onChange={(e) =>
                    setForm({ ...form, username: e.target.value })
                  }
                  className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs text-gray-400 mb-1">
                  Password
                </label>
                <input
                  type="password"
                  value={form.password}
                  onChange={(e) =>
                    setForm({ ...form, password: e.target.value })
                  }
                  className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                />
              </div>
            </div>
            <div className="flex items-center gap-4">
              <label className="flex items-center gap-2 text-sm text-gray-400">
                <input
                  type="checkbox"
                  checked={form.ssl_verify}
                  onChange={(e) =>
                    setForm({ ...form, ssl_verify: e.target.checked })
                  }
                  className="rounded"
                />
                Verify SSL
              </label>
              <div className="flex items-center gap-2">
                <label className="text-sm text-gray-400">Timeout (s):</label>
                <input
                  type="number"
                  value={form.timeout_seconds}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      timeout_seconds: parseInt(e.target.value) || 30,
                    })
                  }
                  className="w-20 bg-gray-800 border border-gray-700 rounded px-2 py-1 text-sm focus:border-blue-500 focus:outline-none"
                />
              </div>
            </div>
            <button
              onClick={handleLogin}
              disabled={loading || !form.password}
              className="px-6 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50 text-sm"
            >
              {loading ? "Connecting..." : "Connect"}
            </button>
          </div>
        </div>
      )}

      {/* Session history */}
      {history.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h3 className="font-medium mb-3">Session History</h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left p-2 text-gray-400 text-xs">
                  Firewall
                </th>
                <th className="text-left p-2 text-gray-400 text-xs">User</th>
                <th className="text-left p-2 text-gray-400 text-xs">
                  Connected
                </th>
                <th className="text-left p-2 text-gray-400 text-xs">Status</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h, idx) => (
                <tr key={idx} className="border-b border-gray-800">
                  <td className="p-2 font-mono text-xs">{h.base_url}</td>
                  <td className="p-2">{h.username}</td>
                  <td className="p-2 text-xs text-gray-400">
                    {new Date(h.connected_at).toLocaleString()}
                  </td>
                  <td className="p-2">
                    <StatusBadge status={h.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
