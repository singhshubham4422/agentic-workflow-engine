from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .graph import Graph, State


@dataclass
class RunRecord:
    run_id: str
    graph_id: str
    state: State
    log: List[str] = field(default_factory=list)
    status: str = "pending"


class GraphStore:
    def __init__(self) -> None:
        self._graphs: Dict[str, Graph] = {}

    def add(self, graph: Graph, graph_id: Optional[str] = None) -> str:
        gid = graph_id or str(uuid.uuid4())
        self._graphs[gid] = graph
        return gid

    def get(self, graph_id: str) -> Graph:
        if graph_id not in self._graphs:
            raise KeyError("Graph not found")
        return self._graphs[graph_id]


class RunStore:
    def __init__(self) -> None:
        self._runs: Dict[str, RunRecord] = {}

    def create(self, graph_id: str, initial_state: State) -> RunRecord:
        run_id = str(uuid.uuid4())
        record = RunRecord(run_id=run_id, graph_id=graph_id, state=dict(initial_state), status="running")
        self._runs[run_id] = record
        return record

    def update(self, run_id: str, state: State, log: List[str], status: Optional[str] = None) -> None:
        if run_id not in self._runs:
            return
        record = self._runs[run_id]
        record.state = dict(state)
        record.log = list(log)
        if status:
            record.status = status

    def get(self, run_id: str) -> RunRecord:
        if run_id not in self._runs:
            raise KeyError("Run not found")
        return self._runs[run_id]
