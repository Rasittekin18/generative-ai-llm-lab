"""Built-in interactive Agentic Engineering & System Flow scenarios."""

from app.models import ArchEdge, ArchNode, Position, SimulationScenario, SimulationStep


def get_builtin_scenarios() -> list[SimulationScenario]:
    """Return 4 interactive course-inspired visual simulation scenarios."""
    return [
        _agent_context_loop_scenario(),
        _ralph_hook_loop_scenario(),
        _mcp_vs_skills_scenario(),
        _multi_agent_swarm_scenario(),
    ]


def _agent_context_loop_scenario() -> SimulationScenario:
    nodes = [
        ArchNode(id="user", label="User Prompt", category="frontend", path="prompt", position=Position(x=60, y=180), summary="Goal in natural language"),
        ArchNode(id="ctx", label="Context Stack (200K)", category="agentic", path="CLAUDE.md + History", position=Position(x=340, y=60), summary="System + Tools + AGENTS.md + History"),
        ArchNode(id="llm", label="LLM Reasoning", category="backend", path="Claude / Codex", position=Position(x=340, y=240), summary="Next-token prediction + Tool decision"),
        ArchNode(id="tools", label="Tools (Read/Edit/Bash)", category="infra", path="tool_runtime", position=Position(x=660, y=140), summary="Executes deterministic actions"),
        ArchNode(id="verify", label="Test & Verification", category="database", path="pytest / playwright", position=Position(x=660, y=320), summary="Checks goal completion"),
    ]
    edges = [
        ArchEdge(id="e1", source="user", target="ctx", relation="flows", label="append prompt"),
        ArchEdge(id="e2", source="ctx", target="llm", relation="flows", label="full context"),
        ArchEdge(id="e3", source="llm", target="tools", relation="calls", label="tool call"),
        ArchEdge(id="e4", source="tools", target="verify", relation="calls", label="run checks"),
        ArchEdge(id="e5", source="verify", target="ctx", relation="flows", label="feedback loop"),
    ]
    steps = [
        SimulationStep(
            step_index=0,
            title="1. Assemble Context Stack",
            description="System Prompt (2.5k), System Tools (16.6k), and AGENTS.md/CLAUDE.md (1.2k) are loaded before your prompt.",
            active_nodes=["user", "ctx"],
            active_edges=["e1"],
            telemetry={"context_used_pct": 11, "tokens_used": "22k / 200k"},
            payload_preview="Context Stack = [System] + [Tools] + [CLAUDE.md] + [User Prompt]",
        ),
        SimulationStep(
            step_index=1,
            title="2. LLM Reasons & Selects Tool",
            description="The stateless LLM reads the entire context stack and decides to inspect files via Read/Grep rather than guessing.",
            active_nodes=["ctx", "llm"],
            active_edges=["e2"],
            telemetry={"context_used_pct": 18, "tokens_used": "36k / 200k"},
            payload_preview='ToolCall: Read(path="backend/app/main.py")',
        ),
        SimulationStep(
            step_index=2,
            title="3. Tool Executes & Appends Output",
            description="Tool runs locally and injects file contents + edit diff back into Conversation History.",
            active_nodes=["llm", "tools"],
            active_edges=["e3"],
            telemetry={"context_used_pct": 38, "tokens_used": "76k / 200k"},
            payload_preview="Edit applied (+42 -8 lines). Appended to context history.",
        ),
        SimulationStep(
            step_index=3,
            title="4. Verification Gate (The Loop)",
            description="Agent runs tests. If tests fail, error trace enters context and the loop repeats; when context nears 75%, run /compact or /clear.",
            active_nodes=["tools", "verify", "ctx"],
            active_edges=["e4", "e5"],
            telemetry={"context_used_pct": 62, "tokens_used": "124k / 200k -> /clear recommended"},
            payload_preview="24 passed, 0 failed -> Goal Verified. Update PLAN.md & /clear!",
        ),
    ]
    return SimulationScenario(
        id="agent-context-loop",
        name="Agent Loop & Context Stack",
        category="Week 1 & 2 Core",
        description="Simulates how an AI coding agent runs Tools in a Loop while managing its 200K Context Window.",
        nodes=nodes,
        edges=edges,
        steps=steps,
    )


