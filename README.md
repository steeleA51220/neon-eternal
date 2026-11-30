# 🌌 Neon Eternal — Windows Dynamic Island + Desktop Controller

> A modular, offline-first, production-grade Windows desktop application built with **PyQt6** and native **Win32 APIs** (`ctypes`), featuring real Acrylic glassmorphism, an animated top Dynamic Island, fail-safe taskbar control, and a battery-aware live motion wallpaper engine.

---

## ⚡ Overview & Features

### 1. 🌌 Top Dynamic Island / Notch Overlay
- **Docked Top-Center:** Frameless, translucent pill anchored at the top-center of the primary display (or user-selected monitor).
- **True Acrylic Blur:** Employs Win32 `SetWindowCompositionAttribute` (`ACCENT_ENABLE_ACRYLICBLURBEHIND`) for genuine Windows acrylic glass blur rather than simple alpha translucency.
- **Neon Glow Border:** Subtle pulsing gradient border (`#00F0FF` cyan to `#FF007F` magenta) with an animated collapsed "NE" monogram.
- **Smooth Geometry Transitions:** `QPropertyAnimation` with cubic easing curves for responsive expand-on-hover and debounced collapse-on-leave.
- **Auto-Hide in Fullscreen:** Automatically hides the island when fullscreen games, presentations, or video players are active.

### 2. ⚡ Interactive Expanded Control Center
- **Taskbar Quick Toggle:** Real-time animated neon pill switch to hide or reveal the Windows taskbar.
- **Master Volume Slider:** Windows Core Audio control via `pycaw` with horizontal neon gradient slider and instant mute toggle.
- **Windows Quick Actions:** Direct launch triggers for native Windows Wi-Fi (`ms-settings:network-wifi`), Bluetooth (`ms-settings:bluetooth`), Night Light (`ms-settings:nightlight`), and live battery percentage monitor.
- **Now Playing Media Transport:** Dispatches system media transport keys (⏮ Previous, ⏯ Play/Pause, ⏭ Next) to control Spotify, Apple Music, and web audio.
- **Shortcuts Grid:** Fast launcher for Windows Terminal, Notepad, Calculator, and Task Manager.

### 3. 🛡️ Windows Taskbar Controller — 5-Layer Fail-Safe System
The taskbar is controlled via Win32 `ShowWindow` (`SW_HIDE` / `SW_SHOW`) targeting `Shell_TrayWnd` and all multi-monitor `Shell_SecondaryTrayWnd` windows. Because taskbar hiding can be disruptive if an app crashes, Neon Eternal enforces **five redundant fail-safes**:
1. **Global Hotkey (`Ctrl+Alt+T`):** Registered system-wide via native Win32 `RegisterHotKey` (no external keyboard hook drivers or polling loops).
2. **System Tray Recovery Action:** Accessible via right-click -> *"🛡️ Restore Taskbar"*.
3. **Emergency Dialog Button:** A prominent red recovery button in the Settings window.
4. **In-Process Watchdog Thread:** Runs every 2 seconds to detect `explorer.exe` restarts and auto-restores the taskbar during secure desktop events (UAC elevation prompts and `Win+L` lock screen).
5. **Decoupled Watchdog Subprocess (`core/watchdog.py`):** Spawns as a detached process monitoring the main application's PID via `WaitForSingleObject`. If the main process terminates unexpectedly or is force-killed, the watchdog immediately restores the taskbar and exits cleanly.

### 4. 🖼️ Wallpaper Engine (Static & Live Motion)
- **Keep Current:** Retains current desktop wallpaper without alterations.
- **Normal Static Wallpaper:** Sets `.jpg`, `.png`, `.webp`, or `.bmp` wallpapers via Win32 `SystemParametersInfoW(SPI_SETDESKWALLPAPER)`.
- **Live Motion Wallpaper (WorkerW + VLC):**
  - Embeds a looping video (`.mp4`, `.webm`, `.avi`) behind Windows desktop icons using the `Progman` / `WorkerW` window hierarchy.
  - Powered by embedded 64-bit VLC libraries (`libvlc.dll`, `libvlccore.dll`, and 360+ plugins) bundled directly into the distribution — **no external VLC installation required**.
  - **Battery & Fullscreen Awareness:** Automatically pauses video playback when running on battery power or when a fullscreen app/game is active to conserve battery and GPU resources.

