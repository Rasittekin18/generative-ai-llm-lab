"""Deterministic static analyzer for Python, JS/TS, Docker, and Agentic configs."""

from __future__ import annotations

import ast
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from app.models import (
    ArchEdge,
    ArchNode,
    NodeCategory,
    Position,
    ScanMetrics,
    ScanResult,
    SimulationScenario,
    SimulationStep,
)

IGNORED_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".next",
    "out",
    "dist",
    "build",
    ".pytest_cache",
    "playwright-report",
    "test-results",
    ".mypy_cache",
}

CODE_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx"}
AGENTIC_NAMES = {"AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules", "PLAN.md"}
CONFIG_NAMES = {"package.json", "pyproject.toml", "requirements.txt", ".env.example", "tsconfig.json"}

TS_IMPORT_RE = re.compile(r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]""")
FETCH_API_RE = re.compile(r"""['"](/api/[a-zA-Z0-9_/\-{}]+)['"]""")
FASTAPI_ROUTE_RE = re.compile(r"""@(?:app|router)\.(get|post|put|patch|delete)\(\s*['"]([^'"]+)['"]""")

COLUMN_X: dict[NodeCategory, float] = {
    "infra": 60.0,
    "agentic": 60.0,
    "config": 60.0,
    "frontend": 400.0,
    "backend": 760.0,
    "database": 1120.0,
}


def _safe_rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _detect_language(path: Path) -> str:
    ext = path.suffix.lower()
    mapping = {
        ".py": "python",
        ".ts": "typescript",
        ".tsx": "tsx",
        ".js": "javascript",
        ".jsx": "jsx",
        ".md": "markdown",
        ".json": "json",
        ".yml": "yaml",
        ".yaml": "yaml",
        ".toml": "toml",
        ".sql": "sql",
        ".ps1": "powershell",
        ".sh": "bash",
    }
    if path.name.startswith("Dockerfile"):
        return "dockerfile"
    return mapping.get(ext, "text")