def _ralph_hook_loop_scenario() -> SimulationScenario:
    nodes = [
        ArchNode(id="ralph", label="/ralph-loop Outer Loop", category="agentic", path=".claude/ralph-loop.local.md", position=Position(x=80, y=170), summary="Autonomous outer controller"),
        ArchNode(id="coder", label="Claude Code Session", category="backend", path="agent_turn", position=Position(x=380, y=80), summary="Implements feature increment"),
        ArchNode(id="tests", label="Pytest + Playwright", category="database", path="verification", position=Position(x=700, y=80), summary="Automated quality gate"),
        ArchNode(id="hook", label="Stop Hook Interceptor", category="infra", path="hooks/Stop", position=Position(x=380, y=280), summary="Checks exit criteria before stop"),
    ]
    edges = [
        ArchEdge(id="e1", source="ralph", target="coder", relation="flows", label="iteration N"),
        ArchEdge(id="e2", source="coder", target="tests", relation="calls", label="run suite"),
        ArchEdge(id="e3", source="tests", target="hook", relation="flows", label="agent attempts stop"),
        ArchEdge(id="e4", source="hook", target="ralph", relation="configures", label="re-inject prompt"),
    ]
    steps = [
        SimulationStep(
            step_index=0,
            title="1. Start Outer Ralph Loop",
            description="Command launches with --max-iterations 10 inside an isolated sandbox.",
            active_nodes=["ralph", "coder"],
            active_edges=["e1"],
            telemetry={"iteration": "1 / 10", "status": "running"},
            payload_preview='/ralph-loop "..." --max-iterations 10',
        ),
        SimulationStep(
            step_index=1,
            title="2. Build & Run Automated Tests",
            description="Agent writes endpoints and tests, then runs pytest. 2 integration tests fail due to schema mismatch.",
            active_nodes=["coder", "tests"],
            active_edges=["e2"],
            telemetry={"iteration": "1 / 10", "tests": "18 passed, 2 failed"},
            payload_preview="AssertionError: expected status 200, got 422 on /api/boards",
        ),
        SimulationStep(
            step_index=2,
            title="3. Stop Hook Catches Premature Exit",
            description="Before the session terminates, the Stop Hook inspects completion criteria and blocks stopping.",
            active_nodes=["tests", "hook", "ralph"],
            active_edges=["e3", "e4"],
            telemetry={"iteration": "2 / 10", "hook_exit_code": 2},
            payload_preview="Stop Hook: Remaining failures detected -> re-feeding task prompt.",
        ),
        SimulationStep(
            step_index=3,
            title="4. Root-Cause Fix & Completion",
            description="Iteration 2 fixes the schema mismatch; all tests pass and the loop completes cleanly.",
            active_nodes=["coder", "tests"],
            active_edges=["e1", "e2"],
            telemetry={"iteration": "2 / 10", "tests": "20 passed, 0 failed"},
            payload_preview="All acceptance criteria verified. Ralph Loop complete.",
        ),
    ]
    return SimulationScenario(
        id="ralph-hook-loop",
        name="Ralph Loop & Stop Hook Cycle",
        category="Week 2 & 3 Automation",
        description="Shows how Stop Hooks turn single turns into self-correcting autonomous loops.",
        nodes=nodes,
        edges=edges,
        steps=steps,
    )


def _mcp_vs_skills_scenario() -> SimulationScenario:
    nodes = [
        ArchNode(id="host", label="Claude Code Host", category="frontend", path="claude_cli", position=Position(x=80, y=180), summary="Manages context budget"),
        ArchNode(id="mcp", label="MCP Server (e.g. Jira/Massive)", category="backend", path="mcp_server", position=Position(x=420, y=70), summary="External tools via stdio/HTTP"),
        ArchNode(id="skill_meta", label="Skill Level 1: Metadata", category="agentic", path="SKILL.md header", position=Position(x=420, y=250), summary="Only ~28 tokens loaded upfront"),
        ArchNode(id="skill_exec", label="Skill Level 2+3: Script", category="infra", path="scripts/run.py", position=Position(x=740, y=250), summary="Instructions on demand; script stays out of context"),
    ]
    edges = [
        ArchEdge(id="e1", source="host", target="mcp", relation="calls", label="tool schemas"),
        ArchEdge(id="e2", source="host", target="skill_meta", relation="configures", label="28 tokens"),
        ArchEdge(id="e3", source="skill_meta", target="skill_exec", relation="flows", label="triggered"),
    ]
    steps = [
        SimulationStep(
            step_index=0,
            title="1. Startup Context Footprint",
            description="MCP tool definitions consume ~500-2000+ tokens (or wait in on-demand index). Skills load ONLY name + description (~28 tokens).",
            active_nodes=["host", "mcp", "skill_meta"],
            active_edges=["e1", "e2"],
            telemetry={"mcp_tokens": "~1,200", "skill_tokens": "28"},
            payload_preview="Startup: Skill frontmatter = 28 tokens vs MCP schema bundle",
        ),
        SimulationStep(
            step_index=1,
            title="2. Task Matches Skill Description",
            description="User asks for Cerebras integration or browser check. Agent loads Level 2 instructions from SKILL.md.",
            active_nodes=["host", "skill_meta", "skill_exec"],
            active_edges=["e2", "e3"],
            telemetry={"progressive_disclosure": "Level 2 Loaded"},
            payload_preview="Loaded SKILL.md workflow & LiteLLM snippet on demand.",
        ),
        SimulationStep(
            step_index=2,
            title="3. Out-of-Context Script Execution",
            description="Level 3 helper script executes in Bash; script source never pollutes the LLM context window — only stdout returns.",
            active_nodes=["skill_exec", "host"],
            active_edges=["e3"],
            telemetry={"script_context_cost": "0 tokens (only stdout)"},
            payload_preview="Executed scripts/validate.py -> Exit 0 (clean output).",
        ),
    ]
    return SimulationScenario(
        id="mcp-vs-skills",
        name="MCP vs. 3-Level Skills",
        category="Week 2 Architecture",
        description="Compares MCP connections against Skill Progressive Disclosure for context efficiency.",
        nodes=nodes,
        edges=edges,
        steps=steps,
    )


