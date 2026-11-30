# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
import os
import sys

block_cipher = None

PROJ_DIR = Path(r"C:\Users\ELCOT\.gemini\antigravity\scratch\NeonEternal")
SRC_DIR = PROJ_DIR / "src"

# Add src to sys.path during analysis
sys.path.insert(0, str(SRC_DIR))

# Collect VLC files if available
vlc_datas = []
vlc_bin = Path(r"C:\Program Files\VideoLAN\VLC")
if vlc_bin.exists():
    libvlc = vlc_bin / "libvlc.dll"
    libvlccore = vlc_bin / "libvlccore.dll"
    plugins = vlc_bin / "plugins"

    if libvlc.exists():
        vlc_datas.append((str(libvlc), "vlc"))
    if libvlccore.exists():
        vlc_datas.append((str(libvlccore), "vlc"))
    if plugins.exists():
        vlc_datas.append((str(plugins), "vlc/plugins"))

# Assets
datas = [
    (str(PROJ_DIR / "assets" / "NeonEternal.ico"), "assets"),
] + vlc_datas

a = Analysis(
    [str(SRC_DIR / "neon_eternal" / "main.py")],
    pathex=[str(SRC_DIR)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "pydantic",
        "pydantic.deprecated",
        "pydantic_core",
        "vlc",
        "pycaw",
        "pycaw.pycaw",
        "comtypes",
        "comtypes.client",
        "comtypes.gen",
        "psutil",
        "neon_eternal",
        "neon_eternal.core",
        "neon_eternal.core.paths",
        "neon_eternal.core.logger",
        "neon_eternal.core.config",
        "neon_eternal.core.dpi",
        "neon_eternal.core.single_instance",
        "neon_eternal.core.taskbar_watchdog",
        "neon_eternal.core.watchdog",
        "neon_eternal.core.wallpaper_manager",
        "neon_eternal.win32",
        "neon_eternal.win32.acrylic",
        "neon_eternal.win32.taskbar",
        "neon_eternal.win32.hotkey",
        "neon_eternal.win32.monitor",
        "neon_eternal.win32.fullscreen",
        "neon_eternal.win32.power",
        "neon_eternal.win32.audio",
        "neon_eternal.win32.media",
        "neon_eternal.win32.wallpaper_static",
        "neon_eternal.win32.wallpaper_live",
        "neon_eternal.win32.startup",
        "neon_eternal.ui",
        "neon_eternal.ui.tray",
        "neon_eternal.ui.island",
        "neon_eternal.ui.settings_window",
        "neon_eternal.ui.widgets",
        "neon_eternal.ui.widgets.quick_toggle",
        "neon_eternal.ui.widgets.volume_slider",
        "neon_eternal.ui.widgets.quick_actions",
        "neon_eternal.ui.widgets.media_card",
        "neon_eternal.ui.widgets.shortcuts_grid",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "unittest", "pydoc"],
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
    name="NeonEternal",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Windowed GUI application
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(PROJ_DIR / "assets" / "NeonEternal.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="NeonEternal",
)
