# LanHubHelper / J-Ka1CraftManager

A local Minecraft Java Edition server creator and manager inspired by AutoPalHelper. The primary flow is **choose a vanilla version, create a server, then generate a fresh world on first start**. You do not need an existing server or world.

## Current scope

- [x] React + Vite interface with a Python + FastAPI backend.
- [x] Vanilla release picker using Mojang's official version manifest.
- [x] Requirements checklist with boxed checkmarks, Xs, and unchecked indicators for version availability, Java, destination folder, and memory.
- [x] Download progress and verification against Mojang's published file size and SHA-1.
- [x] New server folder creation without overwriting an existing folder.
- [x] Save server name, location, version, Java executable, and memory limit.
- [x] In-app EULA link and an initially unchecked agreement box. Clicking Accept EULA writes the acceptance for that server; nothing is accepted silently.
- [x] Start, graceful stop, and restart after a clean exit.
- [x] Live console output, process status, RAM, CPU, and uptime.
- [x] Optional setup for an existing server JAR under Options.
- [ ] Automatic Java installation. The app checks Java and explains mismatches; the user installs/selects the required Java.
- [ ] Modded folder conversion and client/server mod filtering.
- [ ] Existing world imports (lower priority).
- [ ] Player management, backups, graphical server.properties editing, and remote-access setup.
- [ ] Multiple saved servers and a server selector. Currently one setup is active; creating another keeps the old folder but switches the active configuration.

## Requirements

- Windows development environment with Python 3.10+ and a Node.js version compatible with Vite 8.
- Dependencies installed using the commands below.
- Internet access to fetch Mojang's version metadata and server files.
- Java suitable for the selected Minecraft release. The required major version comes from Mojang's metadata. Older Java is blocked; newer Java produces a recommendation to use the release's matching version.
- Space for the server download and generated world; enough RAM for the server, Windows, and Minecraft client.

## Run on Windows

Open PowerShell in this project folder. One-time setup:

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
cd frontend
npm install
cd ..
```

Launch both local services:

```powershell
./start.ps1
```

If PowerShell does not allow the script, run this directly without changing your execution policy:

```powershell
backend/.venv/Scripts/python.exe run.py
```

Open http://127.0.0.1:5173. Keep the terminal open. Ctrl+C asks Minecraft to save and stop before exiting. Closing the browser does not stop a running Minecraft server. Do not forcibly close the terminal while a world is saving.

Use one app instance, without backend reload or multiple workers. The manager owns one Java process in memory. After an unexpected manager crash, check for an orphaned Java process before starting that server folder again.

## Create your first vanilla server

1. Open Create server (also shown on the empty dashboard).
2. Choose a released Minecraft version, server name, new folder, and memory allowance. The parent folder must already exist.
3. Click Check requirements. A checkmark means passed, an X explains a problem, and a dash means not checked. Editing a field resets the checklist. Java can be selected under Advanced.
4. Once requirements pass, click Create server. The app checks again, downloads and verifies the official JAR, and saves the setup. It does not start Minecraft yet.
5. Read the linked EULA, check the agreement box if you agree, and click Accept EULA. This choice is saved for this server.
6. When ready, click Start. Minecraft generates a fresh world. Watch Console until the status becomes Running.
7. Join with the matching Minecraft Java client at localhost:25565, unless you changed server-port in server.properties.
8. Click Stop and wait for Stopped. Restart waits for a clean exit before launching again; if stopping takes over 90 seconds, restart is cancelled without a forced kill.

A successful requirements check is a preflight, not a guarantee: folder permissions, free resources, and network conditions can change. Download interruptions and verification failures are reported, and files from a failed creation attempt are cleaned up. Some historical releases do not have an official server download and will fail the version check.

## Network and data

The interface uses 127.0.0.1:5173; the local API uses 127.0.0.1:8000. No port forwarding is needed to develop or join on the same PC. Campus networks may restrict other devices from joining. Minecraft's own listening address is controlled separately by server.properties. The app does not modify firewall or router settings.

Settings are stored in data/server.json. Server files live in the folder you selected (default: servers/MyServer). Local settings, generated servers, logs, dependencies, and Python environments are excluded from Git. Clone the project and install its dependencies on another PC; machine-specific paths and worlds do not travel with the code.

## Learn the code

Read [HowitWorks.txt](HowitWorks.txt) for a beginner-friendly file map and an explanation of the Create / Start / Stop flows.

## Verification and limits

```powershell
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests -v
cd frontend
npm run build
npm run lint
```

Automated tests cover process ownership and shutdown, HTTP validation and streaming, requirements checks, verified downloads, interrupted-download cleanup, and EULA gating. Test downloads use controlled fixture bytes; process tests use a small test program rather than Minecraft. Mojang's live version metadata has also been fetched successfully during development.

An actual Minecraft world has not been started or joined for this milestone. Real Minecraft gameplay testing is deferred at the user's request. This is a basic development version, not a packaged desktop installer.

Official references: [Minecraft server downloads](https://www.minecraft.net/en-us/download/server), [Minecraft EULA](https://aka.ms/MinecraftEULA), [FastAPI streaming responses](https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse).