def _parse_python(content: str) -> dict[str, Any]:
    imports: list[str] = []
    symbols: list[str] = []
    endpoints: list[str] = []
    uses_db = "sqlite3" in content or "sqlalchemy" in content.lower()

    for match in FASTAPI_ROUTE_RE.finditer(content):
        method, route = match.group(1).upper(), match.group(2)
        endpoints.append(f"{method} {route}")

    try:
        tree = ast.parse(content)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
                for alias in node.names:
                    if alias.name != "*":
                        imports.append(f"{node.module}.{alias.name}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if getattr(node, "col_offset", 0) == 0:
                    symbols.append(node.name)
    except SyntaxError:
        pass

    return {
        "imports": sorted(set(imports)),
        "symbols": symbols[:12],
        "endpoints": endpoints,
        "uses_db": uses_db,
    }


def _parse_js_ts(content: str) -> dict[str, Any]:
    imports = sorted(set(TS_IMPORT_RE.findall(content)))
    api_calls = sorted(set(FETCH_API_RE.findall(content)))
    return {
        "imports": imports,
        "api_calls": api_calls,
        "endpoints": [],
    }


def _is_agentic_file(rel_path: str, name: str) -> bool:
    if name in AGENTIC_NAMES:
        return True
    lower = rel_path.lower()
    return (
        lower.startswith(".claude/")
        or lower.startswith(".agent/")
        or lower.startswith(".claude-plugin/")
        or "/.claude/" in lower
    )


def _categorize_file(rel_path: str, name: str, parsed: dict[str, Any]) -> NodeCategory:
    lower = rel_path.lower()
    if _is_agentic_file(rel_path, name):
        return "agentic"
    if name.startswith("Dockerfile") or name in {"docker-compose.yml", "docker-compose.yaml"}:
        return "infra"
    if name in CONFIG_NAMES:
        return "config"
    if "db" in Path(lower).stem and lower.endswith(".py"):
        return "database"
    if lower.endswith(".sql"):
        return "database"
    if lower.endswith((".tsx", ".jsx")) or "frontend/" in lower or "/components/" in lower or "/app/" in lower and lower.endswith((".ts", ".js")):
        if not lower.startswith("backend/"):
            return "frontend"
    if lower.endswith(".py") or "backend/" in lower or parsed.get("endpoints"):
        return "backend"
    return "config"


def _summarize_file(category: NodeCategory, name: str, loc: int, parsed: dict[str, Any]) -> str:
    if parsed.get("endpoints"):
        return f"{len(parsed['endpoints'])} API endpoint(s), {loc} lines"
    if parsed.get("api_calls"):
        return f"Calls {len(parsed['api_calls'])} API route(s), {loc} lines"
    if parsed.get("symbols"):
        return f"{len(parsed['symbols'])} top-level symbol(s), {loc} lines"
    return f"{category.capitalize()} module ({loc} lines)"


def _collect_files(root: Path, max_files: int = 90) -> list[Path]:
    collected: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        rel = _safe_rel(path, root)
        name = path.name
        ext = path.suffix.lower()
        is_relevant = (
            ext in CODE_EXTS
            or name.startswith("Dockerfile")
            or name in {"docker-compose.yml", "docker-compose.yaml"}
            or name in CONFIG_NAMES
            or _is_agentic_file(rel, name)
        )
        # Skip test files from cluttering primary architecture graph unless minimal project
        if is_relevant and ".test." not in name and not name.startswith("test_") and ".spec." not in name:
            collected.append(path)
        if len(collected) >= max_files:
            break
    return collected


def _build_dynamic_flow(project_name: str, nodes: list[ArchNode], edges: list[ArchEdge]) -> SimulationScenario:
    """Create a step-by-step request/architecture flow from the actual scanned nodes."""
    fe_nodes = [n for n in nodes if n.category == "frontend"]
    be_nodes = [n for n in nodes if n.category == "backend"]
    db_nodes = [n for n in nodes if n.category == "database"]
    infra_nodes = [n for n in nodes if n.category == "infra"]
    agentic_nodes = [n for n in nodes if n.category == "agentic"]

    steps: list[SimulationStep] = []
    idx = 0

    if agentic_nodes or infra_nodes:
        active = [n.id for n in (agentic_nodes[:2] + infra_nodes[:2])]
        steps.append(
            SimulationStep(
                step_index=idx,
                title="1. Blueprint & Runtime Bootstrap",
                description="Agent rules (AGENTS.md / CLAUDE.md) and container/runtime definitions establish boundaries and ports.",
                active_nodes=active,
                active_edges=[],
                telemetry={"layer": "infra/agentic", "nodes_engaged": len(active)},
                payload_preview="Runtime initialized from project configuration & Docker/AGENTS specs.",
            )
        )
        idx += 1

    if fe_nodes:
        active_fe = [fe_nodes[0].id]
        fe_edges = [e.id for e in edges if e.source == fe_nodes[0].id][:3]
        steps.append(
            SimulationStep(
                step_index=idx,
                title="2. User Action in Frontend UI",
                description=f"User interacts with {fe_nodes[0].label}, which triggers component state and outbound API request.",
                active_nodes=active_fe,
                active_edges=fe_edges,
                telemetry={"layer": "frontend", "file": fe_nodes[0].path},
                payload_preview=f"UI Event -> {fe_nodes[0].path}",
            )
        )
        idx += 1

    if be_nodes:
        route_node = next((n for n in be_nodes if n.endpoints), be_nodes[0])
        be_edges = [e.id for e in edges if e.source == route_node.id or e.target == route_node.id][:4]
        endpoints_txt = ", ".join(route_node.endpoints[:3]) if route_node.endpoints else "handler execution"
        steps.append(
            SimulationStep(
                step_index=idx,
                title="3. Backend API Processing",
                description=f"Request hits {route_node.label} ({endpoints_txt}) and delegates to internal modules.",
                active_nodes=[route_node.id],
                active_edges=be_edges,
                telemetry={"layer": "backend", "endpoints": len(route_node.endpoints)},
                payload_preview=f"HTTP -> {route_node.path} ({endpoints_txt})",
            )
        )
        idx += 1

    if db_nodes:
        db_node = db_nodes[0]
        db_edges = [e.id for e in edges if e.target == db_node.id or e.source == db_node.id][:3]
        steps.append(
            SimulationStep(
                step_index=idx,
                title="4. Persistence & Storage Read/Write",
                description=f"Data is persisted or queried via {db_node.label}.",
                active_nodes=[db_node.id],
                active_edges=db_edges,
                telemetry={"layer": "database", "file": db_node.path},
                payload_preview=f"SQLite/Storage -> {db_node.path}",
            )
        )
        idx += 1

    if not steps:
        steps.append(
            SimulationStep(
                step_index=0,
                title="1. Project Overview",
                description=f"Scanned {len(nodes)} architectural node(s) in {project_name}.",
                active_nodes=[n.id for n in nodes[:3]],
                active_edges=[],
                telemetry={"nodes": len(nodes)},
                payload_preview="Static topology ready.",
            )
        )

    return SimulationScenario(
        id="scanned-project-flow",
        name=f"{project_name} — Live Request Flow",
        category="Scanned Architecture",
        description="Step-by-step execution trace generated dynamically from your scanned codebase.",
        nodes=nodes,
        edges=edges,
        steps=steps,
    )


def scan_project(root_path: Path) -> ScanResult:
    """Scan a local directory deterministically and return an architecture graph."""
    resolved = root_path.resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise ValueError(f"Directory does not exist: {resolved}")

    files = _collect_files(resolved)
    nodes: list[ArchNode] = []
    edges: list[ArchEdge] = []
    languages: dict[str, int] = {}
    detected_stack: set[str] = set()
    parsed_by_rel: dict[str, dict[str, Any]] = {}
    node_by_rel: dict[str, ArchNode] = {}
    category_counts: dict[NodeCategory, int] = {
        "infra": 0,
        "agentic": 0,
        "config": 0,
        "frontend": 0,
        "backend": 0,
        "database": 0,
    }

    endpoints_count = 0
    agentic_count = 0
    docker_services_count = 0
    total_loc = 0

    for path in files:
        rel = _safe_rel(path, resolved)
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        loc = len(content.splitlines())
        total_loc += loc
        lang = _detect_language(path)
        languages[lang] = languages.get(lang, 0) + 1

        parsed: dict[str, Any] = {}
        if path.suffix.lower() == ".py":
            parsed = _parse_python(content)
            detected_stack.add("Python")
            if "fastapi" in content.lower():
                detected_stack.add("FastAPI")
        elif path.suffix.lower() in {".ts", ".tsx", ".js", ".jsx"}:
            parsed = _parse_js_ts(content)
            detected_stack.add("TypeScript/JS")
            if "react" in content.lower():
                detected_stack.add("React")
        elif path.name == "package.json":
            try:
                pkg = json.loads(content)
                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                if "next" in deps:
                    detected_stack.add("Next.js")
                if "@xyflow/react" in deps:
                    detected_stack.add("React Flow")
                if "tailwindcss" in deps:
                    detected_stack.add("Tailwind CSS")
                parsed = {"dependencies": list(deps.keys())[:20]}
            except json.JSONDecodeError:
                pass
        elif path.name in {"docker-compose.yml", "docker-compose.yaml"}:
            detected_stack.add("Docker Compose")
            try:
                compose = yaml.safe_load(content) or {}
                services = compose.get("services", {}) or {}
                docker_services_count += len(services)
                parsed = {"services": list(services.keys())}
            except yaml.YAMLError:
                pass
        elif path.name.startswith("Dockerfile"):
            detected_stack.add("Docker")

        category = _categorize_file(rel, path.name, parsed)
        if category == "agentic":
            agentic_count += 1
        endpoints = parsed.get("endpoints", [])
        endpoints_count += len(endpoints)

        # Position stacked neatly by category column
        col_x = COLUMN_X[category]
        idx_in_col = category_counts[category]
        category_counts[category] += 1
        y_offset = 40.0 + idx_in_col * 118.0
        if category == "agentic":
            y_offset += 260.0
        elif category == "config":
            y_offset += 480.0

        node_id = f"node::{rel}"
        node = ArchNode(
            id=node_id,
            label=path.name,
            category=category,
            path=rel,
            loc=loc,
            language=lang,
            endpoints=endpoints,
            summary=_summarize_file(category, path.name, loc, parsed),
            position=Position(x=col_x, y=y_offset),
            details=parsed,
        )
        nodes.append(node)
        parsed_by_rel[rel] = parsed
        node_by_rel[rel] = node

    # Resolve directed edges (Python imports, JS/TS relative imports, API route matches, DB links)
    edge_keys: set[tuple[str, str, str]] = set()

    def add_edge(src: str, dst: str, relation: str, label: str = "") -> None:
        if src == dst:
            return
        key = (src, dst, relation)
        if key in edge_keys:
            return
        edge_keys.add(key)
        edges.append(
            ArchEdge(
                id=f"edge::{len(edges)+1}",
                source=src,
                target=dst,
                relation=relation,  # type: ignore[arg-type]
                label=label,
            )
        )

    # Index backend endpoint paths for frontend -> backend linking
    endpoint_owners: dict[str, str] = {}
    for rel, node in node_by_rel.items():
        for ep in node.endpoints:
            parts = ep.split(" ", 1)
            if len(parts) == 2:
                endpoint_owners[parts[1]] = node.id

    for rel, parsed in parsed_by_rel.items():
        src_node = node_by_rel[rel]
        src_dir = Path(rel).parent

        # Python imports
        if rel.endswith(".py"):
            for imp in parsed.get("imports", []):
                mod_path = imp.replace(".", "/")
                for cand_rel, target_node in node_by_rel.items():
                    if not cand_rel.endswith(".py"):
                        continue
                    stem_no_ext = cand_rel[:-3]
                    if stem_no_ext.endswith(mod_path) or stem_no_ext.endswith(f"{mod_path}/__init__"):
                        rel_type = "persists" if target_node.category == "database" else "imports"
                        add_edge(src_node.id, target_node.id, rel_type, "imports")

        # JS/TS relative & alias imports + /api/... calls
        if rel.endswith((".ts", ".tsx", ".js", ".jsx")):
            for imp in parsed.get("imports", []):
                if imp.startswith("@/"):
                    candidate_base = imp[2:]
                    for prefix in ("frontend/src/", "frontend/", "src/", ""):
                        for ext in (".ts", ".tsx", ".js", ".jsx", "/index.ts", "/index.tsx"):
                            probe = f"{prefix}{candidate_base}{ext}"
                            if probe in node_by_rel:
                                add_edge(src_node.id, node_by_rel[probe].id, "imports", "imports")
                elif imp.startswith("."):
                    resolved_imp = (src_dir / imp).as_posix()
                    norm_parts: list[str] = []
                    for part in resolved_imp.split("/"):
                        if part == "..":
                            if norm_parts:
                                norm_parts.pop()
                        elif part not in (".", ""):
                            norm_parts.append(part)
                    norm_base = "/".join(norm_parts)
                    for ext in ("", ".ts", ".tsx", ".js", ".jsx", "/index.ts", "/index.tsx"):
                        probe = f"{norm_base}{ext}"
                        if probe in node_by_rel:
                            add_edge(src_node.id, node_by_rel[probe].id, "imports", "imports")

            for api_path in parsed.get("api_calls", []):
                if api_path in endpoint_owners:
                    add_edge(src_node.id, endpoint_owners[api_path], "calls", api_path)
                else:
                    # Prefix match for dynamic path params like /api/scans/{id}
                    for ep_route, owner_id in endpoint_owners.items():
                        base_ep = ep_route.split("{")[0].rstrip("/")
                        if base_ep and api_path.startswith(base_ep):
                            add_edge(src_node.id, owner_id, "calls", api_path)

    scan_id = uuid.uuid4().hex[:12]
    scanned_at = datetime.now(timezone.utc).isoformat()
    metrics = ScanMetrics(
        total_files=len(nodes),
        total_loc=total_loc,
        languages=languages,
        endpoints_count=endpoints_count,
        agentic_files_count=agentic_count,
        docker_services_count=docker_services_count,
    )
    dynamic_flow = _build_dynamic_flow(resolved.name, nodes, edges)

    return ScanResult(
        scan_id=scan_id,
        project_name=resolved.name,
        root_path=str(resolved),
        scanned_at=scanned_at,
        nodes=nodes,
        edges=edges,
        metrics=metrics,
        detected_stack=sorted(detected_stack),
        dynamic_flow=dynamic_flow,
    )
