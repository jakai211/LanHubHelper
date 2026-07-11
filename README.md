# LanHubHelper
# Minecraft Server Manager

A local-first Minecraft server management application inspired by the workflow of AutoPalExpress, built for hosting and managing my own servers rather than providing commercial hosting.

## Goals

* Install Minecraft servers from a simple interface.
* Support multiple server types:

  * Vanilla
  * Paper
  * Fabric
  * Forge
  * NeoForge
  * Quilt
* Import existing Minecraft servers.
* Support importing modpack server files.
* Start, stop, and restart servers.
* View and interact with the live server console.
* Edit `server.properties` through a graphical interface.
* Manage worlds, backups, and server settings.
* Monitor server status, RAM usage, uptime, and connected players.
* Eventually support one-click installation of supported modpacks where possible.

## Planned Tech Stack

### Frontend

* React
* Vite

### Backend

* Python
* FastAPI

### Development Tools

* Visual Studio Code
* Git & GitHub

## Project Vision

The goal is to create a clean, modern desktop-style web application that makes hosting Minecraft servers simple without manually editing configuration files or using command-line tools. While Minecraft is the primary focus, the architecture should be modular enough to support additional dedicated game servers in the future.

## Status

🚧 In Development Phase

### Completed

- ✅ React + Vite frontend scaffolding
- ✅ Multi-page UI layout (Server, Options, Console, Players & Backups, Connect2Me)
- ✅ Server overview page with live stats (RAM, CPU, players, uptime)
- ✅ Options page with collapsible world settings and server properties
- ✅ Console page with live output and log viewer
- ✅ Players page showing online/AFK players with ping
- ✅ Backups page with backup history and timestamps
- ✅ Connect2Me page with port-forwarding instructions
- ✅ Dark theme UI with responsive design
- ✅ Sidebar navigation and server selector

### In Progress

- 🔄 Backend API setup (FastAPI, Python)
- 🔄 Database schema for server configurations
- 🔄 Server process management (start/stop/restart)
- 🔄 Server installation workflows (Vanilla, Paper, Fabric, Forge, etc.)
- 🔄 World and modpack import functionality
- 🔄 Live console integration and log streaming
- 🔄 Player tracking and monitoring
- 🔄 Backup system implementation

