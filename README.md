# FTD FDM Stage Runner

A local web-based GUI tool for configuring a standalone Cisco Secure Firewall Threat Defense (FTDv 7.7.0) managed by Firewall Device Manager (FDM) using the official FTD/FDM REST API.

## Features

- **Session Management** — Authenticate to FDM, keep token alive for backend lifetime
- **Preflight Checks** — Verify API version, reachability, pending changes, parent interface before any apply
- **Discovery** — Enumerate all live firewall objects (interfaces, zones, routes, BGP)
- **Phase-based Deployment** — Idempotent zone/subinterface/network/route/BGP configuration
- **REST API Workbench** — Execute arbitrary GET/POST/PUT/DELETE calls with JSON editor
- **Config Import** — Load declarative YAML/JSON configs from the UI
- **Deploy & Verify** — Push pending changes and validate with API + suggested CLI commands
- **Masked Audit Logging** — Full request/response JSONL logs with secrets redacted

## Architecture

- **Backend:** Python 3.11 + FastAPI (serves API + built frontend)
- **Frontend:** React + TypeScript + Vite + Tailwind CSS + shadcn/ui
- **Launch:** PowerShell script (`start.ps1`) or standalone `.exe` (PyInstaller)

## Quick Start

### Using PowerShell (development)

```powershell
.\start.ps1
```

This installs dependencies, starts the backend on port 8000, builds the frontend, and opens your browser.

### Using the .exe (distribution)

```powershell
.\ftd-fdm-stage-runner.exe
```

No Python or Node.js required on the target machine.

## Project Structure

```
backend/           Python FastAPI backend
  app/api/         API route handlers
  app/core/        FDM client, session manager, settings, logging
  app/models/      Pydantic data models
  app/services/    Phase runner business logic
frontend/          React SPA
  src/pages/       UI pages (Dashboard, Sessions, Discovery, Phases, Workbench, Config, Logs)
  src/components/  Reusable UI components
start.ps1          PowerShell launcher
stage4.yaml        Sample declarative config
```

## v1 Scope

**In:** Interfaces, zones, subinterfaces, network objects, static peer routes, BGP, deploy, verification, REST workbench, config import, logging.

**Out:** Access-control policies, NAT, route-maps/prefix-lists, multi-firewall, FMC, delete/rebuild.
