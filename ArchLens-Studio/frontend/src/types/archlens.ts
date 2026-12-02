export type NodeCategory =
  | "infra"
  | "frontend"
  | "backend"
  | "database"
  | "agentic"
  | "config";

export type EdgeRelation =
  | "imports"
  | "calls"
  | "exposes"
  | "configures"
  | "persists"
  | "flows";

export interface ArchNode {
  id: string;
  label: string;
  category: NodeCategory;
  path: string;
  loc: number;
  language: string;
  endpoints: string[];
  summary: string;
  position: { x: number; y: number };
  details: Record<string, unknown>;
}

export interface ArchEdge {
  id: string;
  source: string;
  target: string;
  relation: EdgeRelation;
  label: string;
}

export interface ScanMetrics {
  total_files: number;
  total_loc: number;
  languages: Record<string, number>;
  endpoints_count: number;
  agentic_files_count: number;
  docker_services_count: number;
}

export interface SimulationStep {
  step_index: number;
  title: string;
  description: string;
  active_nodes: string[];
  active_edges: string[];
  telemetry: Record<string, string | number>;
  payload_preview: string;
}

export interface SimulationScenario {
  id: string;
  name: string;
  category: string;
  description: string;
  nodes: ArchNode[];
  edges: ArchEdge[];
  steps: SimulationStep[];
}

export interface ScanResult {
  scan_id: string;
  project_name: string;
  root_path: string;
  scanned_at: string;
  nodes: ArchNode[];
  edges: ArchEdge[];
  metrics: ScanMetrics;
  detected_stack: string[];
  dynamic_flow: SimulationScenario | null;
}

export interface ScanSummary {
  scan_id: string;
  project_name: string;
  root_path: string;
  scanned_at: string;
  total_files: number;
  total_loc: number;
}

export interface FileContentResponse {
  path: string;
  language: string;
  loc: number;
  content: string;
}