### 5. ⚙️ Settings Window & Preferences
- **Dark Glassmorphism GUI:** Native Windows 11/10 immersive dark mode title bar (`DWMWA_USE_IMMERSIVE_DARK_MODE`).
- **Live Preview Architecture:**
  - **Apply:** Previews wallpaper and taskbar modifications immediately without persisting to disk.
  - **OK:** Commits changes, saves to `%APPDATA%\NeonEternal\config\settings.json`, and closes dialog.
  - **Cancel:** Instantly rolls back any active preview back to the last-saved state.
- **Diagnostics:** One-click shortcuts to open the rotating log file or the configuration folder.

---

## 📁 Project Architecture

```
NeonEternal/
├── assets/
│   └── NeonEternal.ico              # Multi-size high-DPI Windows application icon
├── installer/
│   └── NeonEternal.iss              # Inno Setup 6 compilation script
├── src/
│   └── neon_eternal/
│       ├── core/
│       │   ├── paths.py             # %APPDATA%\NeonEternal dynamic path resolution
│       │   ├── logger.py            # Rotating file logger (1MB, 3 backups) + stdout
│       │   ├── config.py            # Pydantic V2 schema with migration support
│       │   ├── dpi.py               # Win32 Per-Monitor V2 DPI awareness initialization
│       │   ├── single_instance.py   # QSharedMemory single-instance exclusion lock
│       │   ├── taskbar_watchdog.py  # In-process UAC & explorer restart supervisor
│       │   ├── watchdog.py          # Standalone safety subprocess monitoring parent PID
│       │   └── wallpaper_manager.py # Apply/OK/Cancel wallpaper lifecycle coordinator
│       ├── win32/
│       │   ├── acrylic.py           # SetWindowCompositionAttribute acrylic blur
│       │   ├── monitor.py           # QScreen & GetSystemMetrics top-center docking
│       │   ├── fullscreen.py        # Foreground window rect vs monitor rect checker
│       │   ├── taskbar.py           # Shell_TrayWnd show/hide & desktop attachment
│       │   ├── hotkey.py            # Win32 RegisterHotKey & Qt native event filter
│       │   ├── power.py             # GetSystemPowerStatus battery detection
│       │   ├── audio.py             # pycaw Core Audio master volume & mute
│       │   ├── media.py             # Virtual key event dispatcher (VK_MEDIA_*)
│       │   ├── wallpaper_static.py  # SystemParametersInfoW desktop wallpaper setter
│       │   ├── wallpaper_live.py    # VLC video player reparented to desktop HWND
│       │   └── startup.py           # HKCU Run registry key management
│       ├── ui/
│       │   ├── tray.py              # System tray controller with dynamic warning icon
│       │   ├── island.py            # DynamicIslandWindow top overlay widget
│       │   ├── settings_window.py   # Tabbed preferences dialog with Apply/OK/Cancel
│       │   └── widgets/
│       │       ├── quick_toggle.py  # Custom animated neon toggle switch
│       │       ├── volume_slider.py # Custom styled slider with mute button
│       │       ├── quick_actions.py # Wi-Fi, Bluetooth, Night Light, Battery toolbar
│       │       ├── media_card.py    # Transport buttons & track display
│       │       └── shortcuts_grid.py# Windows utilities launcher
│       └── main.py                  # Main entry point & application coordinator
├── tests/
│   ├── test_step1.py                # Foundation, logging, config & mutex tests
│   ├── test_step2.py                # Dynamic Island & acrylic blur tests
│   ├── test_step3.py                # Taskbar hider & hotkey tests
│   ├── test_step4.py                # Static & live VLC wallpaper engine tests
│   ├── test_step5.py                # Expanded control center & audio tests
│   ├── test_step6.py                # Settings window & preferences tests
│   ├── test_step7.py                # Binary packaging & installer tests
│   └── run_all_tests.py             # Master verification test suite runner
├── build.py                         # PyInstaller onedir + Inno Setup build pipeline
├── NeonEternal.spec                 # PyInstaller bundling manifest
└── requirements.txt                 # Python dependencies
```

