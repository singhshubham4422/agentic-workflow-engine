from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, List, Optional

State = Dict[str, Any]
NodeCallable = Callable[[State], Awaitable[State] | State]


@dataclass
class Condition:
    key: str
    op: str
    value: Any

    def matches(self, state: State) -> bool:
        if self.key not in state:
            return False
        lhs = state[self.key]
        rhs = self.value
        if self.op == "eq":
            return lhs == rhs
        if self.op == "ne":
            return lhs != rhs
        if self.op == "lt":
            return lhs < rhs
        if self.op == "lte":
            return lhs <= rhs
        if self.op == "gt":
            return lhs > rhs
        if self.op == "gte":
            return lhs >= rhs
        return False


@dataclass
class EdgeCase:
    target: Optional[str]
    condition: Optional[Condition] = None


@dataclass
class Graph:
    nodes: Dict[str, NodeCallable]
    edges: Dict[str, List[EdgeCase]]
    start: str

    def next_node(self, current: str, state: State) -> Optional[str]:
        cases = self.edges.get(current, [])
        for case in cases:
            if case.condition is None or case.condition.matches(state):
                return case.target
        return None
