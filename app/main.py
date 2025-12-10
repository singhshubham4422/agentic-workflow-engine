from __future__ import annotations

from fastapi import FastAPI

from app.api.routes import router
from app.engine.registry import ToolRegistry
from app.engine.storage import GraphStore, RunStore
from app.workflows.code_review import build_code_review_graph, register_code_review_tools

app = FastAPI(title="Minimal Workflow Engine", version="0.1.0")


@app.on_event("startup")
def bootstrap() -> None:
    app.state.registry = ToolRegistry()
    register_code_review_tools(app.state.registry)
    app.state.graph_store = GraphStore()
    app.state.run_store = RunStore()
    default_graph_id = app.state.graph_store.add(build_code_review_graph(), graph_id="code-review")
    app.state.default_graph_id = default_graph_id


app.include_router(router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "default_graph_id": getattr(app.state, "default_graph_id", None)}
