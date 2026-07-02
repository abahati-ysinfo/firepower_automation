# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for FTD FDM Stage Runner
#
# Build with:
#   cd backend
#   pyinstaller pyinstaller.spec
#
# Prerequisites:
#   1. Build frontend first: cd ../frontend && npm run build
#   2. Install PyInstaller: pip install pyinstaller
#
# Output: dist/ftd-fdm-stage-runner/ftd-fdm-stage-runner.exe

import os
import sys

block_cipher = None

# Paths
backend_dir = os.path.abspath('.')
frontend_dist = os.path.join(backend_dir, '..', 'frontend', 'dist')

# Ensure frontend is built
if not os.path.exists(frontend_dist):
    print("ERROR: Frontend not built. Run 'cd ../frontend && npm run build' first.")
    sys.exit(1)

a = Analysis(
    ['app/main.py'],
    pathex=[backend_dir],
    binaries=[],
    datas=[
        # Bundle the built frontend
        (frontend_dist, 'frontend/dist'),
        # Bundle the sample config
        ('stage4.yaml', '.'),
    ],
    hiddenimports=[
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        'app.api.sessions',
        'app.api.discovery',
        'app.api.phases',
        'app.api.workbench',
        'app.api.deploy',
        'app.api.config',
        'app.api.logs',
        'app.api.router',
        'app.core.settings',
        'app.core.fdm_client',
        'app.core.session_manager',
        'app.core.logging_config',
        'app.services.discovery_service',
        'app.services.preflight_service',
        'app.services.phase_zones',
        'app.services.phase_subinterfaces',
        'app.services.phase_networks',
        'app.services.phase_routes',
        'app.services.phase_bgp',
        'app.services.deploy_service',
        'app.services.verify_service',
        'app.services.diff_engine',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ftd-fdm-stage-runner',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ftd-fdm-stage-runner',
)
