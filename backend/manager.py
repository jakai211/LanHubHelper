"""Single-server process ownership. Minecraft receives a graceful `stop` command."""
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time
from collections import deque

import psutil
from pydantic import BaseModel, Field


class Settings(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    folder: str = Field(min_length=1)
    jar: str = Field(default="server.jar", min_length=1)
    java: str = Field(default="java", min_length=1)
    memory_mb: int = Field(default=2048, ge=512, le=65536)
    minecraft_version: str | None = None
    java_major: int | None = None


class Manager:
    def __init__(self, config_path: Path):
        self.config_path = config_path
        self.lock = threading.RLock()
        self.process = None
        self.reader = None
        self.monitor = None
        self.state = "stopped"
        self.error = None
        self.started_at = None
        self.lines = deque(maxlen=1000)
        self.settings = None
        self.install = None
        try:
            if config_path.exists():
                self.settings = Settings.model_validate_json(config_path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            self.error = f"Could not load saved settings: {exc}"

    def log(self, text):
        with self.lock:
            self.lines.append(text.rstrip()[:16000])

    def set_install(self, message, percent=None, warning=None):
        with self.lock:
            self.install = {'message': message, 'percent': percent, 'warning': warning}

    def eula_accepted(self):
        if not self.settings:
            return False
        try:
            text = (Path(self.settings.folder) / 'eula.txt').read_text(encoding='utf-8')
            return any(line.strip().lower() == 'eula=true' for line in text.splitlines())
        except OSError:
            return False

    def accept_eula(self):
        with self.lock:
            if not self.settings or self.process is not None:
                raise ValueError('Configure a server and stop it before accepting its EULA.')
            (Path(self.settings.folder) / 'eula.txt').write_text('# Accepted by the user in LanHubHelper.\neula=true\n', encoding='utf-8')
            self.error = None

    def validate(self, settings):
        folder = Path(settings.folder).expanduser().resolve()
        if not folder.is_dir():
            raise ValueError("Server folder does not exist.")
        jar = (folder / settings.jar).resolve()
        if jar.parent != folder or jar.suffix.lower() != ".jar" or not jar.is_file():
            raise ValueError("Choose a .jar file directly inside the server folder.")
        java = shutil.which(settings.java)
        if not java:
            raise ValueError("Java was not found. Enter the full path to java.exe.")
        return folder, jar, java

    def save(self, settings):
        with self.lock:
            if self.process is not None:
                raise ValueError("Stop the server before changing its settings.")
            folder, jar, _ = self.validate(settings)
            settings = settings.model_copy(update={"folder": str(folder), "jar": jar.name})
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.config_path.with_suffix(".tmp")
            temporary.write_text(settings.model_dump_json(indent=2), encoding="utf-8")
            temporary.replace(self.config_path)
            self.settings = settings
            self.error = None
            self.state = "stopped"

    def start(self):
        with self.lock:
            if self.process is not None:
                raise ValueError("The server is already starting, running, or stopping.")
            if not self.settings:
                raise ValueError("Save your server setup first.")
            folder, jar, java = self.validate(self.settings)
            if self.settings.minecraft_version:
                from backend.installer import java_check
                java_check(self.settings.java, self.settings.java_major or 8)
                if not self.eula_accepted():
                    raise ValueError('Review and accept the Minecraft EULA in the Server tab before starting.')
            self.error = None
            self.state = "starting"
            self.log("[Manager] Starting Java. Waiting for Minecraft to report ready...")
            try:
                process = subprocess.Popen(
                    [java, "-Xms512M", f"-Xmx{self.settings.memory_mb}M", "-jar", str(jar), "nogui"],
                    cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                    bufsize=1, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                )
            except OSError as exc:
                self.state = "failed"
                self.error = f"Could not launch Java: {exc}"
                raise ValueError(self.error) from exc
            self.process = process
            self.started_at = time.monotonic()
            try:
                self.monitor = psutil.Process(process.pid)
                self.monitor.cpu_percent()
            except psutil.Error:
                self.monitor = None
            self.reader = threading.Thread(target=self._read, args=(process,), daemon=True)
            self.reader.start()

    def _read(self, process):
        ready = False
        code = -1
        try:
            for line in process.stdout:
                self.log(line)
                if 'Done (' in line and 'For help' in line:
                    ready = True
                    with self.lock:
                        if self.state == "starting":
                            self.state = "running"
            code = process.wait()
        except (OSError, ValueError) as exc:
            self.log(f"[Manager] Console read failed: {exc}")
            code = process.wait()
        finally:
            process.stdout.close()
            process.stdin.close()
            with self.lock:
                requested_stop = self.state == "stopping"
                self.process = None
                self.monitor = None
                self.started_at = None
                self.state = "stopped" if code == 0 and (ready or requested_stop) else "failed"
                if self.state == "failed":
                    self.error = f"Minecraft exited (code {code}). Check the console for details, including Java compatibility or eula.txt."
                self.log(f"[Manager] Server exited with code {code}.")

    def stop(self):
        with self.lock:
            if self.process is None:
                raise ValueError("The server is not running.")
            if self.state == "stopping":
                return
            try:
                self.process.stdin.write("stop\n")
                self.process.stdin.flush()
            except (OSError, ValueError) as exc:
                raise ValueError("Server is exiting; wait for its final status.") from exc
            self.state = "stopping"
            self.log("[Manager] Stop requested. Waiting for Minecraft to save and exit...")

    def restart(self):
        self.stop()
        with self.lock:
            reader = self.reader
        reader.join(timeout=90)
        if reader.is_alive():
            raise ValueError("Server is still saving or stopping. Restart cancelled; no forced shutdown was performed.")
        if self.state != "stopped":
            raise ValueError("Server did not stop cleanly. Check the console before starting it again.")
        self.start()

    def shutdown(self):
        with self.lock:
            active = self.process is not None
        if active:
            try:
                self.stop()
            except ValueError:
                pass
            # Never force-kill Minecraft while it may be saving a world.
            self.reader.join()

    def snapshot(self):
        with self.lock:
            memory = cpu = None
            if self.monitor:
                try:
                    memory = round(self.monitor.memory_info().rss / 1024**2)
                    cpu = round(self.monitor.cpu_percent(), 1)
                except psutil.Error:
                    pass
            return {
                "settings": self.settings.model_dump() if self.settings else None,
                "state": self.state, "error": self.error,
                "memory_mb": memory, "cpu_percent": cpu,
                "uptime_seconds": int(time.monotonic() - self.started_at) if self.started_at else 0,
                "lines": list(self.lines),
                "install": self.install,
                "eula_accepted": self.eula_accepted(),
            }
