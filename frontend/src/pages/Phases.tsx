import { useState } from "react";
import { Play, Eye, Rocket, CheckCircle } from "lucide-react";
import api from "../api/client";
import StatusBadge from "../components/StatusBadge";
import DiffViewer from "../components/DiffViewer";
import type { PhasePlan, PhaseResult, DeployStatus } from "../types";

const PHASES = ["zones", "subinterfaces", "networks", "routes", "bgp"] as const;

export default function Phases() {
  const [selectedPhase, setSelectedPhase] = useState<string>("zones");
  const [plan, setPlan] = useState<PhasePlan | null>(null);
  const [result, setResult] = useState<PhaseResult | null>(null);
  const [deployStatus, setDeployStatus] = useState<DeployStatus | null>(null);
  const [verifyResult, setVerifyResult] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState("");
  const [error, setError] = useState("");

  const runPlan = async (phase: string) => {
    setLoading("plan");
    setError("");
    setPlan(null);
    setResult(null);
    try {
      const res = await api.post(`/phases/${phase}/plan`);
      setPlan(res.data);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : JSON.stringify(detail || "Plan failed"));
    } finally {
      setLoading("");
    }
  };

  const runApply = async (phase: string) => {
    setLoading("apply");
    setError("");
    setResult(null);
    try {
      const res = await api.post(`/phases/${phase}/apply`);
      setResult(res.data);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : JSON.stringify(detail || "Apply failed"));
    } finally {
      setLoading("");
    }
  };

  const runApplyAll = async () => {
    setLoading("apply-all");
    setError("");
    try {
      const res = await api.post("/phases/apply-all");
      setResult({
        phase: "all",
        status: res.data.status,
        created: [],
        skipped: [],
        updated: [],
        conflicts: [],
        errors: [],
        deploy_required: true,
      });
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : JSON.stringify(detail || "Apply all failed"));
    } finally {
      setLoading("");
    }
  };

  const runDeploy = async () => {
    setLoading("deploy");
    setError("");
    try {
      const res = await api.post("/deploy/start");
      setDeployStatus(res.data);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : JSON.stringify(detail || "Deploy failed"));
    } finally {
      setLoading("");
    }
  };

  const runVerify = async () => {
    setLoading("verify");
    setError("");
    try {
      const res = await api.post("/verify/run");
      setVerifyResult(res.data);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : JSON.stringify(detail || "Verify failed"));
    } finally {
      setLoading("");
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">Phase Runner</h2>
        <div className="flex gap-2">
          <button
            onClick={runApplyAll}
            disabled={loading !== ""}
            className="flex items-center gap-2 px-4 py-2 bg-green-600/20 text-green-400 rounded hover:bg-green-600/30 text-sm disabled:opacity-50"
          >
            <Play size={16} />
            Apply All
          </button>
          <button
            onClick={runDeploy}
            disabled={loading !== ""}
            className="flex items-center gap-2 px-4 py-2 bg-orange-600/20 text-orange-400 rounded hover:bg-orange-600/30 text-sm disabled:opacity-50"
          >
            <Rocket size={16} />
            Deploy
          </button>
          <button
            onClick={runVerify}
            disabled={loading !== ""}
            className="flex items-center gap-2 px-4 py-2 bg-purple-600/20 text-purple-400 rounded hover:bg-purple-600/30 text-sm disabled:opacity-50"
          >
            <CheckCircle size={16} />
            Verify
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded p-3 mb-4 text-sm text-red-400">
          {error}
        </div>
      )}

      {/* Phase stepper */}
      <div className="flex gap-2 mb-6">
        {PHASES.map((phase) => (
          <button
            key={phase}
            onClick={() => {
              setSelectedPhase(phase);
              setPlan(null);
              setResult(null);
            }}
            className={`px-4 py-2 rounded text-sm capitalize transition-colors ${
              selectedPhase === phase
                ? "bg-blue-600 text-white"
                : "bg-gray-800 text-gray-400 hover:bg-gray-700"
            }`}
          >
            {phase}
          </button>
        ))}
      </div>

      {/* Phase actions */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-4">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-medium capitalize">{selectedPhase}</h3>
          <div className="flex gap-2">
            <button
              onClick={() => runPlan(selectedPhase)}
              disabled={loading !== ""}
              className="flex items-center gap-2 px-3 py-1.5 bg-blue-600/20 text-blue-400 rounded hover:bg-blue-600/30 text-sm disabled:opacity-50"
            >
              <Eye size={14} />
              {loading === "plan" ? "Planning..." : "Plan"}
            </button>
            <button
              onClick={() => runApply(selectedPhase)}
              disabled={loading !== ""}
              className="flex items-center gap-2 px-3 py-1.5 bg-green-600/20 text-green-400 rounded hover:bg-green-600/30 text-sm disabled:opacity-50"
            >
              <Play size={14} />
              {loading === "apply" ? "Applying..." : "Apply"}
            </button>
          </div>
        </div>

        {/* Plan results */}
        {plan && (
          <div className="mb-4">
            <div className="flex items-center gap-2 mb-2">
              <h4 className="text-sm text-gray-400">Plan Result</h4>
              {plan.deploy_required && (
                <span className="text-xs text-yellow-400">Deploy required</span>
              )}
            </div>
            <DiffViewer items={plan.items} />
            {plan.warnings.length > 0 && (
              <div className="mt-2 p-2 bg-yellow-500/10 rounded text-xs text-yellow-400">
                {plan.warnings.map((w, i) => (
                  <p key={i}>{w}</p>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Apply results */}
        {result && (
          <div>
            <div className="flex items-center gap-2 mb-2">
              <h4 className="text-sm text-gray-400">Apply Result</h4>
              <StatusBadge status={result.status} />
            </div>
            <div className="grid grid-cols-4 gap-3 text-sm">
              <div className="bg-gray-800 rounded p-2">
                <span className="text-gray-500 text-xs">Created</span>
                <p className="text-green-400">{result.created.length}</p>
              </div>
              <div className="bg-gray-800 rounded p-2">
                <span className="text-gray-500 text-xs">Skipped</span>
                <p className="text-gray-400">{result.skipped.length}</p>
              </div>
              <div className="bg-gray-800 rounded p-2">
                <span className="text-gray-500 text-xs">Conflicts</span>
                <p className="text-red-400">{result.conflicts.length}</p>
              </div>
              <div className="bg-gray-800 rounded p-2">
                <span className="text-gray-500 text-xs">Errors</span>
                <p className="text-red-400">{result.errors.length}</p>
              </div>
            </div>
            {result.errors.length > 0 && (
              <div className="mt-2 p-2 bg-red-500/10 rounded text-xs text-red-400">
                {result.errors.map((e, i) => (
                  <p key={i}>{e}</p>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Deploy status */}
      {deployStatus && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-4">
          <div className="flex items-center gap-2 mb-2">
            <h3 className="font-medium">Deployment</h3>
            <StatusBadge status={deployStatus.status} size="md" />
          </div>
          <p className="text-sm text-gray-400">{deployStatus.message}</p>
        </div>
      )}

      {/* Verify results */}
      {verifyResult && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h3 className="font-medium mb-3">Verification</h3>
          <pre className="text-xs text-gray-300 overflow-auto max-h-64">
            {JSON.stringify(verifyResult, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