def _multi_agent_swarm_scenario() -> SimulationScenario:
    nodes = [
        ArchNode(id="lead", label="Orchestrator / Team Lead", category="agentic", path="PLAN.md + TaskList", position=Position(x=80, y=180), summary="Assigns dependencies & tracks completion"),
        ArchNode(id="db_w", label="DB Worker", category="database", path="worktree/db", position=Position(x=420, y=50), summary="SQLite schema + 26 tests"),
        ArchNode(id="be_w", label="Backend API Worker", category="backend", path="worktree/backend", position=Position(x=420, y=180), summary="FastAPI endpoints + 22 tests"),
        ArchNode(id="fe_w", label="Frontend Worker", category="frontend", path="worktree/frontend", position=Position(x=420, y=310), summary="Next.js UI + 31 tests"),
        ArchNode(id="tester", label="Integration Tester & Refinery", category="infra", path="playwright_docker", position=Position(x=760, y=180), summary="Catches cross-layer mismatches & merges"),
    ]
    edges = [
        ArchEdge(id="e1", source="lead", target="db_w", relation="flows", label="#1 no blocker"),
        ArchEdge(id="e2", source="lead", target="fe_w", relation="flows", label="#2 parallel"),
        ArchEdge(id="e3", source="db_w", target="be_w", relation="flows", label="unblocks #3"),
        ArchEdge(id="e4", source="be_w", target="tester", relation="calls", label="API contract"),
        ArchEdge(id="e5", source="fe_w", target="tester", relation="calls", label="UI bundle"),
    ]
    steps = [
        SimulationStep(
            step_index=0,
            title="1. Decompose into Dependency Graph",
            description="Orchestrator splits PLAN.md into tasks. DB Worker (#1) and Frontend Worker (#2) start immediately in parallel.",
            active_nodes=["lead", "db_w", "fe_w"],
            active_edges=["e1", "e2"],
            telemetry={"active_workers": 2, "mode": "parallel"},
            payload_preview="Tasks #1 (DB) and #2 (Frontend) unblocked -> spawned in isolated contexts.",
        ),
        SimulationStep(
            step_index=1,
            title="2. Unblock Backend & Build APIs",
            description="Once DB layer passes unit tests, Backend Worker builds FastAPI routes against the schema.",
            active_nodes=["db_w", "be_w"],
            active_edges=["e3"],
            telemetry={"active_workers": 2, "unit_tests": "79 passing"},
            payload_preview="DB Worker shutdown cleanly -> Backend Worker started.",
        ),
        SimulationStep(
            step_index=2,
            title="3. Integration Tester Catches Contract Drift",
            description="Independent Playwright tester runs against Docker and detects API response shape mismatch between Frontend & Backend.",
            active_nodes=["be_w", "fe_w", "tester"],
            active_edges=["e4", "e5"],
            telemetry={"e2e_status": "Mismatch Caught -> Fixed"},
            payload_preview="Tester fixed frontend/lib/api.ts contract -> 14/14 E2E tests pass.",
        ),
        SimulationStep(
            step_index=3,
            title="4. Merge Queue & Clean Main Branch",
            description="All worker branches rebase cleanly onto main with verified green CI.",
            active_nodes=["tester", "lead"],
            active_edges=[],
            telemetry={"total_tests": "117 passing", "branch": "main"},
            payload_preview="Merge complete. Zero unverified slop shipped.",
        ),
    ]
    return SimulationScenario(
        id="multi-agent-swarm",
        name="Multi-Agent Swarm & Merge Queue",
        category="Week 3 Orchestration",
        description="Demonstrates parallel workers, contract drift detection, and independent E2E verification.",
        nodes=nodes,
        edges=edges,
        steps=steps,
    )
