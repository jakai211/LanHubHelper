import asyncio
from contextlib import asynccontextmanager, contextmanager
import json
from pathlib import Path
import threading

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.manager import Manager, Settings
from backend.installer import Installer, CreateServer
from pydantic import BaseModel
from typing import Literal
import requests

manager = Manager(Path(__file__).resolve().parents[1] / "data" / "server.json")
actions = threading.Lock()
installer = Installer()


@contextmanager
def exclusive_action():
    if not actions.acquire(blocking=False):
        raise ValueError("Another server operation is in progress. Please wait.")
    try:
        yield
    finally:
        actions.release()


@asynccontextmanager
async def lifespan(app):
    (Path(__file__).resolve().parents[1] / 'servers').mkdir(exist_ok=True)
    yield
    await asyncio.to_thread(manager.shutdown)


app = FastAPI(lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def local_requests(request: Request, call_next):
    origin = request.headers.get("origin")
    if origin and origin not in {"http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8000", "http://localhost:8000"}:
        return JSONResponse({"detail": "Only the local app may access the server manager."}, status_code=403)
    if request.method not in {"GET", "HEAD"} and request.headers.get("x-lanhub-client") != "gui":
        return JSONResponse({"detail": "Missing local app request header."}, status_code=403)
    return await call_next(request)


@app.exception_handler(ValueError)
async def invalid_request(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=409)


@app.get("/api/status")
def status():
    return manager.snapshot()


@app.exception_handler(requests.RequestException)
async def network_error(request, exc):
    return JSONResponse({'detail': 'Could not reach Minecraft downloads. Check your internet connection and retry.'}, status_code=502)


@app.exception_handler(OSError)
async def file_error(request, exc):
    return JSONResponse({'detail': f'Could not access the server files: {exc.strerror or str(exc)}'}, status_code=409)


@app.get('/api/versions')
def versions():
    return {**installer.versions(), 'default_folder': str(Path(__file__).resolve().parents[1] / 'servers' / 'MyServer')}


@app.post('/api/create')
def create(request: CreateServer):
    with exclusive_action():
        try:
            installer.create(request, manager)
        except Exception:
            manager.set_install('Creation did not finish. Check the error and retry.')
            raise
    return manager.snapshot()


@app.post('/api/requirements')
def requirements(request: CreateServer):
    return installer.requirements(request)


class EulaAcceptance(BaseModel):
    accepted: Literal[True]


@app.post('/api/eula')
def eula(acceptance: EulaAcceptance):
    with exclusive_action():
        manager.accept_eula()
    return manager.snapshot()


@app.put("/api/settings")
def settings(settings: Settings):
    with exclusive_action():
        manager.save(settings)
    return manager.snapshot()


@app.post("/api/server/{action}")
def control(action: str):
    if action not in {"start", "stop", "restart"}:
        return JSONResponse({"detail": "Unknown server action."}, status_code=404)
    with exclusive_action():
        getattr(manager, action)()
    return manager.snapshot()


@app.get("/api/events")
async def events(request: Request):
    async def stream():
        while not await request.is_disconnected():
            yield f"data: {json.dumps(manager.snapshot())}\n\n"
            await asyncio.sleep(1)
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
