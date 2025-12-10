from __future__ import annotations

import inspect
from typing import List, Optional

from .graph import Graph, State
from .registry import ToolRegistry
from .storage import RunStore


async def execute_graph(
    graph: Graph,
    initial_state: State,
    run_store: RunStore,
    run_id: str,
    registry: Optional[ToolRegistry] = None,
) -> List[str]:
    state: State = dict(initial_state)
    log: List[str] = []
    current = graph.start

    while current:
        node_fn = graph.nodes[current]
        log.append(f"enter:{current}")
        result = _invoke_node(node_fn, state, registry)
        if inspect.isawaitable(result):
            state = await result
        else:
            state = result
        log.append(f"exit:{current}")
        run_store.update(run_id, state, log, status="running")
        current = graph.next_node(current, state)

    run_store.update(run_id, state, log, status="completed")
    return log


def _invoke_node(node_fn, state: State, registry: Optional[ToolRegistry]):
    try:
        return node_fn(state, registry)
    except TypeError:
        return node_fn(state)
