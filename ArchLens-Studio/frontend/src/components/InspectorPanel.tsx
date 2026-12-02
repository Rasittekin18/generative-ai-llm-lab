"use client";

import {
  ArrowLeft,
  ArrowRight,
  Code2,
  GitBranch,
  Pause,
  Play,
  RotateCcw,
  SkipBack,
  SkipForward,
  Terminal,
} from "lucide-react";
import type {
  ArchEdge,
  ArchNode,
  FileContentResponse,
  SimulationScenario,
} from "@/types/archlens";

interface ExplorerInspectorProps {
  mode: "explorer";
  selectedNode: ArchNode | null;
  allNodes: ArchNode[];
  edges: ArchEdge[];
  filePreview: FileContentResponse | null;
  loadingFile: boolean;
  onSelectNode: (nodeId: string) => void;
}

interface SimulatorInspectorProps {
  mode: "simulator";
  scenario: SimulationScenario | null;
  stepIndex: number;
  isPlaying: boolean;
  speedMs: number;
  onTogglePlay: () => void;
  onStep: (delta: number) => void;
  onReset: () => void;
  onJumpToStep: (idx: number) => void;
  onChangeSpeed: (ms: number) => void;
}

type InspectorPanelProps = ExplorerInspectorProps | SimulatorInspectorProps;

