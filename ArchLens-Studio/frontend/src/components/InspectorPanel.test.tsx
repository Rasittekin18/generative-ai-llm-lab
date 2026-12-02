import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { InspectorPanel } from "@/components/InspectorPanel";
import type { SimulationScenario } from "@/types/archlens";

describe("InspectorPanel", () => {
  it("renders empty prompt in explorer mode when no node is selected", () => {
    render(
      <InspectorPanel
        mode="explorer"
        selectedNode={null}
        allNodes={[]}
        edges={[]}
        filePreview={null}
        loadingFile={false}
        onSelectNode={vi.fn()}
      />
    );
    expect(screen.getByText("Node Inspector Ready")).toBeInTheDocument();
  });

  it("renders node endpoints and source preview in explorer mode", () => {
    render(
      <InspectorPanel
        mode="explorer"
        selectedNode={{
          id: "node::backend/app/main.py",
          label: "main.py",
          category: "backend",
          path: "backend/app/main.py",
          loc: 42,
          language: "python",
          endpoints: ["GET /health", "POST /api/scan"],
          summary: "2 API endpoint(s), 42 lines",
          position: { x: 0, y: 0 },
          details: {},
        }}
        allNodes={[]}
        edges={[]}
        filePreview={{
          path: "backend/app/main.py",
          language: "python",
          loc: 42,
          content: "app = FastAPI()",
        }}
        loadingFile={false}
        onSelectNode={vi.fn()}
      />
    );

    expect(screen.getByText("main.py")).toBeInTheDocument();
    expect(screen.getByText("GET /health")).toBeInTheDocument();
    expect(screen.getByText("app = FastAPI()")).toBeInTheDocument();
  });

  it("renders active step and context progress bar in simulator mode", () => {
    const scenario: SimulationScenario = {
      id: "agent-context-loop",
      name: "Agent Loop & Context Stack",
      category: "Core",
      description: "Simulates context usage.",
      nodes: [],
      edges: [],
      steps: [
        {
          step_index: 0,
          title: "1. Assemble Context Stack",
          description: "Loads CLAUDE.md and prompt.",
          active_nodes: ["ctx"],
          active_edges: [],
          telemetry: { context_used_pct: 45 },
          payload_preview: "Context Stack Ready",
        },
      ],
    };

    render(
      <InspectorPanel
        mode="simulator"
        scenario={scenario}
        stepIndex={0}
        isPlaying={false}
        speedMs={1600}
        onTogglePlay={vi.fn()}
        onStep={vi.fn()}
        onReset={vi.fn()}
        onJumpToStep={vi.fn()}
        onChangeSpeed={vi.fn()}
      />
    );

    expect(screen.getByText("Agent Loop & Context Stack")).toBeInTheDocument();
    expect(screen.getByText("45%")).toBeInTheDocument();
    expect(screen.getByText("Context Stack Ready")).toBeInTheDocument();
  });
});