---

## 🚀 Getting Started

### Prerequisites
- **Operating System:** Windows 10 (21H2+) or Windows 11 (64-bit).
- **Python:** Python 3.10 to 3.15 (64-bit).

### Installation & Execution from Source
```powershell
# 1. Clone or navigate to the repository
cd "C:\Users\ELCOT\.gemini\antigravity\scratch\NeonEternal"

# 2. Install dependencies
python -m pip install -r requirements.txt

# 3. Launch Neon Eternal
python -m neon_eternal.main
```

---

## 🧪 Verification & Automated Testing

Neon Eternal includes a comprehensive verification test suite covering all 7 layers of the system:
```powershell
# Run the master verification suite
python tests/run_all_tests.py
```

Sample output:
```text
=================================================================
       NEON ETERNAL — MASTER VERIFICATION TEST RUNNER            
=================================================================

[*] Running Step 1: Foundation, Logging, Config & Mutex (test_step1.py)... [PASS] (1.61s)
[*] Running Step 2: Dynamic Island & Win32 Acrylic Blur (test_step2.py)... [PASS] (1.47s)
[*] Running Step 3: Taskbar Hider & Watchdog Subprocess (test_step3.py)... [PASS] (1.63s)
[*] Running Step 4: Static & Live VLC Wallpaper Engine (test_step4.py)... [PASS] (1.65s)
[*] Running Step 5: Expanded Island & System Controls (test_step5.py)... [PASS] (1.46s)
[*] Running Step 6: Settings Window & Preferences GUI (test_step6.py)... [PASS] (1.52s)
[*] Running Step 7: Standalone Binaries & Installer Exe (test_step7.py)... [PASS] (0.02s)

=================================================================
                    TEST SUMMARY REPORT                          
=================================================================
  PASS |  1.61s | Step 1: Foundation, Logging, Config & Mutex
  PASS |  1.47s | Step 2: Dynamic Island & Win32 Acrylic Blur
  PASS |  1.63s | Step 3: Taskbar Hider & Watchdog Subprocess
  PASS |  1.65s | Step 4: Static & Live VLC Wallpaper Engine
  PASS |  1.46s | Step 5: Expanded Island & System Controls
  PASS |  1.52s | Step 6: Settings Window & Preferences GUI
  PASS |  0.02s | Step 7: Standalone Binaries & Installer Exe
-----------------------------------------------------------------
[SAFEGUARD] Taskbar verified visible.

ALL VERIFICATION SUITES PASSED CLEANLY (100% SUCCESS)!
```

---

## 📦 Building the Standalone Installer

To build the standalone `.exe` installer (packaging the PyInstaller onedir distribution and embedded 64-bit VLC runtime into an Inno Setup installer):

```powershell
python build.py
```

**Artifacts Generated:**
- **Onedir Bundle:** `dist/NeonEternal/NeonEternal.exe` (runnable directory without installer)
- **Standalone Installer:** `dist_installer/NeonEternal_Setup_v1.0.exe` (61.52 MB single-file setup wizard)

---

## 🛡️ Emergency Rollback & Safety Reference

| Scenario | Recovery Mechanism |
|---|---|
| Taskbar is hidden | Press **`Ctrl+Alt+T`** globally at any time |
| System Tray available | Right-click Neon Eternal tray icon -> **"🛡️ Restore Taskbar"** |
| Settings Dialog open | Click the red **"🛡️ Restore Taskbar"** button in bottom-left |
| App process killed | Detached **`core/watchdog.py`** detects parent death within 1s and restores taskbar |
| System lock / UAC prompt | In-process watchdog detects desktop switch and auto-restores taskbar |
| Manual CLI restore | `python -c "import ctypes; u=ctypes.windll.user32; h=u.FindWindowW('Shell_TrayWnd',None); u.ShowWindow(h,5)"` |
| Reset configuration | Delete `%APPDATA%\NeonEternal` to restore default settings |

---

## 🔒 Offline & Privacy Guarantee
- **No telemetry.**
- **No analytics.**
- **No cloud dependencies.**
- **100% local Windows desktop operation.**