export function InspectorPanel(props: InspectorPanelProps) {
  if (props.mode === "simulator") {
    const {
      scenario,
      stepIndex,
      isPlaying,
      speedMs,
      onTogglePlay,
      onStep,
      onReset,
      onJumpToStep,
      onChangeSpeed,
    } = props;

    if (!scenario) {
      return (
        <aside className="w-[390px] shrink-0 border-l border-[#30363d] bg-[#161b22] p-5 text-sm text-[#888888]">
          Select a simulation scenario to begin.
        </aside>
      );
    }

    const activeStep = scenario.steps[stepIndex] ?? scenario.steps[0];
    const totalSteps = scenario.steps.length;
    const contextPct =
      typeof activeStep?.telemetry?.context_used_pct === "number"
        ? activeStep.telemetry.context_used_pct
        : null;

    return (
      <aside className="w-[390px] shrink-0 border-l border-[#30363d] bg-[#161b22] flex flex-col overflow-hidden">
        <div className="p-4 border-b border-[#30363d]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#ecad0a]">
            {scenario.category}
          </div>
          <h2 className="text-base font-bold text-[#e6edf3] mt-0.5">
            {scenario.name}
          </h2>
          <p className="text-xs text-[#888888] mt-1">{scenario.description}</p>

          <div className="mt-4 flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={onReset}
                title="Reset"
                aria-label="Reset simulation"
                className="p-2 rounded-lg border border-[#30363d] bg-[#0d1117] hover:bg-[#21262d] text-[#e6edf3]"
              >
                <RotateCcw className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => onStep(-1)}
                disabled={stepIndex <= 0}
                title="Previous step"
                aria-label="Previous step"
                className="p-2 rounded-lg border border-[#30363d] bg-[#0d1117] hover:bg-[#21262d] disabled:opacity-40 text-[#e6edf3]"
              >
                <SkipBack className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={onTogglePlay}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#753991] hover:bg-[#8a45ab] text-white text-xs font-semibold"
              >
                {isPlaying ? (
                  <>
                    <Pause className="w-3.5 h-3.5" /> Pause
                  </>
                ) : (
                  <>
                    <Play className="w-3.5 h-3.5" /> Play
                  </>
                )}
              </button>
              <button
                type="button"
                onClick={() => onStep(1)}
                disabled={stepIndex >= totalSteps - 1}
                title="Next step"
                aria-label="Next step"
                className="p-2 rounded-lg border border-[#30363d] bg-[#0d1117] hover:bg-[#21262d] disabled:opacity-40 text-[#e6edf3]"
              >
                <SkipForward className="w-4 h-4" />
              </button>
            </div>

            <select
              aria-label="Simulation speed"
              value={speedMs}
              onChange={(e) => onChangeSpeed(Number(e.target.value))}
              className="rounded-lg border border-[#30363d] bg-[#0d1117] px-2 py-1.5 text-xs text-[#e6edf3]"
            >
              <option value={2600}>0.5x</option>
              <option value={1600}>1x</option>
              <option value={900}>2x</option>
            </select>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {activeStep && (
            <div className="rounded-xl border border-[#ecad0a]/60 bg-[#0d1117] p-3.5">
              <div className="flex items-center justify-between text-[11px] text-[#ecad0a] font-semibold">
                <span>
                  STEP {stepIndex + 1} OF {totalSteps}
                </span>
                <span>ACTIVE</span>
              </div>
              <h3 className="text-sm font-bold text-[#e6edf3] mt-1">
                {activeStep.title}
              </h3>
              <p className="text-xs text-[#c9d1d9] mt-1.5 leading-relaxed">
                {activeStep.description}
              </p>

              {contextPct !== null && (
                <div className="mt-3">
                  <div className="flex justify-between text-[11px] text-[#888888] mb-1">
                    <span>Context Window Usage</span>
                    <span className="font-mono text-[#ecad0a]">{contextPct}%</span>
                  </div>
                  <div className="h-2 w-full rounded-full bg-[#21262d] overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-[#209dd7] to-[#ecad0a] transition-all duration-300"
                      style={{ width: `${Math.min(100, contextPct)}%` }}
                    />
                  </div>
                </div>
              )}

              {activeStep.payload_preview && (
                <div className="mt-3 rounded-lg bg-[#161b22] border border-[#30363d] p-2.5">
                  <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-[#888888] mb-1">
                    <Terminal className="w-3 h-3" /> Execution Trace
                  </div>
                  <pre className="text-[11px] font-mono text-[#58c4f6] whitespace-pre-wrap break-words">
                    {activeStep.payload_preview}
                  </pre>
                </div>
              )}

              {Object.keys(activeStep.telemetry).length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {Object.entries(activeStep.telemetry).map(([k, v]) => (
                    <span
                      key={k}
                      className="rounded-md bg-[#032147] px-2 py-0.5 text-[10px] font-mono text-[#e6edf3]"
                    >
                      {k}: {String(v)}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}

          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-[#888888] mb-2">
              Timeline
            </div>
            <div className="space-y-1.5">
              {scenario.steps.map((s, idx) => {
                const isCurrent = idx === stepIndex;
                return (
                  <button
                    key={s.step_index}
                    type="button"
                    onClick={() => onJumpToStep(idx)}
                    className={`w-full text-left rounded-lg px-3 py-2 text-xs border transition-colors ${
                      isCurrent
                        ? "border-[#ecad0a] bg-[#ecad0a]/10 text-[#e6edf3] font-semibold"
                        : "border-[#30363d] bg-[#0d1117] text-[#888888] hover:text-[#e6edf3]"
                    }`}
                  >
                    {s.title}
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </aside>
    );
  }

  const { selectedNode, allNodes, edges, filePreview, loadingFile, onSelectNode } =
    props;

  if (!selectedNode) {
    return (
      <aside className="w-[390px] shrink-0 border-l border-[#30363d] bg-[#161b22] p-5 flex flex-col justify-center items-center text-center">
        <Code2 className="w-8 h-8 text-[#209dd7] mb-3" />
        <h3 className="text-sm font-semibold text-[#e6edf3]">
          Node Inspector Ready
        </h3>
        <p className="text-xs text-[#888888] mt-1.5 max-w-[260px]">
          Click any file, service, Docker config, or agentic spec node on the canvas to inspect dependencies and source code.
        </p>
      </aside>
    );
  }

  const nodeMap = new Map(allNodes.map((n) => [n.id, n]));
  const incoming = edges.filter((e) => e.target === selectedNode.id);
  const outgoing = edges.filter((e) => e.source === selectedNode.id);

  return (
    <aside className="w-[390px] shrink-0 border-l border-[#30363d] bg-[#161b22] flex flex-col overflow-hidden">
      <div className="p-4 border-b border-[#30363d]">
        <div className="flex items-center justify-between gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[#209dd7]">
            {selectedNode.category} / {selectedNode.language}
          </span>
          <span className="text-xs font-mono text-[#ecad0a]">
            {selectedNode.loc} lines
          </span>
        </div>
        <h2 className="text-base font-bold text-[#e6edf3] mt-1 break-all">
          {selectedNode.label}
        </h2>
        <div className="text-xs font-mono text-[#888888] break-all mt-0.5">
          {selectedNode.path}
        </div>
        <p className="text-xs text-[#c9d1d9] mt-2">{selectedNode.summary}</p>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {selectedNode.endpoints.length > 0 && (
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#888888] mb-1.5">
              Exposed API Endpoints
            </div>
            <div className="flex flex-wrap gap-1.5">
              {selectedNode.endpoints.map((ep) => (
                <span
                  key={ep}
                  className="rounded-md bg-[#032147] border border-[#209dd7]/40 px-2 py-1 text-xs font-mono text-[#58c4f6]"
                >
                  {ep}
                </span>
              ))}
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 gap-3">
          <div>
            <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#888888] mb-1.5">
              <ArrowLeft className="w-3.5 h-3.5 text-[#209dd7]" />
              Incoming ({incoming.length})
            </div>
            {incoming.length === 0 ? (
              <div className="text-xs text-[#888888]">None detected</div>
            ) : (
              <div className="space-y-1">
                {incoming.map((edge) => {
                  const src = nodeMap.get(edge.source);
                  return (
                    <button
                      key={edge.id}
                      type="button"
                      onClick={() => onSelectNode(edge.source)}
                      className="w-full text-left rounded-lg border border-[#30363d] bg-[#0d1117] hover:border-[#209dd7] px-2.5 py-1.5 text-xs flex items-center justify-between"
                    >
                      <span className="truncate text-[#e6edf3]">
                        {src?.label ?? edge.source}
                      </span>
                      <span className="text-[10px] font-mono text-[#888888] ml-2 shrink-0">
                        {edge.relation}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <div>
            <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#888888] mb-1.5">
              <ArrowRight className="w-3.5 h-3.5 text-[#ecad0a]" />
              Outgoing ({outgoing.length})
            </div>
            {outgoing.length === 0 ? (
              <div className="text-xs text-[#888888]">None detected</div>
            ) : (
              <div className="space-y-1">
                {outgoing.map((edge) => {
                  const dst = nodeMap.get(edge.target);
                  return (
                    <button
                      key={edge.id}
                      type="button"
                      onClick={() => onSelectNode(edge.target)}
                      className="w-full text-left rounded-lg border border-[#30363d] bg-[#0d1117] hover:border-[#ecad0a] px-2.5 py-1.5 text-xs flex items-center justify-between"
                    >
                      <span className="truncate text-[#e6edf3]">
                        {dst?.label ?? edge.target}
                      </span>
                      <span className="text-[10px] font-mono text-[#888888] ml-2 shrink-0">
                        {edge.label || edge.relation}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        <div>
          <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#888888] mb-1.5">
            <GitBranch className="w-3.5 h-3.5" />
            Source Preview
          </div>
          {loadingFile ? (
            <div className="rounded-lg border border-[#30363d] bg-[#0d1117] p-3 text-xs text-[#888888]">
              Loading source...
            </div>
          ) : filePreview ? (
            <pre className="rounded-lg border border-[#30363d] bg-[#0d1117] p-3 text-[11px] font-mono text-[#c9d1d9] overflow-x-auto max-h-[340px] leading-relaxed">
              {filePreview.content}
            </pre>
          ) : (
            <div className="rounded-lg border border-[#30363d] bg-[#0d1117] p-3 text-xs text-[#888888]">
              No source preview available.
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}
