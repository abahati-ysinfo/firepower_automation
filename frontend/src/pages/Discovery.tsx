import { useState } from "react";
import { Search, RefreshCw } from "lucide-react";
import api from "../api/client";
import ObjectTable from "../components/ObjectTable";
import StatusBadge from "../components/StatusBadge";
import type { DiscoveryResult, PreflightResult } from "../types";

const TABS = ["interfaces", "zones", "networks", "routes", "bgp"] as const;

export default function Discovery() {
  const [discovery, setDiscovery] = useState<DiscoveryResult | null>(null);
  const [preflight, setPreflight] = useState<PreflightResult | null>(null);
  const [activeTab, setActiveTab] = useState<string>("interfaces");
  const [loading, setLoading] = useState(false);
  const [preflightLoading, setPreflightLoading] = useState(false);
  const [error, setError] = useState("");

  const runDiscovery = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.post("/discovery/run");
      setDiscovery(res.data);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : JSON.stringify(detail || "Discovery failed"));
    } finally {
      setLoading(false);
    }
  };

  const runPreflight = async () => {
    setPreflightLoading(true);
    try {
      const res = await api.post("/preflight/run");
      setPreflight(res.data);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : JSON.stringify(detail || "Preflight failed"));
    } finally {
      setPreflightLoading(false);
    }
  };

  const getTabData = () => {
    if (!discovery) return [];
    const map = discovery.object_map;
    switch (activeTab) {
      case "interfaces":
        return map.interfaces;
      case "zones":
        return map.security_zones;
      case "networks":
        return map.networks;
      case "routes":
        return map.static_routes;
      default:
        return [];
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">Discovery</h2>
        <div className="flex gap-2">
          <button
            onClick={runPreflight}
            disabled={preflightLoading}
            className="flex items-center gap-2 px-4 py-2 bg-yellow-600/20 text-yellow-400 rounded hover:bg-yellow-600/30 text-sm disabled:opacity-50"
          >
            {preflightLoading ? "Running..." : "Preflight Check"}
          </button>
          <button
            onClick={runDiscovery}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm disabled:opacity-50"
          >
            {loading ? (
              <RefreshCw size={16} className="animate-spin" />
            ) : (
              <Search size={16} />
            )}
            {loading ? "Discovering..." : "Run Discovery"}
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded p-3 mb-4 text-sm text-red-400">
          {error}
        </div>
      )}

      {/* Preflight results */}
      {preflight && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-4">
          <div className="flex items-center gap-2 mb-3">
            <h3 className="font-medium">Preflight Checks</h3>
            <StatusBadge status={preflight.status} size="md" />
          </div>
          <div className="space-y-2">
            {preflight.checks.map((check, idx) => (
              <div key={idx} className="flex items-center justify-between text-sm">
                <span className="text-gray-400">{check.check}</span>
                <div className="flex items-center gap-2">
                  <span className="text-xs text-gray-500">{check.detail}</span>
                  <StatusBadge status={check.status} />
                </div>
              </div>
            ))}
          </div>
          {preflight.warnings.length > 0 && (
            <div className="mt-3 p-2 bg-yellow-500/10 rounded text-xs text-yellow-400">
              {preflight.warnings.map((w, i) => (
                <p key={i}>{w}</p>
              ))}
            </div>
          )}
          {preflight.errors.length > 0 && (
            <div className="mt-3 p-2 bg-red-500/10 rounded text-xs text-red-400">
              {preflight.errors.map((e, i) => (
                <p key={i}>{e}</p>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Discovery results */}
      {discovery && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg overflow-hidden">
          <div className="flex items-center gap-2 p-4 border-b border-gray-800">
            <StatusBadge status={discovery.status} size="md" />
            {discovery.warnings.length > 0 && (
              <span className="text-xs text-yellow-400">
                {discovery.warnings.length} warning(s)
              </span>
            )}
          </div>

          {/* Tabs */}
          <div className="flex border-b border-gray-800">
            {TABS.map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-4 py-2 text-sm capitalize transition-colors ${
                  activeTab === tab
                    ? "border-b-2 border-blue-400 text-blue-400"
                    : "text-gray-400 hover:text-gray-200"
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          {/* Tab content */}
          <div className="p-4">
            {activeTab === "bgp" ? (
              <pre className="text-xs text-gray-300 overflow-auto">
                {discovery.object_map.bgp
                  ? JSON.stringify(discovery.object_map.bgp, null, 2)
                  : "No BGP object found"}
              </pre>
            ) : (
              <ObjectTable items={getTabData()} />
            )}
          </div>

          {/* Warnings */}
          {discovery.warnings.length > 0 && (
            <div className="p-4 border-t border-gray-800">
              {discovery.warnings.map((w, i) => (
                <p key={i} className="text-xs text-yellow-400">
                  {w}
                </p>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
