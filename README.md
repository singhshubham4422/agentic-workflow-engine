# Agentic Workflow Engine (FastAPI)

A minimal, research-oriented, backend-only agentic workflow engine inspired by LangGraph fundamentals. It executes Python function nodes on shared mutable state with conditional routing, looping, tool orchestration, and per-step logging, all via clean FastAPI APIs. A complete Code Review Mini-Agent is bundled to demonstrate real looped execution and termination.

---

## ✅ Architecture at a Glance

- Engine core: `app/engine/graph.py` (graph, edges, conditions); `runner.py` (execution engine, async-safe, logging, loop protection); `storage.py` (in-memory GraphStore & RunStore); `registry.py` (tool registry).
- API layer: `POST /graph/create`, `POST /graph/run`, `GET /graph/state/{run_id}` in `app/api/routes.py`.
- Default workflow: preloaded at startup with ID `code-review` via `app/workflows/code_review.py` (also lazily initialized if startup is skipped in tests).
- State model: plain Python dict shared across nodes; request/response schemas in `app/models.py`.

---

## ✅ Quickstart

1) Install dependencies
```bash
pip install -r requirements.txt
```
2) Run the API
```bash
python -m uvicorn app.main:app --reload
```
3) Smoke-test the default workflow
```bash
curl -X POST http://localhost:8000/graph/run \
  -H "Content-Type: application/json" \
  -d '{"graph_id": "code-review", "initial_state": {"code": "def add(a,b):\n    return a+b"}}'
```
4) Check run state
```bash
curl http://localhost:8000/graph/state/<run_id>
```

---

## ✅ API Contracts

- `POST /graph/create`
  - Body: `{ "workflow": "code_review" }` or custom `{ "nodes": [...], "edges": {...}, "start": "node" }`
  - Response: `{ "graph_id": "..." }`
- `POST /graph/run`
  - Body: `{ "graph_id": "...", "initial_state": { ... } }`
  - Response: `{ "run_id": "...", "final_state": { ... }, "log": [...] }`
- `GET /graph/state/{run_id}`
  - Response: `{ "run_id": "...", "status": "...", "state": { ... }, "log": [...] }`

Execution is synchronous; logs are ordered per-node enter/exit. State is checkpointed after each node.

---

## ✅ Code Review Mini-Agent (Default Graph)

All rules are deterministic and ML-free.

Nodes
- `extract`: parse functions from `state["code"]`, capturing name, args, length, docstring flag, and branching count.
- `complexity`: compute `complexity_score` from length, args, and branching.
- `issues`: detect missing docstrings, too many params, long or highly nested functions; also calls `detect_smells` from the tool registry.
- `suggest`: emit improvement suggestions and recompute `quality_score` from complexity and issue count.
- `evaluate`: check `quality_score >= threshold` (default 80); if not met, it programmatically reduces issues/length/branching to simulate refactors, then loops back.

Looping logic
- Route: `extract -> complexity -> issues -> suggest -> evaluate`
- From `evaluate`: if `meets_threshold` is true, terminate (no target). If false, route back to `complexity`. A max-iteration safety valve prevents runaway loops and sets `forced_exit` if triggered.

---

## ✅ Custom Graph Shape

- Nodes: any registered Python callables (library includes `extract`, `complexity`, `issues`, `suggest`, `evaluate`).
- Edges: direct (`"node": "target"`) or conditional list with `{ "condition": {"key", "op", "value"}, "target": "..." }`.
- Start: required entry node name.

Example payload
```json
{
  "nodes": ["extract", "complexity", "issues", "suggest", "evaluate"],
  "edges": {
    "extract": "complexity",
    "complexity": "issues",
    "issues": "suggest",
    "suggest": "evaluate",
    "evaluate": [
      {"condition": {"key": "meets_threshold", "op": "eq", "value": false}, "target": "complexity"}
    ]
  },
  "start": "extract"
}
```

---

## ✅ Tool Registry

- Defined in `app/engine/registry.py`; default tools registered at startup (or lazily on first use).
- Tools are simple Python callables; nodes may accept the registry to resolve tools like `detect_smells`.

---

## ✅ Storage & Execution Safety

- Storage: in-memory `GraphStore` and `RunStore` hold graphs and per-run state/log snapshots.
- Execution log: ordered `enter:`/`exit:` events per node, persisted on each step.
- Async-safe: runner accepts sync or async node functions.
- Loop protection: convergence adjustments plus `max_iterations` guard against infinite runs; `forced_exit` signals guarded termination.

---

## ✅ API Proof (Swagger Tests)

All core APIs were exercised via FastAPI Swagger UI:
- Health check confirmation
- Graph creation with dynamic nodes and conditional edges
- Workflow execution with shared state and loop termination
- Run state inspection with persistent logs

Screenshots (GitHub-friendly):
- `![Swagger Overview](Screenshots/02_swagger_overview.png)`
- `![Graph Created](Screenshots/03_graph_created.png)`
- `![Graph Run](Screenshots/04_graph_run.png)`
- `![Run State](Screenshots/05_run_state.png)`
- `![Health Check](Screenshots/01_health_check.png)`

---

## ✅ Possible Improvements

- Persist graphs and runs to SQLite/Postgres.
- WebSocket step-by-step execution streaming.
- Background/async job execution endpoint.
- Stronger graph validation and cycle detection.
- Public API for dynamic tool registration.
