from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.engine.graph import Condition, EdgeCase, Graph
from app.engine.registry import ToolRegistry
from app.engine.runner import execute_graph
from app.engine.storage import GraphStore, RunStore
from app.models import GraphCreateRequest, GraphCreateResponse, GraphRunRequest, GraphRunResponse, RunStateResponse
from app.workflows.code_review import AVAILABLE_NODES, build_code_review_graph

router = APIRouter()


def _get_stores(request: Request) -> tuple[GraphStore, RunStore]:
    state = request.app.state
    if not hasattr(state, "graph_store") or not hasattr(state, "run_store") or not hasattr(state, "registry"):
        # Fallback initialization if startup hook did not run (e.g., TestClient misuse)
        state.registry = getattr(state, "registry", None) or ToolRegistry()
        state.graph_store = getattr(state, "graph_store", None) or GraphStore()
        state.run_store = getattr(state, "run_store", None) or RunStore()
        if not getattr(state, "default_graph_id", None):
            from app.workflows.code_review import build_code_review_graph

            state.default_graph_id = state.graph_store.add(build_code_review_graph(), graph_id="code-review")
    return state.graph_store, state.run_store


@router.post("/graph/create", response_model=GraphCreateResponse)
async def create_graph(payload: GraphCreateRequest, request: Request) -> GraphCreateResponse:
    graph_store, _ = _get_stores(request)

    if payload.workflow == "code_review":
        graph = build_code_review_graph()
        graph_id = graph_store.add(graph)
        return GraphCreateResponse(graph_id=graph_id)

    if not payload.nodes or not payload.edges or not payload.start:
        raise HTTPException(status_code=400, detail="nodes, edges, and start are required when workflow is not provided")

    unknown = [n for n in payload.nodes if n not in AVAILABLE_NODES]
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown nodes: {', '.join(unknown)}")

    graph = Graph(nodes={name: AVAILABLE_NODES[name] for name in payload.nodes}, edges=_parse_edges(payload.edges), start=payload.start)
    graph_id = graph_store.add(graph)
    return GraphCreateResponse(graph_id=graph_id)


@router.post("/graph/run", response_model=GraphRunResponse)
async def run_graph(payload: GraphRunRequest, request: Request) -> GraphRunResponse:
    graph_store, run_store = _get_stores(request)
    try:
        graph = graph_store.get(payload.graph_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Graph not found")

    registry = request.app.state.registry
    run_record = run_store.create(payload.graph_id, payload.initial_state)
    log = await execute_graph(graph, run_record.state, run_store, run_record.run_id, registry)
    run_record = run_store.get(run_record.run_id)
    return GraphRunResponse(run_id=run_record.run_id, final_state=run_record.state, log=log)


@router.get("/graph/state/{run_id}", response_model=RunStateResponse)
async def get_run_state(run_id: str, request: Request) -> RunStateResponse:
    _, run_store = _get_stores(request)
    try:
        record = run_store.get(run_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunStateResponse(run_id=record.run_id, status=record.status, state=record.state, log=record.log)


def _parse_edges(raw_edges: dict) -> dict:
    parsed = {}
    for key, value in raw_edges.items():
        cases: list[EdgeCase] = []
        if isinstance(value, str):
            cases.append(EdgeCase(target=value))
        elif isinstance(value, list):
            for item in value:
                condition_data = item.get("condition") if isinstance(item, dict) else None
                condition = None
                if condition_data:
                    condition = Condition(
                        key=condition_data["key"],
                        op=condition_data.get("op", "eq"),
                        value=condition_data.get("value"),
                    )
                target = item.get("target") if isinstance(item, dict) else None
                cases.append(EdgeCase(condition=condition, target=target))
        parsed[key] = cases
    return parsed
