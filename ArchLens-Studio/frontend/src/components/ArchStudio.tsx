"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import {
  Compass,
  FolderSearch,
  History,
  Layers,
  PlayCircle,
  Search,
  Sparkles,
} from "lucide-react";

import { ArchNodeCard, type ArchNodeData } from "@/components/ArchNodeCard";
import { InspectorPanel } from "@/components/InspectorPanel";
import {
  fetchFileContent,
  fetchScanById,
  fetchScanHistory,
  fetchSimulations,
  runScan,
} from "@/lib/api";
import type {
  ArchEdge,
  ArchNode,
  FileContentResponse,
  NodeCategory,
  ScanResult,
  ScanSummary,
  SimulationScenario,
} from "@/types/archlens";

const nodeTypes = { archNode: ArchNodeCard };

const CATEGORY_OPTIONS: Array<{ value: "all" | NodeCategory; label: string }> = [
  { value: "all", label: "All Layers" },
  { value: "frontend", label: "Frontend" },
  { value: "backend", label: "Backend" },
  { value: "database", label: "Database" },
  { value: "infra", label: "Infra" },
  { value: "agentic", label: "Agentic" },
  { value: "config", label: "Config" },
];

export function ArchStudio() {
  const [mode, setMode] = useState<"explorer" | "simulator">("explorer");
  const [pathInput, setPathInput] = useState("");
  const [scanResult, setScanResult] = useState<ScanResult | null>(null);
  const [history, setHistory] = useState<ScanSummary[]>([]);
  const [scanning, setScanning] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [categoryFilter, setCategoryFilter] = useState<"all" | NodeCategory>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [filePreview, setFilePreview] = useState<FileContentResponse | null>(null);
  const [loadingFile, setLoadingFile] = useState(false);

  const [builtinScenarios, setBuiltinScenarios] = useState<SimulationScenario[]>([]);
  const [activeScenarioId, setActiveScenarioId] = useState<string>("agent-context-loop");
  const [stepIndex, setStepIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [speedMs, setSpeedMs] = useState(1600);

  const loadInitial = useCallback(async () => {
    try {
      const [sims, hist] = await Promise.all([
        fetchSimulations(),
        fetchScanHistory().catch(() => []),
      ]);
      setBuiltinScenarios(sims);
      setHistory(hist);
      const initialScan = await runScan();
      setScanResult(initialScan);
      const updatedHist = await fetchScanHistory().catch(() => []);
      setHistory(updatedHist);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to initialize studio");
    }
  }, []);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  const allScenarios = useMemo(() => {
    const list = [...builtinScenarios];
    if (scanResult?.dynamic_flow) {
      list.unshift(scanResult.dynamic_flow);
    }
    return list;
  }, [builtinScenarios, scanResult]);

  const activeScenario = useMemo(
    () =>
      allScenarios.find((s) => s.id === activeScenarioId) ??
      allScenarios[0] ??
      null,
    [allScenarios, activeScenarioId]
  );

  // Playback timer in simulator mode
  useEffect(() => {
    if (mode !== "simulator" || !isPlaying || !activeScenario) return;
    const total = activeScenario.steps.length;
    if (stepIndex >= total - 1) {
      setIsPlaying(false);
      return;
    }
    const timer = setTimeout(() => {
      setStepIndex((prev) => Math.min(total - 1, prev + 1));
    }, speedMs);
    return () => clearTimeout(timer);
  }, [mode, isPlaying, activeScenario, stepIndex, speedMs]);

  const handleScan = async (customPath?: string) => {
    setScanning(true);
    setErrorMsg(null);
    setSelectedNodeId(null);
    setFilePreview(null);
    try {
      const target = customPath !== undefined ? customPath : pathInput;
      const result = await runScan(target);
      setScanResult(result);
      const hist = await fetchScanHistory().catch(() => []);
      setHistory(hist);
      setMode("explorer");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Scan failed");
    } finally {
      setScanning(false);
    }
  };

  const handleSelectHistory = async (scanId: string) => {
    if (!scanId) return;
    setErrorMsg(null);
    setSelectedNodeId(null);
    setFilePreview(null);
    try {
      const result = await fetchScanById(scanId);
      setScanResult(result);
      setPathInput(result.root_path);
      setMode("explorer");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not load scan");
    }
  };

  const handleSelectNode = useCallback(
    async (nodeId: string) => {
      setSelectedNodeId(nodeId);
      if (mode !== "explorer" || !scanResult) return;
      const node = scanResult.nodes.find((n) => n.id === nodeId);
      if (!node) return;
      setLoadingFile(true);
      try {
        const file = await fetchFileContent(scanResult.root_path, node.path);
        setFilePreview(file);
      } catch {
        setFilePreview(null);
      } finally {
        setLoadingFile(false);
      }
    },
    [mode, scanResult]
  );

  const activeSourceNodes: ArchNode[] =
    mode === "explorer"
      ? scanResult?.nodes ?? []
      : activeScenario?.nodes ?? [];

  const activeSourceEdges: ArchEdge[] =
    mode === "explorer"
      ? scanResult?.edges ?? []
      : activeScenario?.edges ?? [];

  const currentSimStep =
    mode === "simulator" && activeScenario
      ? activeScenario.steps[stepIndex] ?? activeScenario.steps[0]
      : null;

  const connectedIds = useMemo(() => {
    const ids = new Set<string>();
    if (!selectedNodeId) return ids;
    for (const e of activeSourceEdges) {
      if (e.source === selectedNodeId) ids.add(e.target);
      if (e.target === selectedNodeId) ids.add(e.source);
    }
    return ids;
  }, [activeSourceEdges, selectedNodeId]);

  const flowNodes: Node<ArchNodeData>[] = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return activeSourceNodes
      .filter((n) => {
        if (mode === "explorer" && categoryFilter !== "all" && n.category !== categoryFilter) {
          return false;
        }
        return true;
      })
      .map((n) => {
        const matchesSearch =
          !q ||
          n.label.toLowerCase().includes(q) ||
          n.path.toLowerCase().includes(q) ||
          n.endpoints.some((ep) => ep.toLowerCase().includes(q));
        const isSimActive = currentSimStep
          ? currentSimStep.active_nodes.includes(n.id)
          : false;
        const isConnected = selectedNodeId ? connectedIds.has(n.id) : false;
        const isDimmed =
          (mode === "explorer" && q.length > 0 && !matchesSearch) ||
          (mode === "explorer" &&
            selectedNodeId !== null &&
            selectedNodeId !== n.id &&
            !isConnected);

        return {
          id: n.id,
          type: "archNode",
          position: n.position,
          selected: n.id === selectedNodeId,
          data: {
            label: n.label,
            category: n.category,
            path: n.path,
            loc: n.loc,
            endpoints: n.endpoints,
            summary: n.summary,
            isSimActive,
            isConnected,
            isDimmed,
          },
        };
      });
  }, [
    activeSourceNodes,
    mode,
    categoryFilter,
    searchQuery,
    currentSimStep,
    selectedNodeId,
    connectedIds,
  ]);

  const visibleNodeSet = useMemo(
    () => new Set(flowNodes.map((n) => n.id)),
    [flowNodes]
  );

  const flowEdges: Edge[] = useMemo(() => {
    return activeSourceEdges
      .filter((e) => visibleNodeSet.has(e.source) && visibleNodeSet.has(e.target))
      .map((e) => {
        const isSimEdge = currentSimStep
          ? currentSimStep.active_edges.includes(e.id)
          : false;
        const isSelectedEdge =
          selectedNodeId !== null &&
          (e.source === selectedNodeId || e.target === selectedNodeId);

        const stroke = isSimEdge
          ? "#ecad0a"
          : isSelectedEdge
            ? "#209dd7"
            : "#3b4758";

        return {
          id: e.id,
          source: e.source,
          target: e.target,
          label: e.label || e.relation,
          animated: isSimEdge || isSelectedEdge,
          markerEnd: {
            type: MarkerType.ArrowClosed,
            color: stroke,
          },
          style: {
            stroke,
            strokeWidth: isSimEdge || isSelectedEdge ? 2.5 : 1.4,
          },
          labelStyle: {
            fill: isSimEdge ? "#ecad0a" : "#8b949e",
            fontSize: 10,
            fontFamily: "monospace",
          },
          labelBgStyle: {
            fill: "#0d1117",
            fillOpacity: 0.85,
          },
        };
      });
  }, [activeSourceEdges, visibleNodeSet, currentSimStep, selectedNodeId]);

  const selectedNode = useMemo(
    () => activeSourceNodes.find((n) => n.id === selectedNodeId) ?? null,
    [activeSourceNodes, selectedNodeId]
  );

  return (
    <div className="h-screen w-screen flex flex-col bg-[#0d1117] text-[#e6edf3] overflow-hidden">
      {/* Top Studio Bar */}
      <header className="h-14 shrink-0 border-b border-[#30363d] bg-[#161b22] px-4 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-[#032147] border border-[#209dd7] flex items-center justify-center">
            <Compass className="w-4 h-4 text-[#ecad0a]" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-[#e6edf3]">
              ArchLens Studio
            </h1>
            <p className="text-[11px] text-[#888888]">
              Zero-API-Key Architecture Explorer &amp; Agentic Simulator
            </p>
          </div>
        </div>

        {/* Mode Tabs */}
        <div className="flex items-center rounded-lg bg-[#0d1117] border border-[#30363d] p-1">
          <button
            type="button"
            onClick={() => {
              setIsPlaying(false);
              setMode("explorer");
            }}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              mode === "explorer"
                ? "bg-[#209dd7] text-white"
                : "text-[#888888] hover:text-[#e6edf3]"
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            Codebase Explorer
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("simulator");
              setStepIndex(0);
              setIsPlaying(false);
            }}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              mode === "simulator"
                ? "bg-[#753991] text-white"
                : "text-[#888888] hover:text-[#e6edf3]"
            }`}
          >
            <PlayCircle className="w-3.5 h-3.5" />
            Flow Simulator
          </button>
        </div>

        {/* Right Action Controls */}
        {mode === "explorer" ? (
          <div className="flex items-center gap-2">
            <div className="relative">
              <FolderSearch className="w-3.5 h-3.5 text-[#888888] absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={pathInput}
                onChange={(e) => setPathInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleScan()}
                placeholder="Local folder path (blank = self-scan)"
                aria-label="Local project folder path"
                className="w-64 rounded-lg border border-[#30363d] bg-[#0d1117] pl-8 pr-3 py-1.5 text-xs text-[#e6edf3] placeholder-[#888888] focus:outline-none focus:border-[#209dd7]"
              />
            </div>
            <button
              type="button"
              onClick={() => handleScan()}
              disabled={scanning}
              className="rounded-lg bg-[#753991] hover:bg-[#8a45ab] disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-white"
            >
              {scanning ? "Scanning..." : "Scan"}
            </button>
            <button
              type="button"
              onClick={() => {
                setPathInput("");
                handleScan("");
              }}
              className="rounded-lg border border-[#30363d] bg-[#0d1117] hover:border-[#ecad0a] px-2.5 py-1.5 text-xs text-[#ecad0a]"
            >
              Self-Scan
            </button>
            {history.length > 0 && (
              <div className="relative flex items-center">
                <History className="w-3.5 h-3.5 text-[#888888] mr-1" />
                <select
                  aria-label="Scan history"
                  value={scanResult?.scan_id ?? ""}
                  onChange={(e) => handleSelectHistory(e.target.value)}
                  className="max-w-[150px] rounded-lg border border-[#30363d] bg-[#0d1117] px-2 py-1.5 text-xs text-[#e6edf3]"
                >
                  {history.map((h) => (
                    <option key={h.scan_id} value={h.scan_id}>
                      {h.project_name} ({h.total_files})
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-[#ecad0a]" />
            <select
              aria-label="Simulation scenario"
              value={activeScenario?.id ?? ""}
              onChange={(e) => {
                setActiveScenarioId(e.target.value);
                setStepIndex(0);
                setIsPlaying(false);
              }}
              className="rounded-lg border border-[#30363d] bg-[#0d1117] px-3 py-1.5 text-xs text-[#e6edf3]"
            >
              {allScenarios.map((s) => (
                <option key={s.id} value={s.id}>
                  [{s.category}] {s.name}
                </option>
              ))}
            </select>
          </div>
        )}
      </header>

      {/* Secondary Metrics & Filter Bar */}
      <div className="h-11 shrink-0 border-b border-[#30363d] bg-[#0d1117] px-4 flex items-center justify-between gap-3 text-xs">
        {mode === "explorer" ? (
          <>
            <div className="flex items-center gap-1.5 overflow-x-auto">
              {CATEGORY_OPTIONS.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setCategoryFilter(opt.value)}
                  className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors ${
                    categoryFilter === opt.value
                      ? "bg-[#032147] text-[#58c4f6] border border-[#209dd7]/50"
                      : "text-[#888888] hover:text-[#e6edf3]"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-3">
              {scanResult && (
                <div className="hidden lg:flex items-center gap-2 text-[11px] text-[#888888]">
                  <span>
                    <strong className="text-[#e6edf3]">
                      {scanResult.metrics.total_files}
                    </strong>{" "}
                    files
                  </span>
                  <span>
                    <strong className="text-[#e6edf3]">
                      {scanResult.metrics.total_loc}
                    </strong>{" "}
                    LOC
                  </span>
                  <span>
                    <strong className="text-[#209dd7]">
                      {scanResult.metrics.endpoints_count}
                    </strong>{" "}
                    endpoints
                  </span>
                  <span>
                    <strong className="text-[#c084fc]">
                      {scanResult.metrics.agentic_files_count}
                    </strong>{" "}
                    agentic specs
                  </span>
                  {scanResult.detected_stack.slice(0, 4).map((tech) => (
                    <span
                      key={tech}
                      className="rounded bg-[#161b22] border border-[#30363d] px-1.5 py-0.5 text-[10px] text-[#ecad0a]"
                    >
                      {tech}
                    </span>
                  ))}
                </div>
              )}

              <div className="relative">
                <Search className="w-3.5 h-3.5 text-[#888888] absolute left-2 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Filter nodes..."
                  aria-label="Filter graph nodes"
                  className="w-44 rounded-md border border-[#30363d] bg-[#161b22] pl-7 pr-2 py-1 text-xs text-[#e6edf3] placeholder-[#888888] focus:outline-none focus:border-[#209dd7]"
                />
              </div>
            </div>
          </>
        ) : (
          <div className="flex items-center justify-between w-full text-[#888888]">
            <span>
              Interactive step-by-step execution trace. Use Play or click any step in the timeline.
            </span>
            {activeScenario && (
              <span className="font-mono text-[#ecad0a]">
                {activeScenario.nodes.length} nodes / {activeScenario.steps.length} steps
              </span>
            )}
          </div>
        )}
      </div>

      {errorMsg && (
        <div className="bg-red-950/70 border-b border-red-700 px-4 py-2 text-xs text-red-200 flex justify-between items-center">
          <span>{errorMsg}</span>
          <button
            type="button"
            onClick={() => setErrorMsg(null)}
            className="underline text-red-100"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Main Canvas + Right Inspector */}
      <div className="flex-1 flex min-h-0">
        <div className="flex-1 h-full relative">
          <ReactFlow
            nodes={flowNodes}
            edges={flowEdges}
            nodeTypes={nodeTypes}
            onNodeClick={(_, node) => handleSelectNode(node.id)}
            onPaneClick={() => setSelectedNodeId(null)}
            fitView
            minZoom={0.2}
            maxZoom={1.8}
          >
            <Background color="#21262d" gap={20} />
            <Controls />
            <MiniMap
              nodeColor={(n) => {
                const cat = (n.data as ArchNodeData | undefined)?.category;
                if (cat === "frontend") return "#209dd7";
                if (cat === "backend") return "#10b981";
                if (cat === "database") return "#ecad0a";
                if (cat === "agentic") return "#753991";
                if (cat === "infra") return "#06b6d4";
                return "#64748b";
              }}
            />
          </ReactFlow>
        </div>

        {mode === "explorer" ? (
          <InspectorPanel
            mode="explorer"
            selectedNode={selectedNode}
            allNodes={activeSourceNodes}
            edges={activeSourceEdges}
            filePreview={filePreview}
            loadingFile={loadingFile}
            onSelectNode={handleSelectNode}
          />
        ) : (
          <InspectorPanel
            mode="simulator"
            scenario={activeScenario}
            stepIndex={stepIndex}
            isPlaying={isPlaying}
            speedMs={speedMs}
            onTogglePlay={() => setIsPlaying((p) => !p)}
            onStep={(delta) => {
              setIsPlaying(false);
              setStepIndex((prev) =>
                Math.max(
                  0,
                  Math.min((activeScenario?.steps.length ?? 1) - 1, prev + delta)
                )
              );
            }}
            onReset={() => {
              setIsPlaying(false);
              setStepIndex(0);
            }}
            onJumpToStep={(idx) => {
              setIsPlaying(false);
              setStepIndex(idx);
            }}
            onChangeSpeed={setSpeedMs}
          />
        )}
      </div>
    </div>
  );
}
