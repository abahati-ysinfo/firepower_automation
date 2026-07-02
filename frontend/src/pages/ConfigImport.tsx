import { useState, useEffect } from "react";
import { Upload, Check, AlertTriangle } from "lucide-react";
import api from "../api/client";
import JsonEditor from "../components/JsonEditor";

export default function ConfigImport() {
  const [format, setFormat] = useState<"yaml" | "json">("yaml");
  const [content, setContent] = useState("");
  const [currentConfig, setCurrentConfig] = useState<Record<string, unknown> | null>(null);
  const [validationResult, setValidationResult] = useState<{
    valid: boolean;
    warnings?: string[];
    errors?: unknown[];
    summary?: Record<string, unknown>;
  } | null>(null);
  const [loadResult, setLoadResult] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/config/current").then((r) => {
      if (r.data && !r.data.status) {
        setCurrentConfig(r.data);
      }
    });
  }, []);

  const validate = async () => {
    setError("");
    setValidationResult(null);
    try {
      const body =
        format === "yaml"
          ? { format: "yaml", content }
          : { format: "json", content: JSON.parse(content) };
      const res = await api.post("/config/validate", body);
      setValidationResult(res.data);
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Validation failed");
    }
  };

  const loadConfig = async () => {
    setError("");
    setLoadResult(null);
    try {
      const body =
        format === "yaml"
          ? { format: "yaml", content }
          : { format: "json", content: JSON.parse(content) };
      const res = await api.post("/config/import", body);
      setLoadResult(res.data);
      // Refresh current config
      const configRes = await api.get("/config/current");
      if (configRes.data && !configRes.data.status) {
        setCurrentConfig(configRes.data);
      }
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })
        .response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Import failed");
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (ev) => {
      const text = ev.target?.result as string;
      setContent(text);
      if (file.name.endsWith(".yaml") || file.name.endsWith(".yml")) {
        setFormat("yaml");
      } else {
        setFormat("json");
      }
    };
    reader.readAsText(file);
  };

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">Config Import</h2>

      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-4">
        {/* Format tabs + file upload */}
        <div className="flex items-center justify-between mb-3">
          <div className="flex gap-1">
            <button
              onClick={() => setFormat("yaml")}
              className={`px-3 py-1 rounded text-sm ${
                format === "yaml"
                  ? "bg-blue-600 text-white"
                  : "bg-gray-800 text-gray-400"
              }`}
            >
              YAML
            </button>
            <button
              onClick={() => setFormat("json")}
              className={`px-3 py-1 rounded text-sm ${
                format === "json"
                  ? "bg-blue-600 text-white"
                  : "bg-gray-800 text-gray-400"
              }`}
            >
              JSON
            </button>
          </div>
          <label className="flex items-center gap-2 px-3 py-1.5 bg-gray-800 text-gray-400 rounded hover:bg-gray-700 text-sm cursor-pointer">
            <Upload size={14} />
            Upload File
            <input
              type="file"
              accept=".yaml,.yml,.json"
              onChange={handleFileUpload}
              className="hidden"
            />
          </label>
        </div>

        {/* Editor */}
        <JsonEditor
          value={content}
          onChange={setContent}
          height="350px"
        />

        {/* Actions */}
        <div className="flex gap-2 mt-3">
          <button
            onClick={validate}
            disabled={!content}
            className="flex items-center gap-2 px-4 py-2 bg-yellow-600/20 text-yellow-400 rounded hover:bg-yellow-600/30 text-sm disabled:opacity-50"
          >
            <AlertTriangle size={14} />
            Validate
          </button>
          <button
            onClick={loadConfig}
            disabled={!content}
            className="flex items-center gap-2 px-4 py-2 bg-green-600/20 text-green-400 rounded hover:bg-green-600/30 text-sm disabled:opacity-50"
          >
            <Check size={14} />
            Load Config
          </button>
        </div>

        {error && (
          <div className="mt-3 bg-red-500/10 border border-red-500/30 rounded p-3 text-sm text-red-400">
            {error}
          </div>
        )}
      </div>

      {/* Validation result */}
      {validationResult && (
        <div
          className={`border rounded-lg p-4 mb-4 ${
            validationResult.valid
              ? "bg-green-500/10 border-green-500/30"
              : "bg-red-500/10 border-red-500/30"
          }`}
        >
          <h3 className="font-medium mb-2">
            {validationResult.valid ? "Valid" : "Invalid"}
          </h3>
          {validationResult.warnings && validationResult.warnings.length > 0 && (
            <div className="text-xs text-yellow-400">
              {validationResult.warnings.map((w, i) => (
                <p key={i}>{w}</p>
              ))}
            </div>
          )}
          {validationResult.summary && (
            <pre className="text-xs text-gray-300 mt-2">
              {JSON.stringify(validationResult.summary, null, 2)}
            </pre>
          )}
        </div>
      )}

      {/* Load result */}
      {loadResult && (
        <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-4 mb-4">
          <h3 className="font-medium text-green-400 mb-2">Config Loaded</h3>
          <pre className="text-xs text-gray-300">
            {JSON.stringify(loadResult, null, 2)}
          </pre>
        </div>
      )}

      {/* Current config */}
      {currentConfig && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h3 className="font-medium mb-3">Current Loaded Config</h3>
          <pre className="text-xs text-gray-300 overflow-auto max-h-64">
            {JSON.stringify(currentConfig, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
