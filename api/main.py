"""MULE-GRAPH API + dashboard sunucusu (tek container, akış gerektirmez)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .graph_engine import graph_payload
from .scenarios import SCENARIOS, get_scenario
from .federated import run_federated

STATIC_DIR = Path(__file__).parent / "static"
app = FastAPI(title="Mule-Graph", version="1.0.0")


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/api/scenarios")
async def list_scenarios() -> dict:
    return {"scenarios": [
        {"id": s["id"], "label": s["label"], "type": s["type"]} for s in SCENARIOS
    ]}


@app.post("/api/scenario/{sid}")
async def run_scenario(sid: str) -> JSONResponse:
    s = get_scenario(sid)
    if s is None:
        return JSONResponse({"error": f"bilinmeyen senaryo: {sid}"}, status_code=404)
    payload = graph_payload(s["accounts"], s["transfers"])
    payload["scenario"] = {"id": s["id"], "label": s["label"], "type": s["type"]}
    return JSONResponse(payload)


@app.post("/api/federated/{sid}")
async def federated(sid: str) -> JSONResponse:
    s = get_scenario(sid)
    if s is None:
        return JSONResponse({"error": f"bilinmeyen senaryo: {sid}"}, status_code=404)
    return JSONResponse(run_federated(s["accounts"], s["transfers"]))


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))
