"use client";

import { Handle, Position, type NodeProps } from "@xyflow/react";
import {
  Bot,
  Box,
  Database,
  FileCode2,
  Globe,
  Server,
  Settings,
} from "lucide-react";
import type { NodeCategory } from "@/types/archlens";

export interface ArchNodeData extends Record<string, unknown> {
  label: string;
  category: NodeCategory;
  path: string;
  loc: number;
  endpoints: string[];
  summary: string;
  isSimActive?: boolean;
  isConnected?: boolean;
  isDimmed?: boolean;
}

const CATEGORY_STYLES: Record<
  NodeCategory,
  { border: string; badge: string; label: string }
> = {
  frontend: {
    border: "border-[#209dd7]",
    badge: "bg-[#209dd7]/20 text-[#58c4f6]",
    label: "Frontend",
  },
  backend: {
    border: "border-emerald-500",
    badge: "bg-emerald-500/20 text-emerald-300",
    label: "Backend",
  },
  database: {
    border: "border-[#ecad0a]",
    badge: "bg-[#ecad0a]/20 text-[#f5c84c]",
    label: "Database",
  },
  agentic: {
    border: "border-[#753991]",
    badge: "bg-[#753991]/30 text-[#c084fc]",
    label: "Agentic",
  },
  infra: {
    border: "border-cyan-400",
    badge: "bg-cyan-500/20 text-cyan-300",
    label: "Infra",
  },
  config: {
    border: "border-slate-500",
    badge: "bg-slate-600/30 text-slate-300",
    label: "Config",
  },
};

function CategoryIcon({ category }: { category: NodeCategory }) {
  const cls = "w-4 h-4 shrink-0";
  switch (category) {
    case "frontend":
      return <Globe className={cls} />;
    case "backend":
      return <Server className={cls} />;
    case "database":
      return <Database className={cls} />;
    case "agentic":
      return <Bot className={cls} />;
    case "infra":
      return <Box className={cls} />;
    case "config":
      return <Settings className={cls} />;
    default:
      return <FileCode2 className={cls} />;
  }
}

export function ArchNodeCard({ data, selected }: NodeProps) {
  const nodeData = data as ArchNodeData;
  const style = CATEGORY_STYLES[nodeData.category] ?? CATEGORY_STYLES.config;

  const activeRing = nodeData.isSimActive
    ? "ring-2 ring-[#ecad0a] shadow-[0_0_24px_rgba(236,173,10,0.45)] scale-[1.03]"
    : selected
      ? "ring-2 ring-[#209dd7] shadow-[0_0_18px_rgba(32,157,215,0.35)]"
      : nodeData.isConnected
        ? "ring-1 ring-[#209dd7]/70"
        : "";

  const opacity = nodeData.isDimmed ? "opacity-35" : "opacity-100";

  return (
    <div
      className={`w-[245px] rounded-xl border-l-4 border border-[#30363d] bg-[#161b22] px-3.5 py-2.5 text-left transition-all duration-200 ${style.border} ${activeRing} ${opacity}`}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!w-2.5 !h-2.5 !bg-[#209dd7] !border-[#0d1117]"
      />

      <div className="flex items-center justify-between gap-2 mb-1">
        <span
          className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${style.badge}`}
        >
          <CategoryIcon category={nodeData.category} />
          {style.label}
        </span>
        {nodeData.loc > 0 && (
          <span className="text-[10px] text-[#888888] font-mono">
            {nodeData.loc} LOC
          </span>
        )}
      </div>

      <div className="font-semibold text-sm text-[#e6edf3] truncate" title={nodeData.label}>
        {nodeData.label}
      </div>
      <div className="text-[11px] text-[#888888] truncate font-mono" title={nodeData.path}>
        {nodeData.path}
      </div>

      {nodeData.endpoints && nodeData.endpoints.length > 0 && (
        <div className="mt-1.5 flex flex-wrap gap-1">
          {nodeData.endpoints.slice(0, 2).map((ep) => (
            <span
              key={ep}
              className="rounded bg-[#032147] px-1.5 py-0.5 text-[10px] font-mono text-[#58c4f6]"
            >
              {ep}
            </span>
          ))}
          {nodeData.endpoints.length > 2 && (
            <span className="text-[10px] text-[#888888]">
              +{nodeData.endpoints.length - 2}
            </span>
          )}
        </div>
      )}

      <Handle
        type="source"
        position={Position.Right}
        className="!w-2.5 !h-2.5 !bg-[#ecad0a] !border-[#0d1117]"
      />
    </div>
  );
}
