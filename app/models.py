from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class GraphCreateRequest(BaseModel):
    workflow: Optional[str] = Field(default=None, description="Named workflow to bootstrap")
    nodes: Optional[List[str]] = None
    edges: Optional[Dict[str, Any]] = None
    start: Optional[str] = None


class GraphCreateResponse(BaseModel):
    graph_id: str


class GraphRunRequest(BaseModel):
    graph_id: str
    initial_state: Dict[str, Any] = Field(default_factory=dict)


class GraphRunResponse(BaseModel):
    run_id: str
    final_state: Dict[str, Any]
    log: List[str]


class RunStateResponse(BaseModel):
    run_id: str
    status: str
    state: Dict[str, Any]
    log: List[str]
