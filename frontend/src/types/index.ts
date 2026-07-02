export interface SessionStatus {
  status: "connected" | "disconnected";
  base_url?: string;
  username?: string;
  connected_at?: string;
}

export interface SessionHistoryItem {
  base_url: string;
  username: string;
  connected_at: string;
  disconnected_at?: string;
  status: string;
}

export interface LoginRequest {
  base_url: string;
  username: string;
  password: string;
  ssl_verify: boolean;
  timeout_seconds: number;
}

export interface ObjectMapEntry {
  id: string;
  name: string;
  type: string;
  raw: Record<string, unknown>;
}

export interface ObjectMap {
  virtual_router_id?: string;
  virtual_router_name?: string;
  parent_interface_id?: string;
  parent_interface_name?: string;
  interfaces: ObjectMapEntry[];
  security_zones: ObjectMapEntry[];
  networks: ObjectMapEntry[];
  static_routes: ObjectMapEntry[];
  bgp?: Record<string, unknown>;
}

export interface DiscoveryResult {
  status: string;
  object_map: ObjectMap;
  warnings: string[];
}

export interface DiffItem {
  object_name: string;
  object_type: string;
  action: "skip" | "create" | "update" | "conflict";
  details: string;
  existing?: Record<string, unknown>;
  desired?: Record<string, unknown>;
}

export interface PhasePlan {
  phase: string;
  items: DiffItem[];
  deploy_required: boolean;
  warnings: string[];
  conflicts: DiffItem[];
}

export interface PhaseResult {
  phase: string;
  status: string;
  created: string[];
  skipped: string[];
  updated: string[];
  conflicts: string[];
  errors: string[];
  deploy_required: boolean;
}

export interface PreflightResult {
  status: "pass" | "warn" | "fail";
  checks: Array<{
    check: string;
    status: string;
    detail: string;
  }>;
  warnings: string[];
  errors: string[];
  pending_changes_exist: boolean;
}

export interface WorkbenchRequest {
  method: string;
  url_path: string;
  json_body?: Record<string, unknown>;
}

export interface WorkbenchResponse {
  status_code: number;
  headers: Record<string, string>;
  body: unknown;
  elapsed_ms: number;
}

export interface WorkbenchHistoryItem {
  timestamp: string;
  method: string;
  url_path: string;
  status_code: number;
  request_body?: Record<string, unknown>;
  response_body: unknown;
  elapsed_ms: number;
}

export interface DeployStatus {
  status: string;
  job_id?: string;
  message: string;
  details: Record<string, unknown>;
}
