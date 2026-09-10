"""Run both local services. Ctrl+C gracefully stops Minecraft before exiting."""
import os
from pathlib import Path
import shutil
import subprocess

import uvicorn

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    node = shutil.which("node")
    vite = ROOT / "frontend/node_modules/vite/bin/vite.js"
    if not node or not vite.exists():
        raise SystemExit("Install Node.js and run npm install in frontend first.")
    frontend = subprocess.Popen(
        [node, str(vite)], cwd=ROOT / "frontend",
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    try:
        print("Open http://127.0.0.1:5173 — Ctrl+C stops the app and saves the running server.", flush=True)
        uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, timeout_graceful_shutdown=3)
    finally:
        frontend.terminate()
        frontend.wait()
