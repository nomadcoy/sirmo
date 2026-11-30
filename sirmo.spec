# -*- mode: python ; coding: utf-8 -*-
import os

from PyInstaller.utils.hooks import collect_data_files

ROOT = (
    os.path.abspath(SPECPATH) if "SPECPATH" in globals()
    else os.path.dirname(os.path.abspath(__file__))
)

datas = [(os.path.join(ROOT, "assets"), "assets")]
datas += collect_data_files("matplotlib")
datas += collect_data_files("reportlab")

hiddenimports = [
    "xlrd",
    "openpyxl",
    "pandas",
    "numpy",
    "matplotlib.backends.backend_agg",
]

a = Analysis(
    [os.path.join(ROOT, "sirmo.py")],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="SIRMO",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(ROOT, "assets", "sirmo.ico"),
)
