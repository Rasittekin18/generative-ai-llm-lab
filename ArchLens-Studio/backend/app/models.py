"""Pydantic schemas for ArchLens Studio API and graph representation."""

from typing import Any, Literal
from pydantic import BaseModel, Field

NodeCategory = Literal["infra", "frontend", "backend", "database", "agentic", "config"]
EdgeRelation = Literal["imports", "calls", "exposes", "configures", "persists", "flows"]


class Position(BaseModel):
    x: float
    y: float


class ArchNode(BaseModel):
    id: str
    label: str
    category: NodeCategory
    path: str
    loc: int = 0
    language: str = "unknown"
    endpoints: list[str] = Field(default_factory=list)
    summary: str = ""
    position: Position
    details: dict[str, Any] = Field(default_factory=dict)


class ArchEdge(BaseModel):
    id: str
    source: str
    target: str
    relation: EdgeRelation
    label: str = ""


class ScanMetrics(BaseModel):
    total_files: int
    total_loc: int
    languages: dict[str, int]
    endpoints_count: int
    agentic_files_count: int
    docker_services_count: int


class SimulationStep(BaseModel):
    step_index: int
    title: str
    description: str
    active_nodes: list[str]
    active_edges: list[str] = Field(default_factory=list)
    telemetry: dict[str, Any] = Field(default_factory=dict)
    payload_preview: str = ""


class SimulationScenario(BaseModel):
    id: str
    name: str
    category: str
    description: str
    nodes: list[ArchNode]
    edges: list[ArchEdge]
    steps: list[SimulationStep]


class ScanResult(BaseModel):
    scan_id: str
    project_name: str
    root_path: str
    scanned_at: str
    nodes: list[ArchNode]
    edges: list[ArchEdge]
    metrics: ScanMetrics
    detected_stack: list[str]
    dynamic_flow: SimulationScenario | None = None


class ScanSummary(BaseModel):
    scan_id: str
    project_name: str
    root_path: str
    scanned_at: str
    total_files: int
    total_loc: int


class ScanRequest(BaseModel):
    path: str | None = None


class FileContentResponse(BaseModel):
    path: str
    language: str
    loc: int
    content: str
