import type {
  FileContentResponse,
  ScanResult,
  ScanSummary,
  SimulationScenario,
} from "@/types/archlens";

const API_BASE =
  typeof window !== "undefined" && window.location.port === "3000"
    ? "http://localhost:8000"
    : "";

export async function runScan(path?: string): Promise<ScanResult> {
  const res = await fetch(`${API_BASE}/api/scan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path: path?.trim() || null }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Scan failed" }));
    throw new Error(err.detail || "Scan failed");
  }
  return res.json();
}

export async function fetchScanHistory(): Promise<ScanSummary[]> {
  const res = await fetch(`${API_BASE}/api/scans`);
  if (!res.ok) throw new Error("Failed to load scan history");
  return res.json();
}

export async function fetchScanById(scanId: string): Promise<ScanResult> {
  const res = await fetch(`${API_BASE}/api/scans/${encodeURIComponent(scanId)}`);
  if (!res.ok) throw new Error("Failed to load saved scan");
  return res.json();
}

export async function fetchFileContent(
  root: string,
  relPath: string
): Promise<FileContentResponse> {
  const params = new URLSearchParams({ root, rel_path: relPath });
  const res = await fetch(`${API_BASE}/api/file?${params.toString()}`);
  if (!res.ok) throw new Error("Failed to load file preview");
  return res.json();
}

export async function fetchSimulations(): Promise<SimulationScenario[]> {
  const res = await fetch(`${API_BASE}/api/simulations`);
  if (!res.ok) throw new Error("Failed to load simulations");
  return res.json();
}
